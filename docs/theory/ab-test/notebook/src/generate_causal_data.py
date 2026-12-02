"""Generate the non-randomized datasets for Quasi_Experiments & Causal_Inference.

1) data/geo_panel.csv  -- weekly sales of 40 regions over 52 weeks (DiD, Synthetic Control)
   log(sales_it) = a_i + season_t + growth_i * t/52 + b_i * f_t + noise
   - "rollout": 8 regions picked because they are the BIGGEST markets (high a_i, not
     faster growth) get free shipping from week 36: +4% sales  -> parallel trends hold.
   - "pilot": 1 region picked because it is FAST GROWING gets a new app from
     week 40: +6% sales                                          -> parallel trends fail.
   - "control": the other 31 regions.

2) data/vip_threshold.csv -- customers whose last-quarter spend >= 500 become VIP (RDD)
   next-quarter spend jumps by +40 at the threshold; smooth (nonlinear) elsewhere.

3) data/membership.csv -- observational data: users self-select into a paid membership
   - heavier / longer-tenured users join more often (confounding)
   - a randomly sent promo email ("encouraged") raises the joining probability (instrument)
   - effect of joining on next-month spend: 15 + 8 * z_spend (heterogeneous, ATE = 15)

Run from the `notebook/` folder:  python3 src/generate_causal_data.py
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)

# ---------------------------------------------------------------- 1) geo panel
R, W = 40, 52
weeks = np.arange(1, W + 1)
a = rng.normal(np.log(20_000), 0.5, R)
growth = rng.normal(0.08, 0.04, R)
b = rng.normal(0, 1, R)
f = np.cumsum(rng.normal(0, 0.01, W))                     # common shock (e.g. macro demand)
season = 0.06 * np.sin(2 * np.pi * weeks / 52) + 0.08 * (weeks >= 47)  # holiday peak

order_size = np.argsort(-a)
rollout = order_size[:8]                                   # biggest markets
rest = np.setdiff1d(np.arange(R), rollout)
pilot = rest[np.argsort(growth[rest])[-3]]                 # a fast-growing market (3rd fastest of the rest)
group = np.full(R, "control", dtype=object)
group[rollout] = "rollout"
group[pilot] = "pilot"

effect = np.zeros((R, W))
effect[rollout] = np.log(1.04) * (weeks >= 36)
effect[pilot] = np.log(1.06) * (weeks >= 40)
log_sales = (a[:, None] + season[None, :] + growth[:, None] * weeks[None, :] / 52
             + b[:, None] * f[None, :] + effect + rng.normal(0, 0.012, (R, W)))
geo = pd.DataFrame({
    "region": np.repeat([f"region_{i:02d}" for i in range(R)], W),
    "week": np.tile(weeks, R),
    "group": np.repeat(group, W),
    "sales": np.exp(log_sales).ravel().round(0),
})

# ---------------------------------------------------------- 2) VIP threshold
n = 6000
score = rng.gamma(4, 110, n)                               # last-quarter spend
vip = (score >= 500).astype(int)
next_spend = (60 + 0.55 * score + 0.00025 * (score - 500) ** 2 + 40 * vip
              + rng.normal(0, 45, n))
rdd = pd.DataFrame({"customer_id": np.arange(1, n + 1), "last_quarter_spend": score.round(2),
                    "vip": vip, "next_quarter_spend": next_spend.round(2)})

# ---------------------------------------------------------- 3) membership
n = 20_000
age = rng.normal(38, 10, n).clip(18, 75).round()
tenure = rng.gamma(2, 12, n).round()                       # months
past_spend = rng.lognormal(4.3 + 0.01 * tenure, 0.6)
is_mobile = (rng.random(n) < 0.6).astype(int)
encouraged = (rng.random(n) < 0.5).astype(int)             # randomized promo email

z_spend = (np.log(past_spend) - np.log(past_spend).mean()) / np.log(past_spend).std()
z_tenure = (tenure - tenure.mean()) / tenure.std()
logit = -1.6 + 1.0 * z_spend + 0.5 * z_spend ** 2 + 0.4 * z_tenure - 0.02 * (age - 38) + 1.3 * encouraged
u = rng.random(n)
joined = (u < 1 / (1 + np.exp(-logit))).astype(int)
# compliers: would join if emailed, would not otherwise (used only to report the true LATE)
p1 = 1 / (1 + np.exp(-(logit - 1.3 * encouraged + 1.3)))
p0 = 1 / (1 + np.exp(-(logit - 1.3 * encouraged)))

tau = 15 + 8 * z_spend                                     # individual effect, mean 15
baseline = (80 + 35 * z_spend + 12 * z_spend ** 2 + 10 * z_tenure + 0.4 * (age - 38)
            + 15 * is_mobile * (age < 30))
spend_next = baseline + tau * joined + rng.normal(0, 30, n)
membership = pd.DataFrame({"user_id": np.arange(1, n + 1), "age": age, "tenure_months": tenure,
                           "past_spend": past_spend.round(2), "is_mobile": is_mobile,
                           "encouraged": encouraged, "joined": joined,
                           "spend_next": spend_next.round(2)})

if __name__ == "__main__":
    geo.to_csv("data/geo_panel.csv", index=False)
    rdd.to_csv("data/vip_threshold.csv", index=False)
    membership.to_csv("data/membership.csv", index=False)
    print("geo groups:", geo.drop_duplicates("region").group.value_counts().to_dict())
    print(f"membership: join rate {joined.mean():.3f}, true ATE {tau.mean():.2f}, "
          f"true ATT {tau[joined == 1].mean():.2f}, true LATE {np.sum(tau * (p1 - p0)) / np.sum(p1 - p0):.2f}")
