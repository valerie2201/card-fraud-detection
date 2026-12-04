"""
Synthetic card-transaction generator (no real customer data).

Builds 6 months of transactions for 2,000 customers in the Greater Toronto Area,
then injects realistic fraud patterns. Fraud is noisy on purpose: some fraud looks
normal, and some normal customers look suspicious (travel, big purchases),
so the detection rules are tested honestly.
"""
import random, csv, math, datetime as dt, argparse

CATEGORIES = {
    # category: (weight, mean amount, sd)
    "grocery":       (24, 70, 35),
    "gas":           (14, 55, 20),
    "restaurant":    (16, 38, 22),
    "pharmacy":      (6, 30, 18),
    "transit":       (8, 12, 6),
    "online_retail": (12, 85, 60),
    "entertainment": (6, 45, 30),
    "utilities":     (4, 120, 50),
    "electronics":   (3, 260, 180),
    "travel":        (2, 420, 250),
    "gift_cards":    (1, 60, 40),
    "jewelry":       (1, 300, 200),
    "crypto_exchange": (1, 150, 120),
}
GTA = [("Toronto", 43.6532, -79.3832), ("Scarborough", 43.7764, -79.2318),
       ("Mississauga", 43.5890, -79.6441), ("Markham", 43.8561, -79.3370),
       ("North York", 43.7615, -79.4111), ("Brampton", 43.7315, -79.7624)]
FAR = [("Montreal", 45.5019, -73.5674), ("Vancouver", 49.2827, -123.1207),
       ("Lagos", 6.5244, 3.3792), ("Bucharest", 44.4268, 26.1025),
       ("Miami", 25.7617, -80.1918), ("Manila", 14.5995, 120.9842)]

def km(a, b):
    R = 6371
    la1, lo1, la2, lo2 = map(math.radians, [a[0], a[1], b[0], b[1]])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))

def amount(cat, rng):
    _, mu, sd = CATEGORIES[cat]
    return round(max(1.0, rng.gauss(mu, sd)), 2)

def main(seed=7, customers=2000, out="transactions.csv"):
    rng = random.Random(seed)
    start = dt.datetime(2025, 12, 1)
    days = 182
    cats, weights = list(CATEGORIES), [v[0] for v in CATEGORIES.values()]
    rows, tid = [], 0

    def add(cust, ts, cat, amt, city, lat, lon, channel, fraud, ftype):
        nonlocal tid
        tid += 1
        rows.append({
            "txn_id": f"T{tid:07d}", "customer_id": cust["id"], "ts": ts.isoformat(sep=" "),
            "amount": amt, "category": cat, "channel": channel,
            "city": city, "lat": round(lat, 4), "lon": round(lon, 4),
            "home_city": cust["home"][0], "dist_from_home_km": round(km((lat, lon), cust["home"][1:]), 1),
            "is_fraud": int(fraud), "fraud_type": ftype,
        })

    custs = []
    for i in range(customers):
        home = rng.choice(GTA)
        custs.append({"id": f"C{i:05d}", "home": home,
                      "rate": rng.uniform(0.6, 3.2),           # purchases per day
                      "night_owl": rng.random() < 0.08,         # legit late-night spenders
                      "traveller": rng.random() < 0.06})        # legit travellers

    # 1) normal spending
    for c in custs:
        for d in range(days):
            day = start + dt.timedelta(days=d)
            for _ in range(int(rng.expovariate(1 / c["rate"]))):
                hour = int(rng.gauss(14, 4)) % 24 if not c["night_owl"] else rng.choice([0, 1, 2, 22, 23, 13, 18])
                ts = day + dt.timedelta(hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
                cat = rng.choices(cats, weights)[0]
                city, lat, lon = c["home"]
                lat += rng.uniform(-0.05, 0.05); lon += rng.uniform(-0.05, 0.05)
                if c["traveller"] and rng.random() < 0.04:
                    city, lat, lon = rng.choice(FAR)
                channel = "online" if cat in ("online_retail", "utilities", "crypto_exchange") or rng.random() < 0.15 else "in_store"
                add(c, ts, cat, amount(cat, rng), city, lat, lon, channel, 0, "")

    # 2) inject fraud on ~4% of customers
    victims = rng.sample(custs, int(customers * 0.04))
    for c in victims:
        when = start + dt.timedelta(days=rng.randint(5, days - 3), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        kind = rng.choices(["card_testing", "account_takeover", "far_away_spree", "quiet_fraud"], [3, 3, 3, 1])[0]
        if kind == "card_testing":
            # several tiny online charges in minutes, then a big one
            for k in range(rng.randint(3, 7)):
                add(c, when + dt.timedelta(minutes=k * rng.randint(1, 4)), "online_retail",
                    round(rng.uniform(0.5, 4.99), 2), "Online", c["home"][1], c["home"][2], "online", 1, kind)
            add(c, when + dt.timedelta(minutes=30 + rng.randint(0, 90)), rng.choice(["electronics", "gift_cards"]),
                round(rng.uniform(400, 1800), 2), "Online", c["home"][1], c["home"][2], "online", 1, kind)
        elif kind == "account_takeover":
            # night-time high-value buys in risky categories
            for k in range(rng.randint(2, 4)):
                t = when.replace(hour=rng.choice([1, 2, 3, 4])) + dt.timedelta(minutes=k * rng.randint(5, 25))
                add(c, t, rng.choice(["gift_cards", "crypto_exchange", "electronics", "jewelry"]),
                    round(rng.uniform(350, 2500), 2), "Online", c["home"][1], c["home"][2], "online", 1, kind)
        elif kind == "far_away_spree":
            city, lat, lon = rng.choice(FAR)
            for k in range(rng.randint(2, 5)):
                add(c, when + dt.timedelta(minutes=k * rng.randint(10, 60)),
                    rng.choice(["electronics", "jewelry", "restaurant", "grocery"]),
                    round(rng.uniform(80, 1500), 2), city, lat, lon, "in_store", 1, kind)
        else:
            # looks like normal spending: hard to catch with rules
            for k in range(rng.randint(1, 3)):
                cat = rng.choice(["grocery", "restaurant", "online_retail"])
                add(c, when + dt.timedelta(hours=k * 5), cat, amount(cat, rng) * 1.5,
                    c["home"][0], c["home"][1], c["home"][2], "online", 1, kind)

    rows.sort(key=lambda r: (r["ts"], r["txn_id"]))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    n_f = sum(r["is_fraud"] for r in rows)
    print(f"{len(rows):,} transactions, {n_f} fraud ({n_f/len(rows):.3%}), {len(victims)} victim customers -> {out}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--customers", type=int, default=2000)
    ap.add_argument("--out", default="transactions.csv")
    a = ap.parse_args()
    main(a.seed, a.customers, a.out)
