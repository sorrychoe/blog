# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
import statsmodels.formula.api as smf # for TWFE / local linear regression
from scipy.optimize import minimize # for synthetic control weights
from statsmodels.tsa.statespace.structural import UnobservedComponents # for the BSTS-style counterfactual

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
geo = pd.read_csv("data/geo_panel.csv")
geo["log_sales"] = np.log(geo.sales)

fig, ax = plt.subplots(figsize=(10, 4.5))
for name, d in geo.groupby("group"):
    ax.plot(d.groupby("week").log_sales.mean(), label=name)
ax.axvline(36, color="gray", linestyle="--"); ax.text(36.3, ax.get_ylim()[0] + 0.05, "rollout")
ax.axvline(40, color="gray", linestyle=":"); ax.text(40.3, ax.get_ylim()[0] + 0.2, "pilot")
ax.set_xlabel("week"); ax.set_ylabel("mean log sales"); ax.legend()
plt.show()

d = geo[geo.group.isin(["rollout", "control"])].copy()
d["treated"] = (d.group == "rollout").astype(int)
d["post"] = (d.week >= 36).astype(int)

# the naive estimates
post = d[d.post == 1].groupby("treated").log_sales.mean()
before_after = d[d.treated == 1].groupby("post").log_sales.mean()
print(f"naive treated vs control (post only): {post[1] - post[0]:+.3f}")
print(f"naive before vs after (treated only): {before_after[1] - before_after[0]:+.3f}")

# 2x2 DiD from four means
m = d.groupby(["treated", "post"]).log_sales.mean()
did_2x2 = (m[1, 1] - m[1, 0]) - (m[0, 1] - m[0, 0])
print(f"2x2 DiD                             : {did_2x2:+.4f}   (true: {np.log(1.04):+.4f})")

def twfe(data:pd.DataFrame, treated_group:str, start_week:int):
    """two-way fixed effects DiD with region-clustered standard errors"""

    x = data[data.group.isin([treated_group, "control"])].copy()
    x["D"] = ((x.group == treated_group) & (x.week >= start_week)).astype(int)
    fit = smf.ols("log_sales ~ D + C(region) + C(week)", data=x).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(x.region)[0]})
    return fit.params["D"], fit.bse["D"]


tau, se = twfe(geo, "rollout", 36)
print(f"TWFE DiD: {tau:+.4f} (SE {se:.4f}), 95% CI ({tau - 1.96 * se:+.4f}, {tau + 1.96 * se:+.4f})")

def event_study(data:pd.DataFrame, treated_group:str, start_week:int, window:int=12):
    """event-study coefficients tau_k relative to week start-1, with 95% CIs"""

    x = data[data.group.isin([treated_group, "control"])].copy()
    rel = (x.week - start_week).clip(-window, window)          # bin the far tails
    x["rel"] = np.where(x.group == treated_group, rel, -1)     # controls sit in the reference bin
    fit = smf.ols("log_sales ~ C(rel, Treatment(-1)) + C(region) + C(week)", data=x).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(x.region)[0]})
    ks = sorted(k for k in x.rel.unique() if k != -1)
    names = [f"C(rel, Treatment(-1))[T.{k}]" for k in ks]
    return pd.DataFrame({"k": ks, "coef": fit.params[names].values, "se": fit.bse[names].values})


def plot_event_study(es:pd.DataFrame, title:str, true_effect:float):
    plt.figure(figsize=(9, 3.8))
    plt.errorbar(es.k, es.coef, yerr=1.96 * es.se, fmt="o", capsize=2)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.axhline(true_effect, color="green", linestyle=":", label="true effect")
    plt.axvline(-0.5, color="gray", linestyle="--")
    plt.xlabel("weeks relative to launch"); plt.title(title); plt.legend()
    plt.show()


plot_event_study(event_study(geo, "rollout", 36), "Event study: rollout (big markets)", np.log(1.04))

