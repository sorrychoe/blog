# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for statistical tests
from statsmodels.stats.multitest import multipletests # for cross-checking corrections
import statsmodels.formula.api as smf # for the interaction test

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

def bonferroni(p:np.ndarray, alpha:float=0.05):
    return p <= alpha / len(p)


def holm(p:np.ndarray, alpha:float=0.05):
    m = len(p)
    order = np.argsort(p)
    reject = np.zeros(m, dtype=bool)
    for rank, i in enumerate(order):          # rank = 0..m-1
        if p[i] > alpha / (m - rank):
            break                             # step-down: stop at the first failure
        reject[i] = True
    return reject


def benjamini_hochberg(p:np.ndarray, alpha:float=0.05):
    m = len(p)
    order = np.argsort(p)
    below = p[order] <= alpha * np.arange(1, m + 1) / m
    reject = np.zeros(m, dtype=bool)
    if below.any():
        k = np.max(np.nonzero(below)[0])      # step-up: LARGEST k satisfying the bound
        reject[order[: k + 1]] = True
    return reject

# validate against statsmodels on random p-values
rng = np.random.default_rng(0)
for _ in range(500):
    p = np.concatenate([rng.uniform(size=15), rng.uniform(0, 0.01, size=5)])
    assert (bonferroni(p) == multipletests(p, method="bonferroni")[0]).all()
    assert (holm(p) == multipletests(p, method="holm")[0]).all()
    assert (benjamini_hochberg(p) == multipletests(p, method="fdr_bh")[0]).all()
print("all three implementations match statsmodels")

def simulate_scorecard(m:int=20, m_true:int=3, effect_z:float=3.0, n_sim:int=5000, seed:int=42):
    """m metrics, the first m_true have a real effect (expected z = effect_z); returns error rates"""

    rng = np.random.default_rng(seed)
    is_true = np.arange(m) < m_true
    methods = {"no correction": lambda p: p <= 0.05, "Bonferroni": bonferroni,
               "Holm": holm, "Benjamini-Hochberg": benjamini_hochberg}
    stats_ = {name: {"FWER": 0, "FDR": 0, "power": 0} for name in methods}
    for _ in range(n_sim):
        z = rng.standard_normal(m) + effect_z * is_true
        p = 2 * (1 - stats.norm.cdf(np.abs(z)))
        for name, f in methods.items():
            rej = f(p)
            V = (rej & ~is_true).sum()
            stats_[name]["FWER"] += V >= 1
            stats_[name]["FDR"] += V / max(rej.sum(), 1)
            stats_[name]["power"] += (rej & is_true).sum() / m_true
    return (pd.DataFrame(stats_).T / n_sim)

simulate_scorecard().round(3)

simulate_scorecard(m=100, m_true=20).round(3)

# data load
df = pd.read_csv("data/ab_test_data.csv")
df["user_type"] = np.where(df.is_new_user == 1, "new", "existing")

rows = []
for (platform, user_type), g in df.groupby(["platform", "user_type"]):
    for metric in ["converted", "revenue", "clicks", "sessions"]:
        t, c = g.loc[g.group == "treatment", metric], g.loc[g.group == "control", metric]
        rows.append({"platform": platform, "user_type": user_type, "metric": metric, "n": len(g),
                     "relative lift": t.mean() / c.mean() - 1,
                     "p_value": stats.ttest_ind(t, c, equal_var=False).pvalue})
card = pd.DataFrame(rows)

p = card.p_value.values
card["raw <0.05"] = p < 0.05
card["Holm"] = holm(p)
card["BH"] = benjamini_hochberg(p)
card["q_value (BH)"] = multipletests(p, method="fdr_bh")[1]
card.sort_values("p_value").round(4)

card.groupby("metric")[["raw <0.05", "Holm", "BH"]].sum()

# conversion ~ treatment * new_user  (linear probability model with robust SE)
df["treatment"] = (df.group == "treatment").astype(int)
fit = smf.ols("converted ~ treatment * is_new_user", data=df).fit(cov_type="HC1")
fit.summary().tables[1]
