"""Load transactions into SQLite, run rules.sql, and measure how well the rules work."""
import sqlite3, csv, gzip, json, os, time

DB = "fraud.db"
if os.path.exists(DB): os.remove(DB)
con = sqlite3.connect(DB)
src = "transactions.csv" if os.path.exists("transactions.csv") else None
f = open(src) if src else gzip.open("transactions.csv.gz", "rt")
r = csv.DictReader(f)
con.execute("""CREATE TABLE transactions (txn_id TEXT, customer_id TEXT, ts TEXT, amount REAL, category TEXT,
  channel TEXT, city TEXT, lat REAL, lon REAL, home_city TEXT, dist_from_home_km REAL, is_fraud INTEGER, fraud_type TEXT)""")
con.executemany("INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ([x[k] for k in r.fieldnames] for x in r))
con.commit()
t = time.time()
con.executescript(open("rules.sql").read())
print(f"rules ran in {time.time()-t:.1f}s")

q = lambda s: con.execute(s).fetchall()
def metrics(cond):
    tp, fp, fn = q(f"""SELECT SUM(({cond}) AND is_fraud), SUM(({cond}) AND NOT is_fraud), SUM(NOT ({cond}) AND is_fraud) FROM scored""")[0]
    tp, fp, fn = tp or 0, fp or 0, fn or 0
    return {"alerts": tp + fp, "caught": tp, "false_alarms": fp, "missed": fn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else 0, "recall": round(tp / (tp + fn), 3) if tp + fn else 0}

out = {"total_txns": q("SELECT COUNT(*) FROM scored")[0][0],
       "fraud_txns": q("SELECT SUM(is_fraud) FROM scored")[0][0],
       "fraud_amount": round(q("SELECT SUM(amount) FROM scored WHERE is_fraud")[0][0], 2),
       "days": q("SELECT julianday(MAX(ts))-julianday(MIN(ts)) FROM scored")[0][0]}
out["overall"] = metrics("alert = 1")
out["overall"]["fraud_amount_caught"] = round(q("SELECT SUM(amount) FROM scored WHERE alert AND is_fraud")[0][0] or 0, 2)
out["by_rule"] = {r: metrics(f"{r} > 0") for r in ["r1_card_testing", "r2_night_high_value", "r3_location", "r4_spike_velocity"]}
out["by_fraud_type"] = {ft: {"total": n, "caught": c} for ft, n, c in
    q("SELECT fraud_type, COUNT(*), SUM(alert) FROM scored WHERE is_fraud GROUP BY fraud_type ORDER BY 2 DESC")}
out["thresholds"] = [dict(threshold=th, **metrics(f"risk_score >= {th}")) for th in (20, 30, 40, 50, 60, 80, 100)]
# customers caught: a victim counts as caught if any of their fraud txns alerted
out["victims"] = q("SELECT COUNT(DISTINCT customer_id) FROM scored WHERE is_fraud")[0][0]
out["victims_caught"] = q("SELECT COUNT(DISTINCT customer_id) FROM scored WHERE is_fraud AND alert")[0][0]
out["alerts_per_day"] = round(out["overall"]["alerts"] / out["days"], 1)
out["false_alarms_by_category"] = dict(q("SELECT category, COUNT(*) FROM scored WHERE alert AND NOT is_fraud GROUP BY 1 ORDER BY 2 DESC LIMIT 6"))
out["fraud_by_hour"] = dict(q("SELECT hr, COUNT(*) FROM scored WHERE is_fraud GROUP BY hr"))
out["normal_by_hour"] = dict(q("SELECT hr, COUNT(*) FROM scored WHERE NOT is_fraud GROUP BY hr"))
out["fraud_by_category"] = dict(q("SELECT category, ROUND(SUM(amount),0) FROM scored WHERE is_fraud GROUP BY 1 ORDER BY 2 DESC"))
out["sample_alerts"] = [dict(zip(["txn_id","customer_id","ts","amount","category","city","risk_score","is_fraud","fraud_type"], row)) for row in
    q("SELECT txn_id, customer_id, ts, amount, category, city, risk_score, is_fraud, fraud_type FROM scored WHERE alert ORDER BY risk_score DESC, ts LIMIT 12")]
json.dump(out, open("results.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ["total_txns","fraud_txns","overall","by_rule","by_fraud_type","victims","victims_caught","alerts_per_day","false_alarms_by_category"]}, indent=1))
print(json.dumps(out["thresholds"], indent=0))
