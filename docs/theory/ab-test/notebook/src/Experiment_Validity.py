# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for chi-square & t tests

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
c = df[df.group == "control"]

def aa_test(data:pd.DataFrame, metric:str, n_iter:int=2000, seed:int=42):
    """randomly split one group into two fake groups and test them against each other"""

    rng = np.random.default_rng(seed)
    y = data[metric].values
    p_values = np.empty(n_iter)
    for i in range(n_iter):
        mask = rng.random(len(y)) < 0.5
        p_values[i] = stats.ttest_ind(y[mask], y[~mask], equal_var=False).pvalue
    return p_values

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
for ax, metric in zip(axes, ["converted", "revenue"]):
    p_values = aa_test(c, metric)
    ax.hist(p_values, bins=20, edgecolor="white")
    ax.axhline(len(p_values) / 20, color="red", linestyle="--", label="uniform")
    ax.set_title(f"A/A p-values: {metric}  (FPR at 0.05 = {np.mean(p_values < 0.05):.3f})")
    ax.legend()
plt.show()

def srm_check(n_control:int, n_treatment:int, expected_treatment_share:float=0.5, threshold:float=0.0005):
    """chi-square goodness-of-fit test for sample ratio mismatch (Fabijan et al., 2019)"""

    n = n_control + n_treatment
    expected = [n * (1 - expected_treatment_share), n * expected_treatment_share]
    chi2, p_value = stats.chisquare([n_control, n_treatment], f_exp=expected)
    return {"n_control": n_control, "n_treatment": n_treatment,
            "treatment_share": n_treatment / n, "chi2": chi2, "p_value": p_value,
            "SRM": p_value < threshold}

counts = df.group.value_counts()
pd.Series(srm_check(counts["control"], counts["treatment"]))

# Simulated bug: on Android, the new page fails to load for half of the light users (<= 3 sessions),
# so they bounce before the logging event fires and never appear in the treatment data.
rng = np.random.default_rng(7)
lost = (df.group == "treatment") & (df.platform == "android") & (df.sessions <= 3) & (rng.random(len(df)) < 0.5)
df_bug = df[~lost]
print(f"users silently dropped: {lost.sum()}")

counts_bug = df_bug.group.value_counts()
pd.Series(srm_check(counts_bug["control"], counts_bug["treatment"]))

# the "results" from the buggy data look better than the truth -- because the lost users were low-value
def lift_table(data:pd.DataFrame, metrics:list):
    rows = []
    for m in metrics:
        t, c_ = data.loc[data.group == "treatment", m], data.loc[data.group == "control", m]
        r = stats.ttest_ind(t, c_, equal_var=False)
        rows.append({"metric": m, "relative lift": t.mean() / c_.mean() - 1, "p_value": r.pvalue})
    return pd.DataFrame(rows).set_index("metric")

pd.concat({"clean data": lift_table(df, ["sessions", "converted", "revenue"]),
           "buggy data": lift_table(df_bug, ["sessions", "converted", "revenue"])}, axis=1).round(4)

rows = []
for platform, g in df_bug.groupby("platform"):
    cnt = g.group.value_counts()
    rows.append({"platform": platform, **srm_check(cnt["control"], cnt["treatment"])})
pd.DataFrame(rows).set_index("platform").round(5)

# Simulated daily experiment: the true long-run lift in CTR is +2%, but newly exposed users
# click 15% more out of curiosity, decaying with a half-life of ~3 days.
rng = np.random.default_rng(42)
days = np.arange(28)
true_lift = 0.02 + 0.15 * np.exp(-days / 4.3)
base_ctr, daily_views = 0.08, 200_000

ctrl = rng.binomial(daily_views, base_ctr, len(days)) / daily_views
trt = rng.binomial(daily_views, base_ctr * (1 + true_lift), len(days)) / daily_views
daily_lift = trt / ctrl - 1
se = np.sqrt(trt * (1 - trt) / daily_views + ctrl * (1 - ctrl) / daily_views) / ctrl

plt.figure(figsize=(9, 4))
plt.errorbar(days, daily_lift, yerr=1.96 * se, fmt="o", capsize=2, label="daily estimated lift (95% CI)")
plt.plot(days, true_lift, "k--", label="true lift")
plt.axhline(0.02, color="gray", linestyle=":", label="long-run lift")
plt.xlabel("days since launch")
plt.ylabel("relative CTR lift")
plt.legend()
plt.show()

for window in [7, 14, 28]:
    print(f"average lift over first {window:2d} days: {daily_lift[:window].mean():+.1%}")
print(f"lift over days 15-28 only       : {daily_lift[14:].mean():+.1%}  (true long-run: +2.0%)")

# pre-period balance check on the real data: should be non-significant
lift_table(df[df.is_new_user == 0], ["pre_sessions", "pre_orders", "pre_revenue"]).round(4)
