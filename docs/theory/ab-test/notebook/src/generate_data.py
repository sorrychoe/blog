"""Generate the synthetic A/B test dataset used by every notebook.

Scenario: an e-commerce company tests a redesigned product page (treatment)
against the current page (control) for 14 days. Randomization unit = user.

Ground truth baked in (so the notebooks can check their estimates against it):
- Purchase rate per user is multiplied by 1.06 in treatment (1.12 for new users).
- Click-through probability per page view is +0.004 (absolute) in treatment.
- Sessions are NOT affected by treatment (useful as an A/A-like metric).
- Pre-period (60 days before the test) behaviour comes from the same latent
  user propensity, so it is a valid CUPED covariate. New users have no history.

Run from the `notebook/` folder:  python3 src/generate_data.py
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(15)
N = 40_000

group = np.where(rng.random(N) < 0.5, "treatment", "control")
treat = group == "treatment"
assign_date = pd.Timestamp("2026-03-02") + pd.to_timedelta(rng.integers(0, 14, N), unit="D")
platform = rng.choice(["web", "ios", "android"], size=N, p=[0.45, 0.30, 0.25])
is_new_user = rng.random(N) < 0.20

# latent user propensities (shared between pre-period and experiment period)
purchase_rate = rng.gamma(shape=0.1, scale=1.5, size=N)         # mean orders per 14 days = 0.15, very heterogeneous
session_rate = rng.gamma(shape=2.0, scale=1.5, size=N)          # mean sessions per 14 days = 3
click_prob = rng.beta(4, 46, size=N)                            # mean CTR = 0.08
order_value = rng.lognormal(mean=3.8, sigma=0.6, size=N)        # user-level typical basket (~$54)

# pre-period: 60 days ~ 60/14 times the 14-day rate; new users have no history
pre_scale = np.where(is_new_user, 0.0, 60 / 14)
pre_sessions = rng.poisson(session_rate * pre_scale)
pre_orders = rng.poisson(purchase_rate * pre_scale)
pre_revenue = np.array([order_value[i] * rng.lognormal(0, 0.3, k).sum() for i, k in enumerate(pre_orders)])

# experiment period
lift = np.where(treat, np.where(is_new_user, 1.12, 1.06), 1.0)
sessions = 1 + rng.poisson(session_rate)                         # every assigned user visits at least once
page_views = sessions + rng.poisson(2.0 * sessions)
clicks = rng.binomial(page_views, np.clip(click_prob + 0.004 * treat, 0, 1))
orders = rng.poisson(purchase_rate * lift)
revenue = np.array([order_value[i] * rng.lognormal(0, 0.3, k).sum() for i, k in enumerate(orders)])

df = pd.DataFrame({
    "user_id": np.arange(1, N + 1),
    "assign_date": assign_date.strftime("%Y-%m-%d"),
    "group": group,
    "platform": platform,
    "is_new_user": is_new_user.astype(int),
    "pre_sessions": pre_sessions,
    "pre_orders": pre_orders,
    "pre_revenue": pre_revenue.round(2),
    "sessions": sessions,
    "page_views": page_views,
    "clicks": clicks,
    "orders": orders,
    "converted": (orders > 0).astype(int),
    "revenue": revenue.round(2),
})

if __name__ == "__main__":
    df.to_csv("data/ab_test_data.csv", index=False)
    print(df.shape)
    print(df.groupby("group")[["converted", "revenue", "sessions", "clicks", "page_views"]].mean())
