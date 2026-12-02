# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for normal distribution

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
t = df[df.group == "treatment"]
c = df[df.group == "control"]

def ratio_var_naive(x:np.ndarray, y:np.ndarray):
    """binomial variance pretending every page view is independent"""

    r = x.sum() / y.sum()
    return r * (1 - r) / y.sum()


def ratio_var_delta(x:np.ndarray, y:np.ndarray):
    """delta-method variance of sum(x)/sum(y) with users as the i.i.d. unit (Deng et al., 2018)"""

    n = len(x)
    mx, my = x.mean(), y.mean()
    vx, vy = x.var(ddof=1), y.var(ddof=1)
    cxy = np.cov(x, y, ddof=1)[0, 1]
    return (vx / my ** 2 - 2 * mx * cxy / my ** 3 + mx ** 2 * vy / my ** 4) / n


def ratio_var_bootstrap(x:np.ndarray, y:np.ndarray, n_boot:int=1000, seed:int=42):
    """resample USERS (not page views) and recompute the ratio"""

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), (n_boot, len(x)))
    return (x[idx].sum(axis=1) / y[idx].sum(axis=1)).var(ddof=1)

x_c, y_c = c.clicks.values, c.page_views.values
v = {"naive (page views iid)": ratio_var_naive(x_c, y_c),
     "delta method (users iid)": ratio_var_delta(x_c, y_c),
     "bootstrap over users": ratio_var_bootstrap(x_c, y_c)}
out = pd.DataFrame({"SE": {k: np.sqrt(val) for k, val in v.items()}})
out["SE / naive SE"] = out.SE / out.SE.iloc[0]
print(f"control CTR = {x_c.sum() / y_c.sum():.5f}")
out.round(6)

def ratio_test(x_t, y_t, x_c, y_c, var_fn):
    diff = x_t.sum() / y_t.sum() - x_c.sum() / y_c.sum()
    se = np.sqrt(var_fn(x_t, y_t) + var_fn(x_c, y_c))
    return diff, se, 2 * (1 - stats.norm.cdf(abs(diff / se)))

rng = np.random.default_rng(0)
p_naive, p_delta = [], []
for _ in range(2000):
    m = rng.random(len(c)) < 0.5
    p_naive.append(ratio_test(x_c[m], y_c[m], x_c[~m], y_c[~m], ratio_var_naive)[2])
    p_delta.append(ratio_test(x_c[m], y_c[m], x_c[~m], y_c[~m], ratio_var_delta)[2])

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, p, name in zip(axes, [p_naive, p_delta], ["naive", "delta method"]):
    ax.hist(p, bins=20, edgecolor="white")
    ax.axhline(100, color="red", linestyle="--")
    ax.set_title(f"A/A p-values, {name}: FPR = {np.mean(np.array(p) < 0.05):.3f}")
plt.show()

# make users more heterogeneous: duplicate each user's activity k times (heavier users, same CTR)
rows = []
for k in [1, 3, 10]:
    xk, yk = x_c * k, y_c * k
    rng = np.random.default_rng(1)
    fp = []
    for _ in range(1000):
        m = rng.random(len(c)) < 0.5
        fp.append(ratio_test(xk[m], yk[m], xk[~m], yk[~m], ratio_var_naive)[2] < 0.05)
    rows.append({"events per user (x)": k, "naive FPR": np.mean(fp),
                 "SE ratio delta/naive": np.sqrt(ratio_var_delta(xk, yk) / ratio_var_naive(xk, yk))})
pd.DataFrame(rows).round(3)

x_t, y_t = t.clicks.values, t.page_views.values
rows = []
for name, fn in [("naive", ratio_var_naive), ("delta method", ratio_var_delta)]:
    diff, se, p = ratio_test(x_t, y_t, x_c, y_c, fn)
    rows.append({"method": name, "CTR diff": diff, "se": se, "ci_low": diff - 1.96 * se,
                 "ci_high": diff + 1.96 * se, "p_value": p})
pd.DataFrame(rows).set_index("method").round(6)

def percent_change_ci(y_t:np.ndarray, y_c:np.ndarray, alpha:float=0.05):
    """CI for mean(y_t)/mean(y_c) - 1: naive (ignores denominator) vs delta method"""

    mt, mc = y_t.mean(), y_c.mean()
    vt, vc = y_t.var(ddof=1) / len(y_t), y_c.var(ddof=1) / len(y_c)
    z = stats.norm.ppf(1 - alpha / 2)
    lift = mt / mc - 1
    se_naive = np.sqrt(vt + vc) / mc
    se_delta = np.sqrt(vt / mc ** 2 + mt ** 2 * vc / mc ** 4)
    return {"lift": lift,
            "naive CI": (lift - z * se_naive, lift + z * se_naive),
            "delta CI": (lift - z * se_delta, lift + z * se_delta)}

for metric in ["converted", "revenue"]:
    r = percent_change_ci(t[metric].values, c[metric].values)
    print(f"{metric:9s}: lift {r['lift']:+.2%} | naive CI ({r['naive CI'][0]:+.2%}, {r['naive CI'][1]:+.2%})"
          f" | delta CI ({r['delta CI'][0]:+.2%}, {r['delta CI'][1]:+.2%})")

# coverage check by simulation: small lift on a big test vs. large lift on a small, noisy test
rng = np.random.default_rng(3)
rows = []
for n, p_c, rel in [(20_000, 0.09, 0.06), (500, 0.09, 1.0)]:
    p_t = p_c * (1 + rel)
    cover_naive = cover_delta = 0
    for _ in range(4000):
        r = percent_change_ci((rng.random(n) < p_t).astype(float), (rng.random(n) < p_c).astype(float))
        cover_naive += r["naive CI"][0] <= rel <= r["naive CI"][1]
        cover_delta += r["delta CI"][0] <= rel <= r["delta CI"][1]
    rows.append({"n per group": n, "true lift": f"+{rel:.0%}",
                 "naive coverage": cover_naive / 4000, "delta coverage": cover_delta / 4000})
pd.DataFrame(rows)

ctr_global = {g: d.clicks.sum() / d.page_views.sum() for g, d in df.groupby("group")}
ctr_user = {g: (d.clicks / d.page_views).mean() for g, d in df.groupby("group")}
pd.DataFrame({"global CTR (ratio of sums)": ctr_global, "mean per-user CTR": ctr_user}).round(5)
