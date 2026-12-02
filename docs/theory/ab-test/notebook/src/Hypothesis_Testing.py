# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for statistical tests
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep # for proportion tests

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
print(df.shape)
df.head()

# summary per group
df.groupby("group").agg(
    users=("user_id", "count"),
    conversion=("converted", "mean"),
    revenue_per_user=("revenue", "mean"),
    sessions_per_user=("sessions", "mean"),
)

def two_proportion_ztest(x_t:int, n_t:int, x_c:int, n_c:int, alpha:float=0.05):
    """Two-proportion z-test, written out from the formula in Part 2"""

    p_t, p_c = x_t / n_t, x_c / n_c
    p_pool = (x_t + x_c) / (n_t + n_c)

    # test statistic uses the pooled SE (valid under H0)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_t + 1 / n_c))
    z = (p_t - p_c) / se_pool
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))

    # confidence interval uses the unpooled SE (valid under H1)
    se = np.sqrt(p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    diff = p_t - p_c
    return {"p_control": p_c, "p_treatment": p_t, "diff": diff, "z": z, "p_value": p_value,
            "ci_low": diff - z_crit * se, "ci_high": diff + z_crit * se}

t = df[df.group == "treatment"]
c = df[df.group == "control"]

res = two_proportion_ztest(t.converted.sum(), len(t), c.converted.sum(), len(c))
pd.Series(res).round(5)

# cross-check with statsmodels
z, p = proportions_ztest([t.converted.sum(), c.converted.sum()], [len(t), len(c)])
ci = confint_proportions_2indep(t.converted.sum(), len(t), c.converted.sum(), len(c), method="wald")
print(f"statsmodels: z={z:.4f}, p={p:.4f}, 95% CI=({ci[0]:.5f}, {ci[1]:.5f})")

# revenue is heavily skewed: most users spend 0
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].hist(df.revenue, bins=100)
axes[0].set_title("Revenue per user (all users)")
axes[1].hist(df.loc[df.revenue > 0, "revenue"], bins=100)
axes[1].set_title("Revenue per user (buyers only)")
plt.show()

print(f"share of zero revenue: {(df.revenue == 0).mean():.1%}")

def welch_test(y_t:np.ndarray, y_c:np.ndarray, alpha:float=0.05):
    """Welch's t-test with a confidence interval for the difference in means"""

    diff = y_t.mean() - y_c.mean()
    se = np.sqrt(y_t.var(ddof=1) / len(y_t) + y_c.var(ddof=1) / len(y_c))
    z = diff / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return {"mean_control": y_c.mean(), "mean_treatment": y_t.mean(), "diff": diff, "se": se,
            "z": z, "p_value": p_value, "ci_low": diff - z_crit * se, "ci_high": diff + z_crit * se}

res_rev = welch_test(t.revenue.values, c.revenue.values)
pd.Series(res_rev).round(4)

# cross-check with scipy (t distribution; with n=40,000 it is identical to the normal)
stats.ttest_ind(t.revenue, c.revenue, equal_var=False)

# Mann-Whitney U tests whether P(Y_T > Y_C) != 0.5 -- a DIFFERENT hypothesis than "means are equal"
u = stats.mannwhitneyu(t.revenue, c.revenue, alternative="two-sided")
print(f"Mann-Whitney U p-value: {u.pvalue:.4f}")

def bootstrap_diff_ci(y_t:np.ndarray, y_c:np.ndarray, n_boot:int=2000, alpha:float=0.05, seed:int=42):
    """percentile bootstrap CI for the difference in means"""

    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot)
    for b in range(n_boot):
        diffs[b] = rng.choice(y_t, len(y_t)).mean() - rng.choice(y_c, len(y_c)).mean()
    return np.quantile(diffs, [alpha / 2, 1 - alpha / 2]), diffs

(boot_low, boot_high), boot_diffs = bootstrap_diff_ci(t.revenue.values, c.revenue.values)
print(f"bootstrap 95% CI: ({boot_low:.4f}, {boot_high:.4f})")
print(f"Welch     95% CI: ({res_rev['ci_low']:.4f}, {res_rev['ci_high']:.4f})")

plt.hist(boot_diffs, bins=50)
plt.axvline(0, color="red", linestyle="--")
plt.title("Bootstrap distribution of revenue difference")
plt.show()

def decide(ci_low:float, ci_high:float, practical_threshold:float):
    """turn a CI into a launch recommendation (for a metric where higher is better)"""

    if ci_low > practical_threshold:
        return "SHIP: effect is significant AND practically meaningful"
    if ci_low > 0:
        return "SIGNIFICANT but maybe not worth it: weigh against cost"
    if ci_high < 0:
        return "DO NOT SHIP: significant harm"
    if ci_high < practical_threshold:
        return "NO MEANINGFUL EFFECT: CI rules out anything worth shipping"
    return "INCONCLUSIVE: CI is too wide, need more power"

# practical threshold: business says +0.5%p conversion / +$0.30 revenue per user is worth the redesign
print("conversion:", decide(res["ci_low"], res["ci_high"], 0.005))
print("revenue   :", decide(res_rev["ci_low"], res_rev["ci_high"], 0.30))