tau_p, se_p = twfe(geo, "pilot", 40)
print(f"DiD for pilot: {tau_p:+.4f} (SE {se_p:.4f})   true: {np.log(1.06):+.4f}")
plot_event_study(event_study(geo, "pilot", 40), "Event study: pilot (fast-growing region)", np.log(1.06))

def synthetic_control(Y:pd.DataFrame, treated:str, donors:list, pre_mask:np.ndarray):
    """demeaned synthetic control: non-negative weights summing to 1 that best match
    the treated unit's pre-period path (each unit demeaned by its own pre-period mean)"""

    y = Y[treated] - Y[treated][pre_mask].mean()
    X = Y[donors] - Y[donors][pre_mask].mean()
    k = len(donors)
    res = minimize(lambda w: np.sum((y[pre_mask] - X[pre_mask] @ w) ** 2), np.full(k, 1 / k),
                   bounds=[(0, 1)] * k, constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
                   method="SLSQP")
    gap = y - X @ res.x
    return pd.Series(res.x, index=donors), gap

Y = geo.pivot(index="week", columns="region", values="log_sales")
pilot = geo.loc[geo.group == "pilot", "region"].iloc[0]
donors = list(geo.loc[geo.group == "control", "region"].unique())
pre = (Y.index < 40)

w, gap = synthetic_control(Y, pilot, donors, pre)
print("donor weights > 1%:")
print(w[w > 0.01].sort_values(ascending=False).round(3).to_string())
print(f"\nSC effect (mean post-period gap): {gap[~pre].mean():+.4f}   true: {np.log(1.06):+.4f}")

fig, axes = plt.subplots(1, 2, figsize=(13, 4))
y_dm = Y[pilot] - Y[pilot][pre].mean()
axes[0].plot(Y.index, y_dm, label="pilot")
axes[0].plot(Y.index, y_dm - gap, "--", label="synthetic pilot")
axes[0].plot(Y.index, (Y[donors] - Y[donors][pre].mean()).mean(axis=1), ":", label="average control")
axes[0].axvline(40, color="gray"); axes[0].legend(); axes[0].set_title("Pilot vs synthetic control (demeaned log sales)")
axes[1].plot(Y.index, gap); axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].axhline(np.log(1.06), color="green", linestyle=":", label="true effect")
axes[1].axvline(40, color="gray"); axes[1].legend(); axes[1].set_title("Gap (treated - synthetic)")
plt.show()

# placebo-in-space inference: pretend each donor was treated
def rmspe_ratio(gap:pd.Series, pre_mask:np.ndarray):
    return np.sqrt(np.mean(gap[~pre_mask] ** 2)) / np.sqrt(np.mean(gap[pre_mask] ** 2))


ratios = {pilot: rmspe_ratio(gap, pre)}
placebo_gaps = {}
for j in donors:
    _, g = synthetic_control(Y, j, [k for k in donors if k != j], pre)
    ratios[j] = rmspe_ratio(g, pre)
    placebo_gaps[j] = g

ratios = pd.Series(ratios).sort_values(ascending=False)
print(f"pilot rank: {list(ratios.index).index(pilot) + 1} of {len(ratios)}  ->  permutation p-value = {(list(ratios.index).index(pilot) + 1) / len(ratios):.3f}")

plt.figure(figsize=(9, 4))
for g in placebo_gaps.values():
    plt.plot(Y.index, g, color="lightgray", linewidth=0.8)
plt.plot(Y.index, gap, color="crimson", linewidth=2, label="pilot")
plt.axvline(40, color="gray"); plt.legend(); plt.title("Placebo gaps (gray) vs pilot (red)")
plt.show()

