# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for statistical tests
import statsmodels.formula.api as smf # for the regression (ANCOVA) form

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
df["treatment"] = (df.group == "treatment").astype(int)
df["has_history"] = 1 - df.is_new_user

def diff_in_means(y:np.ndarray, treat:np.ndarray, alpha:float=0.05):
    """difference in means with Welch SE"""

    y_t, y_c = y[treat == 1], y[treat == 0]
    diff = y_t.mean() - y_c.mean()
    se = np.sqrt(y_t.var(ddof=1) / len(y_t) + y_c.var(ddof=1) / len(y_c))
    z = stats.norm.ppf(1 - alpha / 2)
    return {"diff": diff, "se": se, "p_value": 2 * (1 - stats.norm.cdf(abs(diff / se))),
            "ci_low": diff - z * se, "ci_high": diff + z * se}


def cuped(y:np.ndarray, x:np.ndarray):
    """CUPED-adjusted outcome (Deng et al., 2013): theta estimated on pooled data"""

    theta = np.cov(y, x)[0, 1] / np.var(x, ddof=1)
    return y - theta * (x - x.mean()), theta

y, x, treat = df.revenue.values, df.pre_revenue.values, df.treatment.values
y_cv, theta = cuped(y, x)
rho = np.corrcoef(y, x)[0, 1]

print(f"theta = {theta:.4f}, corr(Y, X) = {rho:.3f}")
print(f"expected variance reduction 1 - rho^2 : {rho ** 2:.1%}")
print(f"observed variance reduction           : {1 - y_cv.var() / y.var():.1%}")

pd.DataFrame({"raw": diff_in_means(y, treat), "CUPED": diff_in_means(y_cv, treat)}).T.round(4)

# CUPED with an indicator for users without history, plus a second covariate (pre_orders);
# HC1 = heteroskedasticity-robust SE, appropriate for skewed revenue
models = {
    "raw (Y ~ T)": "revenue ~ treatment",
    "CUPED (Y ~ T + X)": "revenue ~ treatment + pre_revenue",
    "CUPED + history indicator": "revenue ~ treatment + pre_revenue + has_history",
    "multi-covariate": "revenue ~ treatment + pre_revenue + pre_orders + pre_sessions + has_history",
}
rows = []
for name, formula in models.items():
    fit = smf.ols(formula, data=df).fit(cov_type="HC1")
    rows.append({"model": name, "effect": fit.params["treatment"], "se": fit.bse["treatment"],
                 "p_value": fit.pvalues["treatment"], "R^2": fit.rsquared})
res = pd.DataFrame(rows).set_index("model")
res["variance vs raw"] = (res.se / res.se.iloc[0]) ** 2
res.round(4)

# the regression form with one covariate equals the control-variate form
fit = smf.ols("revenue ~ treatment + pre_revenue", data=df).fit()
print(f"control-variate CUPED effect: {diff_in_means(y_cv, treat)['diff']:.5f}")
print(f"ANCOVA coefficient on T     : {fit.params['treatment']:.5f}")

# visualize: CIs for revenue effect
plt.figure(figsize=(8, 3.5))
for i, (name, r) in enumerate(res.iterrows()):
    plt.errorbar(r.effect, i, xerr=1.96 * r.se, fmt="o", capsize=4)
plt.yticks(range(len(res)), res.index)
plt.axvline(0, color="red", linestyle="--")
plt.xlabel("treatment effect on revenue per user ($), 95% CI")
plt.gca().invert_yaxis()
plt.show()

rows = []
for metric, covariate in [("sessions", "pre_sessions"), ("converted", "pre_orders"),
                          ("revenue", "pre_revenue"), ("clicks", "pre_sessions")]:
    y_m, x_m = df[metric].values, df[covariate].values
    y_m_cv, _ = cuped(y_m, x_m)
    raw, adj = diff_in_means(y_m, treat), diff_in_means(y_m_cv, treat)
    rows.append({"metric": metric, "covariate": covariate, "rho": np.corrcoef(y_m, x_m)[0, 1],
                 "variance reduction": 1 - (adj["se"] / raw["se"]) ** 2,
                 "equivalent extra traffic": (raw["se"] / adj["se"]) ** 2 - 1,
                 "p raw": raw["p_value"], "p CUPED": adj["p_value"]})
pd.DataFrame(rows).set_index("metric").round(4)

rng = np.random.default_rng(42)
c = df[df.treatment == 0]
y_c, x_c = c.revenue.values, c.pre_revenue.values
p_raw, p_cuped = [], []
for _ in range(2000):
    fake = (rng.random(len(c)) < 0.5).astype(int)
    p_raw.append(diff_in_means(y_c, fake)["p_value"])
    p_cuped.append(diff_in_means(cuped(y_c, x_c)[0], fake)["p_value"])
print(f"A/A false positive rate, raw  : {np.mean(np.array(p_raw) < 0.05):.3f}")
print(f"A/A false positive rate, CUPED: {np.mean(np.array(p_cuped) < 0.05):.3f}")

bad = smf.ols("revenue ~ treatment + orders", data=df).fit(cov_type="HC1")
good = smf.ols("revenue ~ treatment + pre_revenue + has_history", data=df).fit(cov_type="HC1")
print(f"pre-treatment covariate : effect = {good.params['treatment']:+.3f} (se {good.bse['treatment']:.3f})")
print(f"post-treatment covariate: effect = {bad.params['treatment']:+.3f} (se {bad.bse['treatment']:.3f})  <- effect absorbed")
