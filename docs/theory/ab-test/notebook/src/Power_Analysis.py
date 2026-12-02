# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for normal quantiles
from statsmodels.stats.power import NormalIndPower # for power analysis
from statsmodels.stats.proportion import proportion_effectsize # for Cohen's h

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
c = df[df.group == "control"]

# planning inputs (estimated from control / historical data)
baseline_cr = c.converted.mean()
revenue_sd = c.revenue.std()
daily_users = len(df) / df.assign_date.nunique()
print(f"baseline conversion: {baseline_cr:.4f}")
print(f"revenue per user: mean={c.revenue.mean():.2f}, sd={revenue_sd:.2f}")
print(f"eligible users per day: {daily_users:.0f}")

def sample_size_per_group(sigma2:float, mde:float, alpha:float=0.05, power:float=0.8):
    """n per group for a two-sided test, from the formula in Part 2"""

    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)
    return int(np.ceil(2 * sigma2 * (z_alpha + z_beta) ** 2 / mde ** 2))


def mde_for_n(sigma2:float, n:int, alpha:float=0.05, power:float=0.8):
    """minimum detectable effect (absolute) for n per group"""

    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_beta = stats.norm.ppf(power)
    return (z_alpha + z_beta) * np.sqrt(2 * sigma2 / n)

sigma2_cr = baseline_cr * (1 - baseline_cr)

rows = []
for rel_mde in [0.02, 0.05, 0.06, 0.10, 0.20]:
    abs_mde = baseline_cr * rel_mde
    n = sample_size_per_group(sigma2_cr, abs_mde)
    rows.append({"relative MDE": f"{rel_mde:.0%}", "absolute MDE (%p)": round(abs_mde * 100, 3),
                 "n per group": n, "days needed": round(2 * n / daily_users, 1)})
pd.DataFrame(rows)

# cross-check with statsmodels (uses Cohen's h, an arcsine-transformed effect size)
h = proportion_effectsize(baseline_cr * 1.06, baseline_cr)
n_sm = NormalIndPower().solve_power(effect_size=h, alpha=0.05, power=0.8, ratio=1.0)
print(f"statsmodels n per group for +6% relative: {np.ceil(n_sm):.0f}")

n_actual = len(df) // 2
mde_cr = mde_for_n(sigma2_cr, n_actual)
mde_rev = mde_for_n(revenue_sd ** 2, n_actual)
print(f"conversion MDE: {mde_cr * 100:.2f}%p  ({mde_cr / baseline_cr:.1%} relative)")
print(f"revenue    MDE: ${mde_rev:.2f}  ({mde_rev / c.revenue.mean():.1%} relative)")

# power curve: power as a function of n for several effect sizes
n_grid = np.linspace(1_000, 150_000, 300)
z_alpha = stats.norm.ppf(0.975)

plt.figure(figsize=(8, 5))
for rel in [0.03, 0.06, 0.10]:
    delta = baseline_cr * rel
    power = stats.norm.cdf(delta / np.sqrt(2 * sigma2_cr / n_grid) - z_alpha)
    plt.plot(n_grid, power, label=f"true lift +{rel:.0%}")
plt.axhline(0.8, color="gray", linestyle="--")
plt.axvline(n_actual, color="red", linestyle=":", label="our test (n per group)")
plt.xlabel("users per group")
plt.ylabel("power")
plt.title("Power curves for conversion (baseline %.1f%%)" % (baseline_cr * 100))
plt.legend()
plt.show()

def simulated_power(p_c:float, p_t:float, n:int, n_sim:int=5000, alpha:float=0.05, seed:int=42):
    """fraction of simulated experiments that reject H0"""

    rng = np.random.default_rng(seed)
    x_c = rng.binomial(n, p_c, n_sim)
    x_t = rng.binomial(n, p_t, n_sim)
    p_pool = (x_c + x_t) / (2 * n)
    z = (x_t - x_c) / n / np.sqrt(p_pool * (1 - p_pool) * 2 / n)
    return np.mean(np.abs(z) > stats.norm.ppf(1 - alpha / 2))

n_needed = sample_size_per_group(sigma2_cr, baseline_cr * 0.06)
print(f"power at n={n_actual:,}  : {simulated_power(baseline_cr, baseline_cr * 1.06, n_actual):.3f}")
print(f"power at n={n_needed:,} : {simulated_power(baseline_cr, baseline_cr * 1.06, n_needed):.3f}  (target 0.80)")

rng = np.random.default_rng(0)
n_sim = 5000
p_t_true = baseline_cr * 1.06
x_c = rng.binomial(n_actual, baseline_cr, n_sim)
x_t = rng.binomial(n_actual, p_t_true, n_sim)
lift_hat = (x_t / n_actual) / (x_c / n_actual) - 1
p_pool = (x_c + x_t) / (2 * n_actual)
z = (x_t - x_c) / n_actual / np.sqrt(p_pool * (1 - p_pool) * 2 / n_actual)
significant = z > stats.norm.ppf(0.975)

print(f"power (share of significant wins): {significant.mean():.1%}")
print(f"true lift                     : +6.0%")
print(f"mean estimated lift, all tests: {lift_hat.mean():+.1%}")
print(f"mean estimated lift, winners  : {lift_hat[significant].mean():+.1%}  <- exaggeration ratio {lift_hat[significant].mean() / 0.06:.1f}x")

plt.hist(lift_hat, bins=60, alpha=0.5, label="all experiments")
plt.hist(lift_hat[significant], bins=30, alpha=0.8, label="significant only")
plt.axvline(0.06, color="black", linestyle="--", label="true lift")
plt.xlabel("estimated relative lift")
plt.legend()
plt.show()

# Gelman & Carlin (2014): exaggeration ratio E[|est| / true | significant] as a function of power
rows = []
for days in [2, 4, 7, 14, 21, 42]:
    n = int(daily_users * days / 2)
    x_c = rng.binomial(n, baseline_cr, 20000)
    x_t = rng.binomial(n, p_t_true, 20000)
    p_pool = (x_c + x_t) / (2 * n)
    z = (x_t - x_c) / n / np.sqrt(p_pool * (1 - p_pool) * 2 / n)
    sig = np.abs(z) > stats.norm.ppf(0.975)
    lift = (x_t / x_c) - 1
    rows.append({"test days": days, "n per group": n, "power": sig.mean(),
                 "exaggeration ratio": np.abs(lift[sig]).mean() / 0.06,
                 "Type S (wrong sign | sig)": (lift[sig] < 0).mean()})
pd.DataFrame(rows).round(3)
