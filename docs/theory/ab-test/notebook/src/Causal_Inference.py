# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
import statsmodels.formula.api as smf # for regression / logistic models
from statsmodels.sandbox.regression.gmm import IV2SLS # for two-stage least squares
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor # for flexible nuisance models
from sklearn.model_selection import KFold, cross_val_predict # for cross-fitting
from sklearn.neighbors import NearestNeighbors # for propensity score matching

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

rng = np.random.default_rng(0)
n = 100_000
true_effect = 2.0

# confounder: Z -> D, Z -> Y
Z = rng.normal(size=n); D = Z + rng.normal(size=n); Y = true_effect * D + 3 * Z + rng.normal(size=n)
conf = pd.DataFrame({"D": D, "Y": Y, "Z": Z})

# mediator: D -> Z -> Y (half of the total effect goes through Z)
D = rng.normal(size=n); Z = D + rng.normal(size=n); Y = 1.0 * D + 1.0 * Z + rng.normal(size=n)
med = pd.DataFrame({"D": D, "Y": Y, "Z": Z})

# collider: D -> Z <- Y
D = rng.normal(size=n); Y = true_effect * D + rng.normal(size=n); Z = D + Y + rng.normal(size=n)
col = pd.DataFrame({"D": D, "Y": Y, "Z": Z})

rows = []
for name, data in [("confounder", conf), ("mediator", med), ("collider", col)]:
    rows.append({"structure": name, "true total effect": true_effect,
                 "Y ~ D": smf.ols("Y ~ D", data).fit().params["D"],
                 "Y ~ D + Z": smf.ols("Y ~ D + Z", data).fit().params["D"]})
pd.DataFrame(rows).set_index("structure").round(3)

# data load
df = pd.read_csv("data/membership.csv")
df["log_past_spend"] = np.log(df.past_spend)
covariates = ["log_past_spend", "tenure_months", "age", "is_mobile"]

naive = df.groupby("joined").spend_next.mean()
print(f"naive difference (members - non-members): {naive[1] - naive[0]:.2f}   (true ATE 15.0, ATT 18.8)")

def standardized_mean_diff(data:pd.DataFrame, cols:list, weights:np.ndarray=None):
    """SMD per covariate; |SMD| < 0.1 is the usual balance rule of thumb"""

    w = np.ones(len(data)) if weights is None else weights
    t, c = data.joined == 1, data.joined == 0
    out = {}
    for col in cols:
        x = data[col].values
        m1, m0 = np.average(x[t], weights=w[t]), np.average(x[c], weights=w[c])
        out[col] = (m1 - m0) / np.sqrt((x[t].var() + x[c].var()) / 2)
    return pd.Series(out)


standardized_mean_diff(df, covariates).round(3).to_frame("SMD (unweighted)")

lin = smf.ols("spend_next ~ joined + " + " + ".join(covariates), data=df).fit(cov_type="HC1")
print(f"linear regression adjustment: {lin.params['joined']:.2f} (SE {lin.bse['joined']:.2f})")

X = df[covariates].values
D = df.joined.values
Y = df.spend_next.values

# three propensity models: misspecified logistic, in-sample boosting, cross-fitted (out-of-fold) boosting
ps = {
    "logistic (linear terms)": smf.logit("joined ~ " + " + ".join(covariates), data=df).fit(disp=0).predict(df).values,
    "GBM, in-sample": GradientBoostingClassifier(random_state=0).fit(X, D).predict_proba(X)[:, 1],
    "GBM, cross-fitted": cross_val_predict(GradientBoostingClassifier(random_state=0), X, D,
                                           cv=KFold(5, shuffle=True, random_state=0), method="predict_proba")[:, 1],
}
ps_cf = ps["GBM, cross-fitted"]

plt.figure(figsize=(8, 4))
plt.hist(ps_cf[D == 1], bins=50, alpha=0.6, density=True, label="joined")
plt.hist(ps_cf[D == 0], bins=50, alpha=0.6, density=True, label="not joined")
plt.title("Overlap: cross-fitted propensity scores"); plt.legend()
plt.show()
print(f"share of users with score outside [0.02, 0.98]: {np.mean((ps_cf < 0.02) | (ps_cf > 0.98)):.3%}")

def ipw_ate(Y, D, ps, clip=0.01):
    """normalized (Hajek) IPW estimate of the ATE"""

    ps = np.clip(ps, clip, 1 - clip)
    w1, w0 = D / ps, (1 - D) / (1 - ps)
    return np.sum(w1 * Y) / np.sum(w1) - np.sum(w0 * Y) / np.sum(w0)


