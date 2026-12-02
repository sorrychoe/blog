# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for normal distribution

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

def random_walk_z(n_sim:int, n_looks:int, drift:float=0.0, seed:int=42):
    """z-statistics at each look: Z_k = S_k / sqrt(k), S_k a Gaussian random walk

    drift is the expected z-statistic at the FINAL look (0 under H0)"""

    rng = np.random.default_rng(seed)
    increments = rng.standard_normal((n_sim, n_looks)) + drift / np.sqrt(n_looks)
    S = increments.cumsum(axis=1)
    return S / np.sqrt(np.arange(1, n_looks + 1))

z_crit = stats.norm.ppf(0.975)
rows = []
for n_looks in [1, 2, 5, 14, 30, 100, 1000]:
    Z = random_walk_z(10_000, n_looks)
    rows.append({"number of looks": n_looks,
                 "false positive rate (stop at first p<0.05)": np.mean((np.abs(Z) > z_crit).any(axis=1))})
pd.DataFrame(rows)

# one A/A experiment that "wins" by peeking
Z = random_walk_z(200, 100, seed=1)
idx = np.argmax((np.abs(Z) > z_crit).any(axis=1) & (np.abs(Z[:, -1]) < 1))
plt.figure(figsize=(9, 4))
plt.plot(np.arange(1, 101), Z[idx])
plt.axhline(z_crit, color="red", linestyle="--"); plt.axhline(-z_crit, color="red", linestyle="--")
plt.xlabel("look"); plt.ylabel("z-statistic")
plt.title("An A/A test crosses ±1.96 at some point, but ends unremarkable")
plt.show()

def find_boundary_constant(n_looks:int, shape:str, alpha:float=0.05, n_sim:int=400_000, seed:int=0):
    """Monte Carlo constant c such that P(any |Z_k| > c * w_k | H0) = alpha"""

    Z = random_walk_z(n_sim, n_looks, seed=seed)
    k = np.arange(1, n_looks + 1)
    w = np.ones(n_looks) if shape == "pocock" else np.sqrt(n_looks / k)  # OBF: c * sqrt(K/k)
    max_stat = np.max(np.abs(Z) / w, axis=1)
    return np.quantile(max_stat, 1 - alpha), w

K = 5
c_p, w_p = find_boundary_constant(K, "pocock")
c_o, w_o = find_boundary_constant(K, "obf")
print(f"Pocock constant: {c_p:.3f}  (published: 2.413)")
print(f"OBF constant   : {c_o:.3f}  (published: 2.040)")
pd.DataFrame({"look": range(1, K + 1), "Pocock |z| >": c_p * w_p, "OBF |z| >": c_o * w_o,
              "naive |z| >": z_crit}).round(3)

def sequential_operating_characteristics(boundary:np.ndarray, drift:float, n_sim:int=100_000, seed:int=123):
    """rejection rate and average sample (as fraction of max) for a K-look design"""

    Z = random_walk_z(n_sim, len(boundary), drift=drift, seed=seed)
    crossed = np.abs(Z) > boundary
    rejected = crossed.any(axis=1)
    stop_look = np.where(rejected, crossed.argmax(axis=1) + 1, len(boundary))
    return rejected.mean(), (stop_look / len(boundary)).mean()


drift_80 = z_crit + stats.norm.ppf(0.8)  # effect size giving 80% power for a fixed-horizon test
rows = []
for name, boundary in [("fixed horizon (1 look)", None), ("naive peeking", np.full(K, z_crit)),
                       ("Pocock", c_p * w_p), ("O'Brien-Fleming", c_o * w_o)]:
    if boundary is None:
        Z = random_walk_z(100_000, 1, seed=5)
        Z1 = random_walk_z(100_000, 1, drift=drift_80, seed=6)
        rows.append({"design": name, "FPR (H0)": np.mean(np.abs(Z) > z_crit),
                     "power (H1)": np.mean(np.abs(Z1) > z_crit), "avg sample used (H1)": 1.0})
        continue
    fpr, _ = sequential_operating_characteristics(boundary, 0.0)
    power, asn = sequential_operating_characteristics(boundary, drift_80)
    rows.append({"design": name, "FPR (H0)": fpr, "power (H1)": power, "avg sample used (H1)": asn})
pd.DataFrame(rows).round(3)

def msprt_pvalues(x:np.ndarray, V:float, tau2:float):
    """always-valid p-values for H0: mean(x) = 0, x_i ~ N(theta, V), mixing prior N(0, tau2)"""

    n = np.arange(1, len(x) + 1)
    xbar = np.cumsum(x) / n
    log_lambda = 0.5 * np.log(V / (V + n * tau2)) + (n ** 2 * tau2 * xbar ** 2) / (2 * V * (V + n * tau2))
    return np.minimum.accumulate(np.minimum(1.0, np.exp(-log_lambda)))

# A/A check: 2,000 experiments, 5,000 paired observations each, monitored after EVERY observation
rng = np.random.default_rng(42)
V, tau2 = 1.0, 0.05 ** 2
ever_rejected_msprt, ever_rejected_naive = [], []
for _ in range(2000):
    x = rng.normal(0, np.sqrt(V), 5000)
    ever_rejected_msprt.append(msprt_pvalues(x, V, tau2)[-1] < 0.05)
    z = np.cumsum(x) / np.sqrt(V * np.arange(1, 5001))
    ever_rejected_naive.append((np.abs(z[99:]) > z_crit).any())  # naive peeking from n=100 on
print(f"FPR naive continuous peeking: {np.mean(ever_rejected_naive):.3f}")
print(f"FPR mSPRT (always valid)    : {np.mean(ever_rejected_msprt):.3f}  (guaranteed <= 0.05)")

# data load: stream users in assignment order and pair the k-th treatment user with the k-th control user
df = pd.read_csv("data/ab_test_data.csv").sort_values(["assign_date", "user_id"])
t = df[df.group == "treatment"]
c = df[df.group == "control"]
n_pairs = min(len(t), len(c))
day_of_pair = pd.to_datetime(t.assign_date.values[:n_pairs])

def monitor(metric:str, tau2:float):
    """always-valid and naive p-values over the course of the experiment"""

    x = t[metric].values[:n_pairs] - c[metric].values[:n_pairs]
    V = t[metric].var() + c[metric].var()  # ponytail: plug-in variance from full data; estimate it sequentially in production
    p_av = msprt_pvalues(x, V, tau2)
    n = np.arange(1, n_pairs + 1)
    p_naive = 2 * (1 - stats.norm.cdf(np.abs(np.cumsum(x) / np.sqrt(V * n))))
    return p_av, p_naive

# tau: the scale of effects we expect -- about the MDE (conversion: ~1%p, revenue: ~$1)
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
for ax, (metric, tau) in zip(axes, [("converted", 0.01), ("revenue", 1.0)]):
    p_av, p_naive = monitor(metric, tau ** 2)
    ax.plot(p_naive, label="naive p-value (invalid if peeked)", alpha=0.7)
    ax.plot(p_av, label="always-valid p-value (mSPRT)")
    ax.axhline(0.05, color="red", linestyle="--")
    ax.set_yscale("log"); ax.set_ylim(1e-3, 1.05)
    ax.set_title(metric); ax.set_xlabel("pairs observed"); ax.legend()
    print(f"{metric}: min naive p over the test = {p_naive[100:].min():.4f}, final always-valid p = {p_av[-1]:.4f}")
plt.show()
