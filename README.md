# Card Fraud Detection Rules 🏦

**Analyst:** Valerie Ingersin · CompTIA Security+ · Google Cybersecurity Certificate
**Date:** December 2026
**Tools:** Python, SQL (SQLite), HTML dashboard

At RBC and EQ Bank I handled client fraud calls: checking account activity, blocking cards and sending cases to the fraud team. In this project I built the other side of that work: **rules that spot fraud automatically** and send the riskiest transactions to an analyst.

👉 **[Open the dashboard](dashboard.html)** (download it and open it in a browser, or view it through GitHub Pages)

---

## Results (version 2)

| Measure | Result |
|---|---|
| Transactions scored | 258,979 (6 months, 1,000 customers) |
| Fraud victims caught | **36 of 40 (90%)** |
| Fraud transactions caught | 119 of 157 (76%) |
| Fraud dollars flagged | $91,396 of $105,478 (87%) |
| Alerts per day for an analyst | **1.6** |
| Alerts that were real fraud | 40% (4 in 10) |

## The 4 rules

Each rule adds risk points. A transaction with **50+ points** becomes an alert.

| Rule | What it looks for | Points |
|---|---|---|
| **R1 Card testing** | 3+ tiny online charges (under $5) in 30 minutes, then a big purchase. Criminals test a stolen card before using it. | 40–60 |
| **R2 Night-time big buy** | $300+ between midnight and 5 a.m. on gift cards, crypto, electronics or jewelry, by a customer who rarely shops at night | 50 |
| **R3 Location** | A purchase 500+ km from home with no travel in the past 30 days, or a jump of 500+ km in under 3 hours ("impossible travel") | 30–50 |
| **R4 Spend spike / speed** | 5× the customer's average amount, or 3+ purchases in one hour | 10–20 |

R4 is weak alone (17,064 flags, 1% fraud), so it only adds a few points. It tips a borderline transaction over 50 but never creates an alert by itself.

The full SQL is in [`rules.sql`](rules.sql).

## Tuning: version 1 → version 2

| | V1 | V2 |
|---|---|---|
| Victims caught | 31 / 40 | **36 / 40** |
| Fraud transactions caught | 59% | **76%** |
| Alerts per day | 1.0 | 1.6 |
| Alerts that were fraud | 50% | 40% |

**The problem I found:** V1's travel rule asked "does this customer often shop far from home?" using their *whole* history. The fraud spree itself added far-away purchases, so the victim looked like a traveller and the rule stayed quiet. Only 17 of 46 out-of-area fraud transactions were caught.

**The fix:** V2 only looks at the **30 days before** the purchase. Out-of-area fraud caught went from **37% to 96%**, for 0.6 more alerts a day.

## Choosing the threshold

| Threshold | Alerts | Fraud caught | Alerts that were fraud |
|---|---|---|---|
| 30 | 1,076 | 78% | 11% |
| 40 | 357 | 76% | 33% |
| **50 (chosen)** | **299** | **76%** | **40%** |
| 60 | 152 | 45% | 47% |
| 80 | 58 | 16% | 43% |

At 50, an analyst gets under 2 alerts a day and still sees 3 out of 4 fraud transactions. Raising it to 60 cuts alerts in half, but misses more than half of the fraud.

## What it misses, and what I'd do next

- **"Quiet" fraud (0 of 6 caught):** small purchases at normal places and times look exactly like the real customer. Rules can't see this. A machine learning model trained on device, IP and merchant history would be the next step.
- **Early card-testing charges:** the first 1–2 tiny charges happen before the "3 in 30 minutes" pattern appears. A bank could hold the card after the 2nd tiny decline instead.
- **False alarms** are mostly real customers buying electronics or jewelry on a trip. Adding a "customer told us they're travelling" flag (a travel notice) would remove many of them.

## How to run it

Python 3 only, no extra packages.

```bash
python3 generate_data.py --customers 1000   # makes transactions.csv (or unzip transactions.csv.gz)
python3 run_rules.py                         # loads SQLite, runs rules.sql, writes results.json
python3 build_dashboard.py                   # writes dashboard.html
```

## About the data

The transactions are **synthetic**: I wrote [`generate_data.py`](generate_data.py) to create them, so there is no real customer data. Normal spending follows each customer's own habits (categories, amounts, times, home city in the Greater Toronto Area). Some honest customers travel or shop at night, so the rules have real false alarms to deal with. Fraud is injected on 4% of customers using 4 common schemes: card testing, account takeover, out-of-area sprees, and "quiet" fraud that looks normal.

Because I designed the fraud patterns myself, these results show how the rules behave. They are not a promise of how they would score on a real bank's data.

---

*Fraud schemes, rules and analysis designed by me from my bank experience. Code written with an AI assistant.*