def psm_att(Y, D, ps):
    """1-nearest-neighbour matching on the propensity score (with replacement) -> ATT"""

    nn = NearestNeighbors(n_neighbors=1).fit(ps[D == 0].reshape(-1, 1))
    _, idx = nn.kneighbors(ps[D == 1].reshape(-1, 1))
    return np.mean(Y[D == 1] - Y[D == 0][idx.ravel()])

pd.DataFrame({name: {"IPW -> ATE (true 15.0)": ipw_ate(Y, D, p), "matching -> ATT (true 18.8)": psm_att(Y, D, p)}
              for name, p in ps.items()}).T.round(2)

# did weighting with the cross-fitted score balance the covariates?
w_ipw = np.where(D == 1, 1 / np.clip(ps_cf, 0.01, 0.99), 1 / np.clip(1 - ps_cf, 0.01, 0.99))
pd.DataFrame({"unweighted": standardized_mean_diff(df, covariates),
              "IPW (cross-fitted GBM)": standardized_mean_diff(df, covariates, w_ipw)}).round(3)

def dml_aipw(X, D, Y, n_folds:int=5, seed:int=0):
    """cross-fitted AIPW (the DML estimator of the ATE, Chernozhukov et al. 2018)"""

    psi = np.zeros(len(Y))
    for train, test in KFold(n_folds, shuffle=True, random_state=seed).split(X):
        e = GradientBoostingClassifier(random_state=seed).fit(X[train], D[train]).predict_proba(X[test])[:, 1]
        e = np.clip(e, 0.01, 0.99)
        t1, t0 = train[D[train] == 1], train[D[train] == 0]
        mu1 = GradientBoostingRegressor(random_state=seed).fit(X[t1], Y[t1]).predict(X[test])
        mu0 = GradientBoostingRegressor(random_state=seed).fit(X[t0], Y[t0]).predict(X[test])
        d, y = D[test], Y[test]
        psi[test] = mu1 - mu0 + d * (y - mu1) / e - (1 - d) * (y - mu0) / (1 - e)
    ate = psi.mean()
    se = psi.std(ddof=1) / np.sqrt(len(Y))
    return ate, se

ate, se = dml_aipw(X, D, Y)
print(f"DML / cross-fitted AIPW ATE: {ate:.2f} (SE {se:.2f}), 95% CI ({ate - 1.96 * se:.2f}, {ate + 1.96 * se:.2f})   true 15.0")

summary = pd.DataFrame([
    {"estimator": "naive difference", "estimand": "-", "estimate": naive[1] - naive[0]},
    {"estimator": "linear regression", "estimand": "ATE", "estimate": lin.params["joined"]},
    {"estimator": "IPW, logistic PS", "estimand": "ATE", "estimate": ipw_ate(Y, D, ps["logistic (linear terms)"])},
    {"estimator": "IPW, cross-fitted GBM PS", "estimand": "ATE", "estimate": ipw_ate(Y, D, ps_cf)},
    {"estimator": "PS matching, cross-fitted GBM PS", "estimand": "ATT", "estimate": psm_att(Y, D, ps_cf)},
    {"estimator": "DML (cross-fitted AIPW)", "estimand": "ATE", "estimate": ate},
]).set_index("estimator")
summary["truth"] = summary.estimand.map({"ATE": 15.0, "ATT": 18.8})
summary.round(2)

first_stage = df.groupby("encouraged").joined.mean()
itt = df.groupby("encouraged").spend_next.mean()
compliance = first_stage[1] - first_stage[0]
wald = (itt[1] - itt[0]) / compliance
print(f"first stage (effect of email on joining): {compliance:+.3f}")
print(f"ITT (effect of email on spend)          : {itt[1] - itt[0]:+.2f}")
print(f"Wald / LATE                             : {wald:.2f}   (true LATE 14.9)")

# 2SLS with covariates (more precise) -- the instrument is 'encouraged', the endogenous regressor is 'joined'
exog = np.column_stack([np.ones(len(df)), df[covariates].values])
iv = IV2SLS(df.spend_next.values, np.column_stack([D, exog]),
            instrument=np.column_stack([df.encouraged.values, exog])).fit()
print(f"2SLS LATE: {iv.params[0]:.2f} (SE {iv.bse[0]:.2f}), 95% CI ({iv.params[0] - 1.96 * iv.bse[0]:.2f}, {iv.params[0] + 1.96 * iv.bse[0]:.2f})")
