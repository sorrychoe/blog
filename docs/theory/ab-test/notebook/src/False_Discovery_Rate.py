# import librarys
import numpy as np # for numerical computation
import pandas as pd # for tabular results
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for normal distribution
import statsmodels.formula.api as smf # for Poisson regression (Lindsey's method)
import statsmodels.api as sm # for the Poisson family
from statsmodels.stats.multitest import multipletests # for cross-checking

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

def simulate_program(m:int=1000, pi1:float=0.2, effect_z:float=3.0, rho:float=0.0, rng=None):
    """z-statistics for m experiments; a fraction pi1 has a real effect (mean z = effect_z).
    rho > 0 adds a shared component (equicorrelated statistics)"""

    is_real = rng.random(m) < pi1
    shared = rng.standard_normal()
    noise = np.sqrt(rho) * shared + np.sqrt(1 - rho) * rng.standard_normal(m)
    z = effect_z * is_real + noise
    p = 2 * (1 - stats.norm.cdf(np.abs(z)))
    return z, p, is_real

def bh(p:np.ndarray, alpha:float=0.05):
    m = len(p)
    order = np.argsort(p)
    below = p[order] <= alpha * np.arange(1, m + 1) / m
    reject = np.zeros(m, dtype=bool)
    if below.any():
        reject[order[: np.max(np.nonzero(below)[0]) + 1]] = True
    return reject


def by(p:np.ndarray, alpha:float=0.05):
    return bh(p, alpha / np.sum(1 / np.arange(1, len(p) + 1)))


def storey_pi0(p:np.ndarray, lam:float=0.5):
    return min(1.0, np.mean(p > lam) / (1 - lam))


def adaptive_bh(p:np.ndarray, alpha:float=0.05):
    return bh(p, alpha / storey_pi0(p))


def q_values(p:np.ndarray, pi0:float=1.0):
    """q_(i) = min_{j>=i} pi0 * m * p_(j) / j"""

    m = len(p)
    order = np.argsort(p)
    q_sorted = pi0 * m * p[order] / np.arange(1, m + 1)
    q_sorted = np.minimum.accumulate(q_sorted[::-1])[::-1]
    q = np.empty(m)
    q[order] = np.minimum(q_sorted, 1)
    return q

# validate against statsmodels
rng = np.random.default_rng(0)
z, p, _ = simulate_program(rng=rng)
assert (bh(p) == multipletests(p, method="fdr_bh")[0]).all()
assert (by(p) == multipletests(p, method="fdr_by")[0]).all()
assert np.allclose(q_values(p), multipletests(p, method="fdr_bh")[1])
print("BH, BY and q-values (pi0 = 1) match statsmodels")

def evaluate(methods:dict, n_programs:int=500, seed:int=42, **sim_kwargs):
    """average FDP (= FDR), power and #discoveries over simulated programs"""

    rng = np.random.default_rng(seed)
    acc = {name: {"FDR": [], "power": [], "discoveries": []} for name in methods}
    for _ in range(n_programs):
        z, p, real = simulate_program(rng=rng, **sim_kwargs)
        for name, f in methods.items():
            rej = f(p)
            acc[name]["FDR"].append((rej & ~real).sum() / max(rej.sum(), 1))
            acc[name]["power"].append((rej & real).sum() / max(real.sum(), 1))
            acc[name]["discoveries"].append(rej.sum())
    return pd.DataFrame({name: {k: np.mean(v) for k, v in d.items()} for name, d in acc.items()}).T


methods = {"no correction (p<0.05)": lambda p: p < 0.05,
           "Bonferroni": lambda p: p < 0.05 / len(p),
           "BH": bh, "BY": by, "Storey adaptive BH": adaptive_bh}
evaluate(methods).round(3)

# how well does Storey's estimator recover pi0?
rng = np.random.default_rng(1)
for pi1 in [0.05, 0.2, 0.5]:
    est = [storey_pi0(simulate_program(pi1=pi1, rng=rng)[1]) for _ in range(200)]
    print(f"true pi0 = {1 - pi1:.2f}  ->  estimated {np.mean(est):.3f} (sd {np.std(est):.3f})")

rng = np.random.default_rng(2)
fdp = {"independent": [], "equicorrelated (rho = 0.5)": []}
for _ in range(2000):
    for name, rho in [("independent", 0.0), ("equicorrelated (rho = 0.5)", 0.5)]:
        z, p, real = simulate_program(rho=rho, rng=rng)
        rej = bh(p)
        fdp[name].append((rej & ~real).sum() / max(rej.sum(), 1))

fig, ax = plt.subplots(figsize=(9, 4))
for name, v in fdp.items():
    ax.hist(v, bins=50, alpha=0.6, density=True, label=f"{name}: mean FDP {np.mean(v):.3f}, 95th pct {np.quantile(v, 0.95):.3f}")
ax.axvline(0.05, color="red", linestyle="--")
ax.set_xlabel("false discovery proportion of one program (BH at 5%)"); ax.legend()
plt.show()
for name, v in fdp.items():
    print(f"{name:28s}: mean FDP {np.mean(v):.3f} | 95th percentile {np.quantile(v, 0.95):.3f} | P(FDP > 10%) {np.mean(np.array(v) > 0.10):.3f}")

