# import librarys
import numpy as np # for numerical computation
import pandas as pd # for load csv data
import matplotlib.pyplot as plt # for visualization
from scipy import stats # for beta & normal distributions
from scipy.special import betaln # for the closed-form probability

# for ignore the warning message
import warnings
warnings.filterwarnings("ignore")

# data load
df = pd.read_csv("data/ab_test_data.csv")
t = df[df.group == "treatment"]
c = df[df.group == "control"]
x_a, n_a = c.converted.sum(), len(c)   # A = control
x_b, n_b = t.converted.sum(), len(t)   # B = treatment
print(f"A: {x_a}/{n_a} = {x_a / n_a:.4f}   B: {x_b}/{n_b} = {x_b / n_b:.4f}")

def prob_b_beats_a(a_A:float, b_A:float, a_B:int, b_B:float):
    """closed-form P(theta_B > theta_A) for Beta posteriors, integer a_B (Stucchio, 2015)"""

    i = np.arange(a_B)
    log_terms = betaln(a_A + i, b_A + b_B) - np.log(b_B + i) - betaln(1 + i, b_B) - betaln(a_A, b_A)
    return np.exp(log_terms).sum()


def posterior_summary(x_a, n_a, x_b, n_b, prior=(1, 1), n_draws=200_000, seed=42):
    """posterior draws, P(B>A), expected losses and the lift's credible interval"""

    rng = np.random.default_rng(seed)
    a0, b0 = prior
    theta_a = rng.beta(a0 + x_a, b0 + n_a - x_a, n_draws)
    theta_b = rng.beta(a0 + x_b, b0 + n_b - x_b, n_draws)
    lift = theta_b / theta_a - 1
    return {"P(B > A)": np.mean(theta_b > theta_a),
            "expected loss if ship B": np.mean(np.maximum(theta_a - theta_b, 0)),
            "expected loss if keep A": np.mean(np.maximum(theta_b - theta_a, 0)),
            "lift mean": lift.mean(),
            "lift 95% CrI low": np.quantile(lift, 0.025),
            "lift 95% CrI high": np.quantile(lift, 0.975)}, theta_a, theta_b

summary, theta_a, theta_b = posterior_summary(x_a, n_a, x_b, n_b)
exact = prob_b_beats_a(1 + x_a, 1 + n_a - x_a, 1 + x_b, 1 + n_b - x_b)
print(f"P(B > A): Monte Carlo {summary['P(B > A)']:.4f} | closed form {exact:.4f}")
pd.Series(summary).round(5)

fig, axes = plt.subplots(1, 2, figsize=(12, 4))
axes[0].hist(theta_a, bins=100, alpha=0.6, density=True, label="A (control)")
axes[0].hist(theta_b, bins=100, alpha=0.6, density=True, label="B (treatment)")
axes[0].set_title("Posterior conversion rates"); axes[0].legend()
lift = theta_b / theta_a - 1
axes[1].hist(lift, bins=100, density=True)
axes[1].axvline(0, color="red", linestyle="--"); axes[1].axvline(0.06, color="black", linestyle=":", label="true lift (+6%)")
axes[1].set_title("Posterior relative lift"); axes[1].legend()
plt.show()

# frequentist comparison: with a flat prior, P(B > A) is close to 1 - one-sided p-value
p_pool = (x_a + x_b) / (n_a + n_b)
z = (x_b / n_b - x_a / n_a) / np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
print(f"1 - one-sided p-value = {stats.norm.cdf(z):.4f}   vs   P(B > A) = {summary['P(B > A)']:.4f}")

def stucchio_decision(summary:dict, epsilon:float):
    """choose a variant if its expected loss is below the threshold of caring"""

    if summary["expected loss if ship B"] < epsilon:
        return "ship B"
    if summary["expected loss if keep A"] < epsilon:
        return "keep A"
    return "keep collecting data"


for eps in [0.0001, 0.0005, 0.001]:
    print(f"threshold of caring = {eps * 100:.2f}%p -> {stucchio_decision(summary, eps)}")

# informative priors centered on the historical rate (~9%), with increasing strength
rows = []
for name, prior in [("flat Beta(1,1)", (1, 1)),
                    ("weak: 100 pseudo-users", (9, 91)),
                    ("strong: 10,000 pseudo-users", (900, 9100)),
                    ("very strong: 100,000 pseudo-users", (9000, 91000))]:
    s, _, _ = posterior_summary(x_a, n_a, x_b, n_b, prior=prior)
    rows.append({"prior": name, **s})
pd.DataFrame(rows).set_index("prior").round(5)

rng = np.random.default_rng(42)
mu_a = rng.normal(c.revenue.mean(), c.revenue.std() / np.sqrt(len(c)), 200_000)
mu_b = rng.normal(t.revenue.mean(), t.revenue.std() / np.sqrt(len(t)), 200_000)
print(f"P(revenue_B > revenue_A) = {np.mean(mu_b > mu_a):.4f}")
print(f"expected loss if ship B  = ${np.mean(np.maximum(mu_a - mu_b, 0)):.4f} per user")
print(f"95% CrI of difference    = ({np.quantile(mu_b - mu_a, 0.025):.3f}, {np.quantile(mu_b - mu_a, 0.975):.3f})")

def peek_until_confident(p_a, p_b, n_per_day=1500, days=28, threshold=0.95, rng=None):
    """check P(B>A) daily with a flat prior; stop at the first day it exceeds threshold"""

    x_a = x_b = n = 0
    for _ in range(days):
        x_a += rng.binomial(n_per_day, p_a); x_b += rng.binomial(n_per_day, p_b); n += n_per_day
        # normal approximation of the Beta posteriors for speed
        m_a, m_b = (x_a + 1) / (n + 2), (x_b + 1) / (n + 2)
        sd = np.sqrt(m_a * (1 - m_a) / n + m_b * (1 - m_b) / n)
        if stats.norm.cdf((m_b - m_a) / sd) > threshold:
            return True
    return False


rng = np.random.default_rng(0)
fpr = np.mean([peek_until_confident(0.09, 0.09, rng=rng) for _ in range(2000)])
print(f"A/A tests declared 'B wins' with daily peeking at P(B>A) > 95%: {fpr:.1%}  (one-sided nominal: 5%)")

# Deng's point: if the true effects really come from the prior, stopped tests are still right ~95% of the time.
# Here: effects drawn from a realistic prior -- most changes do ~nothing, symmetric around 0.
rng = np.random.default_rng(1)
correct = stopped = 0
for _ in range(3000):
    rel_effect = rng.normal(0, 0.03)                 # prior over true lifts: N(0, 3%)
    p_a = 0.09
    p_b = p_a * (1 + rel_effect)
    if peek_until_confident(p_a, p_b, rng=rng):
        stopped += 1
        correct += p_b > p_a
print(f"stopped as 'B wins': {stopped}, of which B truly better: {correct / stopped:.1%}")
