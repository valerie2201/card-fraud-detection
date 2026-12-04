-- Card fraud detection rules (SQLite).
-- Each rule adds risk points to a transaction. A transaction with 50+ points becomes an alert.

DROP TABLE IF EXISTS base;
CREATE TABLE base AS
  SELECT t.*,
         CAST(strftime('%H', ts) AS INTEGER) AS hr,
         CAST(strftime('%s', ts) AS INTEGER) AS epoch
  FROM transactions t;
CREATE INDEX idx_base_cust_time ON base(customer_id, epoch);

DROP TABLE IF EXISTS scored;
CREATE TABLE scored AS
WITH
-- each customer's normal behaviour, from all their history (no fraud labels used)
profile AS (
  SELECT customer_id,
         AVG(amount)  AS avg_amt,
         AVG(CASE WHEN hr BETWEEN 0 AND 4 THEN 1.0 ELSE 0 END) AS night_share,
         AVG(CASE WHEN dist_from_home_km > 500 THEN 1.0 ELSE 0 END) AS travel_share
  FROM base GROUP BY customer_id
),
feat AS (
  SELECT b.*,
         p.avg_amt, p.night_share, p.travel_share,
         -- R1 card testing: tiny online charges by the same card in the last 30 minutes
         (SELECT COUNT(*) FROM base x
            WHERE x.customer_id = b.customer_id AND x.channel = 'online' AND x.amount < 5
              AND x.epoch BETWEEN b.epoch - 1800 AND b.epoch) AS tiny_last_30m,
         -- tiny charges in the 2 hours before a large purchase
         (SELECT COUNT(*) FROM base x
            WHERE x.customer_id = b.customer_id AND x.amount < 5
              AND x.epoch BETWEEN b.epoch - 7200 AND b.epoch - 1) AS tiny_before_2h,
         -- R4 velocity: purchases by the same card in the last hour
         (SELECT COUNT(*) FROM base x
            WHERE x.customer_id = b.customer_id
              AND x.epoch BETWEEN b.epoch - 3600 AND b.epoch) AS txn_last_1h,
         -- R3: has this customer shopped far from home in the 30 days BEFORE today? (travel history)
         (SELECT COUNT(*) FROM base x
            WHERE x.customer_id = b.customer_id AND x.dist_from_home_km > 500
              AND x.epoch BETWEEN b.epoch - 30*86400 AND b.epoch - 86400) AS far_days_prior_30d,
         -- R3 impossible travel: distance from home of the previous purchase
         LAG(dist_from_home_km) OVER (PARTITION BY b.customer_id ORDER BY b.epoch) AS prev_dist,
         LAG(epoch)             OVER (PARTITION BY b.customer_id ORDER BY b.epoch) AS prev_epoch
  FROM base b JOIN profile p USING (customer_id)
)
SELECT *,
  -- R1 card testing
  (CASE WHEN amount < 5 AND channel = 'online' AND tiny_last_30m >= 3 THEN 40 ELSE 0 END)
  + (CASE WHEN amount >= 300 AND tiny_before_2h >= 3 THEN 60 ELSE 0 END)                          AS r1_card_testing,
  -- R2 night-time high value in risky categories (customer is not usually awake at night)
  (CASE WHEN hr BETWEEN 0 AND 4 AND amount >= 300
             AND category IN ('gift_cards','crypto_exchange','electronics','jewelry')
             AND night_share < 0.10 THEN 50 ELSE 0 END)                                          AS r2_night_high_value,
  -- R3 far from home with no travel in the last 30 days (v2), or a jump of 500+ km in under 3 hours
  (CASE WHEN dist_from_home_km > 500 AND amount >= 50 AND far_days_prior_30d = 0 THEN 50 ELSE 0 END)
  + (CASE WHEN prev_dist IS NOT NULL AND ABS(dist_from_home_km - prev_dist) > 500
             AND epoch - prev_epoch < 10800 THEN 30 ELSE 0 END)                                  AS r3_location,
  -- R4 spending spike: 5x the customer's average, or 3+ purchases in one hour
  (CASE WHEN amount > 5 * avg_amt AND amount >= 250 THEN 20 ELSE 0 END)
  + (CASE WHEN txn_last_1h >= 3 THEN 10 ELSE 0 END)                                              AS r4_spike_velocity
FROM feat;

ALTER TABLE scored ADD COLUMN risk_score INTEGER;
UPDATE scored SET risk_score = r1_card_testing + r2_night_high_value + r3_location + r4_spike_velocity;
ALTER TABLE scored ADD COLUMN alert INTEGER;
UPDATE scored SET alert = CASE WHEN risk_score >= 50 THEN 1 ELSE 0 END;