rng = np.random.default_rng(3)
z, p, real = simulate_program(m=5000, rng=rng)

# Lindsey's method: Poisson regression of histogram counts on a smooth function of z
edges = np.linspace(-5, 8, 66)
counts, _ = np.histogram(z, bins=edges)
centers = (edges[:-1] + edges[1:]) / 2
width = edges[1] - edges[0]
fit = smf.glm("count ~ bs(z, df=7)", data=pd.DataFrame({"count": counts, "z": centers}),
              family=sm.families.Poisson()).fit()
f_hat = fit.fittedvalues.values / (len(z) * width)              # estimated mixture density f(z)

pi0_hat = storey_pi0(p)
lfdr = np.minimum(1, pi0_hat * stats.norm.pdf(centers) / f_hat)

# tail-area Fdr for one-sided wins, for comparison
Fdr = np.array([min(1, pi0_hat * (1 - stats.norm.cdf(c)) * len(z) / max((z >= c).sum(), 1)) for c in centers])

fig, axes = plt.subplots(1, 2, figsize=(13, 4))
axes[0].hist(z, bins=edges, density=True, alpha=0.5, label="observed z")
axes[0].plot(centers, f_hat, label="fitted f(z)")
axes[0].plot(centers, pi0_hat * stats.norm.pdf(centers), "--", label=r"$\hat\pi_0 f_0(z)$")
axes[0].legend(); axes[0].set_title("Two-groups model")
axes[1].plot(centers, lfdr, label="local fdr(z)")
axes[1].plot(centers, Fdr, label="tail-area Fdr(z)")
axes[1].axhline(0.2, color="gray", linestyle=":")
axes[1].set_xlim(0, 6); axes[1].set_xlabel("z"); axes[1].legend(); axes[1].set_title("P(null | z) vs P(null | Z >= z)")
plt.show()

# check calibration: among experiments with z in a narrow window, what share is truly null?
rows = []
for lo in [2.0, 2.5, 3.0, 3.5]:
    sel = (z >= lo) & (z < lo + 0.5)
    rows.append({"z window": f"[{lo}, {lo + 0.5})", "experiments": sel.sum(),
                 "true share null": 1 - real[sel].mean(),
                 "estimated local fdr": np.interp(lo + 0.25, centers, lfdr),
                 "tail-area Fdr at lower edge": np.interp(lo, centers, Fdr)})
pd.DataFrame(rows).round(3)

def lord_plus_plus(p:np.ndarray, alpha:float=0.05, w0:float=None):
    """LORD++ (Ramdas et al., 2017); gamma sequence from Javanmard & Montanari (2018)"""

    T = len(p)
    w0 = alpha / 2 if w0 is None else w0
    j = np.arange(1, T + 1)
    gamma = 0.07720838 * np.log(np.maximum(j, 2)) / (j * np.exp(np.sqrt(np.log(j))))
    reject = np.zeros(T, dtype=bool)
    alphas = np.zeros(T)
    taus = []
    for t in range(1, T + 1):
        a = gamma[t - 1] * w0
        if taus:
            a += (alpha - w0) * gamma[t - taus[0] - 1]
            a += alpha * sum(gamma[t - tau - 1] for tau in taus[1:])
        alphas[t - 1] = a
        if p[t - 1] <= a:
            reject[t - 1] = True
            taus.append(t)
    return reject, alphas


def alpha_spending(p:np.ndarray, alpha:float=0.05):
    """online Bonferroni: test t at alpha * gamma_t (controls FWER, never earns wealth back)"""

    j = np.arange(1, len(p) + 1)
    gamma = 0.07720838 * np.log(np.maximum(j, 2)) / (j * np.exp(np.sqrt(np.log(j))))
    return p <= alpha * gamma

online = {"no correction (p<0.05)": lambda p: p < 0.05,
          "online alpha-spending (FWER)": alpha_spending,
          "LORD++ (online FDR)": lambda p: lord_plus_plus(p)[0],
          "BH at the end (offline benchmark)": bh}
evaluate(online, n_programs=300).round(3)

rng = np.random.default_rng(5)
z, p, real = simulate_program(rng=rng)
rej, alphas = lord_plus_plus(p)
plt.figure(figsize=(10, 4))
plt.semilogy(np.arange(1, len(p) + 1), alphas, label=r"LORD++ test level $\alpha_t$")
plt.scatter(np.nonzero(rej)[0] + 1, alphas[rej], s=8, color="crimson", label="discoveries")
plt.axhline(0.05 / len(p), color="gray", linestyle=":", label="Bonferroni level (needs m in advance)")
plt.xlabel("experiment number (time order)"); plt.legend(); plt.title("Alpha-wealth is earned back with every discovery")
plt.show()

rows = []
for success_rate in [0.05, 0.10, 0.20, 0.33]:
    for power in [0.5, 0.8]:
        row = {"success rate": success_rate, "power": power}
        for alpha in [0.05, 0.01]:
            pi0 = 1 - success_rate
            row[f"FPR at alpha={alpha}"] = pi0 * alpha / 2 / (pi0 * alpha / 2 + success_rate * power)
        rows.append(row)
pd.DataFrame(rows).round(3)