def bsts_effect(Y:pd.DataFrame, treated:str, donors:list, t0:int, end:int, k:int, select_on:str="level",
                n_paths:int=1000, seed:int=0):
    """average post-period effect: observed - simulated counterfactual paths (local linear trend + regression)"""

    pre = Y.index < t0
    post = (Y.index >= t0) & (Y.index < end)
    if select_on == "level":
        corr = Y[donors][pre].corrwith(Y[treated][pre])
    else:  # correlation of week-over-week changes
        corr = Y[donors][pre].diff().corrwith(Y[treated][pre].diff())
    controls = list(corr.sort_values(ascending=False).index[:k])
    fit = UnobservedComponents(Y[treated][pre].values, "local linear trend",
                               exog=Y[controls][pre].values).fit(disp=0)
    np.random.seed(seed)  # statsmodels draws the simulation shocks from numpy's global state
    paths = fit.simulate(int(post.sum()), anchor="end", repetitions=n_paths,
                         exog=Y[controls][post].values)
    paths = np.asarray(paths).reshape(int(post.sum()), -1)
    avg_effect = (Y[treated][post].values[:, None] - paths).mean(axis=0)
    return avg_effect.mean(), *np.quantile(avg_effect, [0.025, 0.975])

rows = []
for label, t0, end in [("real launch (week 40)", 40, 53), ("placebo: fake launch week 30", 30, 40)]:
    for select_on in ["level", "change"]:
        for k in [1, 3, 5, 8]:
            est, lo, hi = bsts_effect(Y, pilot, donors, t0, end, k, select_on)
            rows.append({"analysis": label, "controls chosen by": select_on, "k": k,
                         "effect": est, "ci_low": lo, "ci_high": hi, "CI excludes 0": (lo > 0) | (hi < 0)})
pd.DataFrame(rows).set_index(["analysis", "controls chosen by", "k"]).round(3)

vip = pd.read_csv("data/vip_threshold.csv")
c = 500.0
vip["x"] = vip.last_quarter_spend - c

naive = vip.groupby("vip").next_quarter_spend.mean()
print(f"naive VIP vs non-VIP: {naive[1] - naive[0]:+.1f}   (true effect at the cutoff: +40)")

bins = pd.cut(vip.x, np.arange(-450, 801, 25))
binned = vip.groupby(bins, observed=True).agg(x=("x", "mean"), y=("next_quarter_spend", "mean"))
plt.figure(figsize=(9, 4))
plt.scatter(binned.x, binned.y, s=15)
plt.axvline(0, color="red", linestyle="--")
plt.xlabel("last-quarter spend - 500"); plt.ylabel("next-quarter spend (bin mean)")
plt.title("Binned scatter around the VIP cutoff")
plt.show()

def rdd_local_linear(data:pd.DataFrame, h:float):
    """sharp RDD: local linear regression with a triangular kernel within bandwidth h"""

    x = data[np.abs(data.x) < h].copy()
    x["D"] = (x.x >= 0).astype(int)
    x["w"] = 1 - np.abs(x.x) / h
    fit = smf.wls("next_quarter_spend ~ D + x + D:x", data=x, weights=x.w).fit(cov_type="HC1")
    return fit.params["D"], fit.bse["D"], len(x)


rows = []
for h in [50, 100, 150, 200, 300, 400]:
    tau, se, n = rdd_local_linear(vip, h)
    rows.append({"bandwidth": h, "n": n, "estimate": tau, "se": se,
                 "ci_low": tau - 1.96 * se, "ci_high": tau + 1.96 * se})
pd.DataFrame(rows).round(2)

# validity checks: density around the cutoff (manipulation) and placebo cutoffs
counts = np.histogram(vip.x, bins=np.arange(-100, 101, 20))[0]
print("users per 20-wide bin from -100 to +100:", counts)

rows = []
for fake_c in [-200, -100, 100, 200]:
    sub = vip[(vip.x < 0) == (fake_c < 0)].copy()   # stay on one side of the real cutoff
    sub["x"] = sub.x - fake_c
    tau, se, _ = rdd_local_linear(sub, 100)
    rows.append({"placebo cutoff": c + fake_c, "estimate": tau, "se": se})
pd.DataFrame(rows).round(2)
