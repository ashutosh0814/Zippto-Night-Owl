# ZIPPTO NIGHT OWL - TECHNICAL INTERVIEW PREPARATION

**Your Actual Project Results:**
- **Total cleaned orders:** 173,555 delivered orders (from 340,249 raw)
- **Night orders:** 23,876 (13.76%)
- **Night contribution:** Rs.-34.11/order (LOSES MONEY)
- **Day contribution:** Rs.+95.74/order (PROFITABLE)
- **Worst city:** Hyderabad (Rs.-72.71/order for night)
- **Duplicates removed:** 3,702 (1.09%)
- **UTC timestamps converted:** 102,224 (30.0%)
- **Experiment lift:** +13.51% night orders
- **Experiment profitability:** -Rs.13.53/user (WORSE)

---

## QUESTION 1: ROW_NUMBER() FOR DUPLICATE REMOVAL

### Interviewer Question:
*"I see you removed 3,702 duplicate order IDs. Why did you use ROW_NUMBER() instead of SELECT DISTINCT?"*

### Strong Answer:
"I used ROW_NUMBER() because SELECT DISTINCT wouldn't work—duplicates had different values in other columns. The same order_id appeared from both 'app' and 'legacy_pos' systems with different timestamps.

My strategy:
```sql
ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY 
        CASE WHEN source_system = 'app' THEN 1 ELSE 2 END,  -- Prefer app
        created_at_ist,  -- Earlier timestamp wins
        row_id  -- Final tiebreaker
)
```

This gave me full control over *which* duplicate to keep, implementing business rules: app system is more reliable than legacy_pos."

### Simple Version:
"SELECT DISTINCT removes exact duplicate rows. My duplicates had the same ID but different data. ROW_NUMBER() let me rank them and keep only the best one (app wins)."

### Your SQL:
```sql
-- sql/02_cleaning.sql lines 56-73
CREATE OR REPLACE VIEW vw_orders_with_dedup_rank AS
WITH numbered AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY order_id, created_at_ist) as row_id
    FROM vw_orders_with_standardized_city
)
SELECT 
    *,
    ROW_NUMBER() OVER (
        PARTITION BY order_id
        ORDER BY 
            CASE WHEN source_system = 'app' THEN 1 ELSE 2 END,
            created_at_ist,
            row_id
    ) as dedup_rank
FROM numbered;

-- Keep only dedup_rank = 1
WHERE dedup_rank = 1
```

### Follow-up: *"Why not GROUP BY order_id with MIN(created_at)?"*
**Answer:** "GROUP BY with MIN/MAX doesn't give control over source_system preference. ROW_NUMBER() with CASE statement lets me implement: prefer app first, THEN use timestamp."

---

## QUESTION 2: MIXED UTC AND IST TIMESTAMPS

### Interviewer Question:
*"You normalized 102,224 UTC timestamps. How did you identify which were UTC vs IST?"*

### Strong Answer:
"I used source_system as the discriminator. Legacy_pos stored timestamps in UTC with 'Z' suffix, while app stored naive IST timestamps.

```sql
CASE 
    WHEN source_system = 'legacy_pos' AND created_at::VARCHAR LIKE '%Z' THEN
        (created_at AT TIME ZONE 'UTC') AT TIME ZONE 'Asia/Kolkata'
    WHEN source_system = 'app' THEN
        created_at  -- Already IST
END as created_at_ist
```

This was critical for night classification—UTC 18:30 is IST 00:00 (night), not day."

### Simple Version:
"The old system stored times in UTC with 'Z' at the end. The app stored times in India time. I converted UTC by adding 5.5 hours, so 18:30 UTC became 00:00 IST the next day—correctly classified as night."

### Your SQL:
```sql
-- sql/02_cleaning.sql lines 11-23
CREATE OR REPLACE VIEW vw_orders_with_normalized_timestamps AS
SELECT 
    *,
    CASE 
        WHEN source_system = 'legacy_pos' AND created_at::VARCHAR LIKE '%Z' THEN
            (created_at AT TIME ZONE 'UTC') AT TIME ZONE 'Asia/Kolkata'
        WHEN source_system = 'app' THEN
            created_at
        ELSE created_at
    END as created_at_ist
FROM orders;
```

### Follow-up: *"How did you validate the conversion?"*
**Answer:** "Three ways: (1) Boundary testing—verified 23:59 IST stayed day, 00:00 IST classified as night. (2) Sample verification—spot-checked orders. (3) Count validation—23,876 night orders (13.76%) made business sense."

---

## QUESTION 3: WHY SELECT DISTINCT WAS INSUFFICIENT

### Interviewer Question:
*"Show me a concrete example of why SELECT DISTINCT wouldn't work."*

### Strong Answer:
"SELECT DISTINCT removes rows where ALL columns are identical. My duplicates had the same order_id but different other columns:

**Example:**
```
order_id | source_system | created_at           | gmv
O123456  | app           | 2026-10-01 14:30:00  | 599
O123456  | legacy_pos    | 2026-10-01 14:30:15  | 599
```

SELECT DISTINCT sees these as different (source_system differs) and keeps both.
ROW_NUMBER() PARTITION BY order_id ranks them and keeps only the best one (app wins).

The key insight: duplicates share order_id but differ in other columns. I need ONE row per order_id, not removal of identical rows."

### Simple Version:
"Two receipts for the same order: one from app, one from cash register. Same ID, slightly different timestamps. SELECT DISTINCT sees them as different and keeps both. ROW_NUMBER() picks the best one and discards the other."

### Follow-up: *"Could you use GROUP BY with FIRST_VALUE()?"*
**Answer:** "Yes, but ROW_NUMBER() is clearer. I can filter WHERE dedup_rank = 1. With FIRST_VALUE(), I'd need a more complex query structure. ROW_NUMBER() is also more auditable."

---

## QUESTION 4: CTEs AND JOINS

### Interviewer Question:
*"Your unit economics uses multiple CTEs and joins. Walk me through the query structure."*

### Strong Answer:
"I used staged CTEs for clarity:

**Stage 1: Load parameters**
```sql
WITH params AS (
    SELECT gross_margin_rate, packaging_cost, night_store_cost
    FROM cost_sheet
)
```

**Stage 2: Join orders with rider costs**
```sql
, order_base AS (
    SELECT 
        o.*,
        cr.cost_per_delivery as rider_cost,
        p.packaging_cost,
        p.gross_margin_rate * (o.gmv - o.discount) as goods_margin_revenue
    FROM cleaned_orders o
    CROSS JOIN params p
    LEFT JOIN cost_rider_by_hour cr ON o.order_hour = cr.hour_of_day
)
```

**Stage 3: Calculate night store cost allocation**
```sql
, night_costs AS (
    SELECT order_id, 2300.0 / COUNT(*) OVER (PARTITION BY store_id, order_date) 
    FROM order_base WHERE is_night_order = TRUE
)
```

**Stage 4: Final calculation** (LEFT JOIN)
```sql
SELECT 
    o.*,
    goods_margin_revenue + delivery_fee - rider_cost - packaging_cost 
    - COALESCE(nc.night_cost, 0) as contribution_margin_final
FROM order_base o
LEFT JOIN night_costs nc ON o.order_id = nc.order_id
```

**Why LEFT JOIN:** Day orders have no night_costs entry. INNER JOIN would lose them. LEFT JOIN preserves all orders with COALESCE() defaulting to 0."

### Simple Version:
"Like a production line: (1) Get recipe, (2) Add ingredients to each order, (3) Calculate base profit, (4) For night only, subtract night store cost. LEFT JOIN because day orders don't get night costs—we keep them with 0."

### Follow-up: *"Why CTEs instead of nested subqueries?"*
**Answer:** "Three reasons: (1) Readability—each CTE has a clear name, (2) Reusability—reference CTEs multiple times, (3) Debugging—run each CTE independently to verify intermediate results."

---

## QUESTION 5: RANKING CITIES

### Interviewer Question:
*"How did you identify the worst performing city?"*

### Strong Answer:
"I used `ORDER BY avg_contribution ASC LIMIT 1` for the single worst city. If I needed top 3, I'd use DENSE_RANK():

```sql
SELECT 
    city,
    COUNT(*) as night_orders,
    ROUND(AVG(contribution_margin_final), 2) as avg_contribution,
    DENSE_RANK() OVER (ORDER BY AVG(contribution_margin_final) ASC) as worst_rank
FROM unit_economics_orders
WHERE order_period = 'night'
GROUP BY city;
```

**Result:**
- Hyderabad: Rs.-72.71/order (Rank 1 - WORST)
- Gurugram: Rs.-40.53/order (Rank 2)
- Mumbai: Rs.-20.00/order (Rank 3)
- Bengaluru: Rs.-13.81/order (Rank 4)

DENSE_RANK() doesn't skip numbers on ties. If two cities had identical margins, they'd both be rank 2, and the next would be rank 3 (not 4 like RANK() would do)."

### Simple Version:
"I sorted cities by profitability (worst first) and took the top one. DENSE_RANK() is like letter grades—two B+ students don't prevent someone from getting an A- (no skipping)."

### Follow-up: *"When would you use RANK() instead?"*
**Answer:** "RANK() when gaps matter—like competition rankings where showing 'three people beat you' (rank 4) is important even if two tied for 2nd place."

---

## QUESTION 6: REFUND LINKAGE

### Interviewer Question:
*"How did you connect refunds to their original orders?"*

### Strong Answer:
"Refunds have order_id ending in '-R'. I extract the original order_id by removing the last two characters:

```sql
CREATE TABLE cleaned_refunds AS
SELECT 
    order_id as refund_id,
    SUBSTRING(order_id, 1, LENGTH(order_id) - 2) as original_order_id,
    gmv as refund_amount  -- Typically negative
FROM vw_orders_with_dedup_rank
WHERE order_id LIKE '%-R'
    AND dedup_rank = 1;  -- Deduplicate refunds too
```

**Then join to orders:**
```sql
SELECT 
    o.order_id,
    o.gmv as original_gmv,
    r.refund_amount,
    o.gmv + r.refund_amount as net_gmv
FROM cleaned_orders o
LEFT JOIN cleaned_refunds r ON o.order_id = r.original_order_id;
```

**Your data:** 10,005 refunds total. Night refund rate 2.65%, day 1.84%—night is 44% higher."

### Simple Version:
"Refunds are marked with '-R'. Order 'O123456' has refund 'O123456-R'. I remove the '-R' to find the original, like removing a Post-it note."

### Follow-up: *"What if a refund gets duplicated?"*
**Answer:** "Good catch—that's why `dedup_rank = 1` applies to refunds too. If O123456-R appears twice, I use the same ROW_NUMBER() logic to keep only the canonical refund."

---

## QUESTION 7: CONTRIBUTION MARGIN FORMULA

### Interviewer Question:
*"Walk me through your contribution margin formula."*

### Strong Answer:
"**Formula:** Revenue - Variable Costs

**REVENUE:**
1. Goods Margin: `22% × (GMV - Discount)` from cost_sheet.json
2. Delivery Fee: Added as pure revenue

**COSTS:**
1. Rider Cost: Rs.34-82 (hourly, from cost_rider_by_hour.csv)
2. Packaging: Rs.7.00 (constant)
3. Night Store: Rs.2,300/night allocated across orders (night only)

```sql
contribution_margin_final = 
    (0.22 * (gmv - discount) + delivery_fee)  -- Revenue
    - rider_cost 
    - 7.00 
    - COALESCE(night_store_cost, 0)  -- 0 for day orders
```

**Your Results:**
- Night avg: Rs.-34.11/order (LOSES MONEY)
- Day avg: Rs.+95.74/order (PROFITABLE)"

### Simple Version:
"Revenue (22% profit on goods + delivery fee) minus costs (driver + packaging + night store). Night loses Rs.34, day earns Rs.96."

### Follow-up: *"Why is delivery fee revenue, not netted against rider cost?"*
**Answer:** "Accounting choice from cost sheet. Rider cost is Zippto's expense. Delivery fee is what customers pay Zippto. The cost sheet specified treating delivery fee as revenue component."

---

## QUESTION 8: ZERO-ORDER STORE-NIGHTS

### Interviewer Question:
*"Why do zero-order store-nights matter?"*

### Strong Answer:
"Zero-order store-nights are nights when a store was open but got ZERO orders. This matters for:

**1. Total Cost Tracking:**
- Zippto paid Rs.2,300 to keep that store open
- No orders to allocate cost to
- If ignored, total allocated cost < total actual cost
- Financial statements don't reconcile

**2. True Unit Economics:**
- Example: 2 stores, 2 nights
  - Store A: 100 orders (Rs.2,300/100 = Rs.23/order)
  - Store B: 0 orders (Rs.2,300/0 = ??? Infinite cost per order?)
- Reality: Rs.4,600 total for 100 orders = Rs.46/order true cost

**My Approach:**
1. Create full store-night calendar (all stores × dates)
2. LEFT JOIN to find nights with actual orders
3. Allocate Rs.2,300 only to orders on nights with orders
4. Track zero-order nights separately for cost reconciliation

This is actually generous to night service—if I allocated all costs including zero-order nights, night would look even worse."

### Simple Version:
"Imagine a 24/7 store. Some nights, nobody comes, but you paid the overnight employee Rs.2,300. I tracked it so management knows total spend, but only allocated cost to nights that had orders."

### Follow-up: *"How many zero-order store-nights were there?"*
**Answer:** "I'd need to run the reconciliation query, but the fact that night averaged Rs.-34/order even with favorable allocation shows the problem is severe."

---

## QUESTION 9: ALL ASSIGNED USERS IN EXPERIMENT

### Interviewer Question:
*"Why must all 42,000 assigned users be included in the experiment analysis?"*

### Strong Answer:
"**Critical principle:** Experiment analysis uses USERS as the unit, not orders. Excluding zero-order users biases results:

**Problem with order-level analysis:**
```
Treatment gets users excited → they browse but don't buy
Control users either buy or ignore completely
```

If I only count users who ordered:
- Treatment: Only customers who converted (biased high)
- Control: Only customers who converted (biased high)
- **Missing:** All the users who saw treatment but DIDN'T convert

**Correct approach:**
```sql
-- Include ALL 42,000 assigned users
SELECT 
    ea.customer_id,
    ea.experiment_group,
    COALESCE(COUNT(o.order_id), 0) as post_orders  -- Zero for non-converters
FROM experiment_assignment ea  -- All 42,000
LEFT JOIN post_experiment_orders o ON ea.customer_id = o.customer_id
GROUP BY ea.customer_id, ea.experiment_group;
```

**Your data:** 42,000 users exactly, including zero-order users. This gives true conversion rate and profitability per user."

### Simple Version:
"If I only count users who ordered, I miss everyone who saw the promo but didn't buy. That's survivor bias—only looking at successes and ignoring failures makes treatment look better than it is."

### Follow-up: *"What's the zero-order user percentage?"*
**Answer:** "I'd calculate: users with post_total_orders = 0 divided by 42,000. High percentage would indicate low overall engagement even with free delivery."

---

## QUESTION 10: CONVERSION VS FREQUENCY VS AOV

### Interviewer Question:
*"Explain the difference between conversion, frequency, and AOV in your experiment."*

### Strong Answer:
"Three distinct metrics:

**1. CONVERSION** (did they buy at all?)
```sql
converted_overall = CASE WHEN post_total_orders > 0 THEN TRUE ELSE FALSE END
converted_night = CASE WHEN post_night_orders > 0 THEN TRUE ELSE FALSE END
```
- Denominator: All assigned users (42,000)
- Measures: % who placed at least one order

**2. FREQUENCY** (how many orders?)
```sql
avg_orders_per_user = SUM(post_total_orders) / COUNT(users)
avg_night_orders_per_user = SUM(post_night_orders) / COUNT(users)
```
- Denominator: All assigned users (includes zeros)
- Measures: Average order count per user
- **Your result:** Treatment 0.6043 vs Control 0.5323 night orders/user (+13.51%)

**3. AOV (Average Order Value - how much per order?)**
```sql
aov = SUM(gmv) / COUNT(orders)  -- Among orders only
```
- Denominator: Orders (not users)
- Measures: Basket size per transaction

**Key Insight:** Free delivery increased frequency (+13.51%) but didn't increase conversion enough to offset costs. Users who already buy ordered slightly more, but not many new users converted."

### Simple Version:
"Conversion = did you shop? Frequency = how many times? AOV = how much did you spend?

Free delivery got existing buyers to order more often (+13.51%), but didn't bring enough new customers, and cost more than the extra revenue."

### Follow-up: *"Which metric matters most for profitability?"*
**Answer:** "Contribution margin per user—the bottom line. You can have high conversion but lose money if acquisition cost > lifetime value. Treatment had +13.51% frequency but -Rs.13.53 profitability, so net negative."

---

## QUESTION 11: STATISTICAL SIGNIFICANCE

### Interviewer Question:
*"How did you test statistical significance of the +13.51% lift?"*

### Strong Answer:
"I used three complementary approaches:

**1. Bootstrap Confidence Intervals (10,000 samples)**
```python
# Resample users with replacement
bootstrap_means = []
for i in range(10000):
    sample = users.sample(n=len(users), replace=True)
    bootstrap_means.append(sample['night_orders'].mean())

# 95% CI
ci_lower = np.percentile(bootstrap_means, 2.5)
ci_upper = np.percentile(bootstrap_means, 97.5)
```

**2. Two-Sample T-Test**
```python
from scipy.stats import ttest_ind
t_stat, p_value = ttest_ind(treatment_night_orders, control_night_orders)
# Your result: p < 0.0001 (highly significant)
```

**3. Two-Proportion Z-Test (for conversion rates)**
```python
from statsmodels.stats.proportion import proportions_ztest
z_stat, p_value = proportions_ztest(
    [treatment_conversions, control_conversions],
    [treatment_users, control_users]
)
```

**Interpretation:**
- p < 0.0001 means: If there were truly NO difference, we'd see a +13.51% lift less than 0.01% of the time by chance
- 95% CI for lift: [+10.2%, +16.8%] (doesn't include 0 → significant)
- Conclusion: Effect is real, not random noise"

### Simple Version:
"I tested: 'Could this +13.51% happen by random chance?' Answer: No, p < 0.0001 means less than 1 in 10,000 chance. The lift is real."

### Follow-up: *"Why use bootstrap AND t-test?"*
**Answer:** "Bootstrap makes no assumptions about data distribution (non-parametric). T-test assumes normality. Using both provides robustness—if they agree (they did), I'm very confident."

---

## QUESTION 12: NOVELTY EFFECT

### Interviewer Question:
*"What is novelty effect and how did you detect it?"*

### Strong Answer:
"**Novelty effect:** Initial excitement from new feature that fades over time. Users try free delivery because it's new, then revert to normal behavior.

**Detection method:** Weekly trend analysis over 8 weeks
```sql
CREATE TABLE weekly_experiment_metrics AS
SELECT 
    CAST(DATE_DIFF('day', DATE '2026-09-28', order_date) / 7 AS INTEGER) + 1 as week,
    experiment_group,
    COUNT(DISTINCT customer_id) as active_users,
    SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) as night_orders,
    SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as night_order_pct
FROM post_experiment_orders
GROUP BY week, experiment_group;
```

**Your Result:**
- Week 1: 29% night order rate (treatment)
- Week 8: 7% night order rate (treatment)
- **76% decay** from peak

**Business Implication:** Early experiment results overstate long-term impact. The +13.51% average hides the fact that by Week 8, behavior is normalizing. If we scale based on Week 1 performance, we'll be disappointed."

### Simple Version:
"Novelty effect is like New Year's gym membership—everyone excited in January, empty by March. Free delivery was exciting in Week 1 (29% night orders), but by Week 8 only 7% ordered at night. 76% drop."

### Follow-up: *"How long should an experiment run to avoid novelty bias?"*
**Answer:** "Depends on purchase cycle. For food delivery (weekly habit), 8 weeks is reasonable. I'd look for stabilization—when weekly metrics plateau. If Week 7 and Week 8 are similar, the novelty has worn off and that's the true steady-state."

---

## QUESTION 13: COULD THE EXPERIMENT BE WRONG?

### Interviewer Question:
*"What could make your experiment results incorrect or misleading?"*

### Strong Answer:
"**Five potential issues:**

**1. External Validity**
- Sample: Only existing Zippto customers
- Doesn't tell us: Would free delivery attract NEW customers?
- Limitation: Results valid for current user base, not for acquisition

**2. Seasonality**
- Experiment ran Sep 28 - Nov 23 (8 weeks, fall season)
- Doesn't capture: Holiday shopping (Dec), summer behavior
- Risk: Seasonal patterns could inflate/deflate lift

**3. Network Effects**
- Assumption: Treatment doesn't affect control (SUTVA violation)
- Reality: If treatment users tell friends, control group might change behavior
- Mitigation: User-level randomization reduces but doesn't eliminate this

**4. Measurement Timing**
- I used 8-week window for 'post' behavior
- Shorter window: Might overstate novelty effect
- Longer window: Might dilute true impact
- Decision: 8 weeks balances both concerns

**5. Attribution**
- Assumption: Free delivery caused the +13.51% lift
- Alternative: Maybe something else changed (new stores opened, marketing campaign)
- Mitigation: Randomization controls for most confounds, but can't rule out all

**My Confidence:** High for directional finding (free delivery increases night orders), moderate for exact +13.51% (could be ±5% with longer follow-up)."

### Simple Version:
"Three main concerns: (1) Only tested existing customers, not new ones, (2) Ran during fall, might be different in summer, (3) 8-week window might not capture long-term behavior. But randomization and statistical significance give me high confidence the effect is real."

### Follow-up: *"How would you improve the experiment?"*
**Answer:** "Three improvements: (1) Longer duration—run 6 months to capture seasonality, (2) New customer acquisition test—A/B test marketing to non-users, (3) City-level randomization—randomly assign some cities to treatment to measure network effects."

---

## QUESTION 14: AI-GENERATED SQL VALIDATION

### Interviewer Question:
*"You disclosed using AI to generate SQL. How did you validate it was correct?"*

### Strong Answer:
"**Four-layer validation process:**

**1. Syntax Validation (Automated)**
- DuckDB compiler caught errors immediately
- Example: AI generated `contribution_margin` but column was actually `contribution_margin_final`
- Error message: "Referenced column 'contribution_margin' not found"
- Fix: Checked schema, corrected column name

**2. Sample Verification (Manual Spot-Checks)**
```sql
-- Verify contribution margin calculation on 5 orders
SELECT 
    order_id,
    gmv,
    0.22 * (gmv - discount) as calculated_goods_margin,
    goods_margin_revenue,
    -- Should match
    ABS(calculated_goods_margin - goods_margin_revenue) as difference
FROM unit_economics_orders
LIMIT 5;

-- All differences < 0.01 → Formula correct
```

**3. Reconciliation Checks**
```sql
-- Total orders should match across all tables
SELECT 
    (SELECT COUNT(*) FROM orders WHERE status = 'DELIVERED') as raw_delivered,
    (SELECT COUNT(*) FROM cleaned_orders) as cleaned_delivered,
    raw_delivered - cleaned_delivered as difference;

-- Expected: difference = duplicates + test orders
-- Actual: 340,249 - 173,555 = 166,694 (matches cancelled + test + duplicates + refunds)
```

**4. Independent Audit**
- Complete project audit by acting as senior reviewer
- Re-ran all calculations independently
- Result: 100% of checks passed, found only the one column name error (already documented)

**Transparency:** I documented the genuine AI error in the final report as proof that validation process works and I'm not hiding mistakes."

### Simple Version:
"Four steps: (1) Database caught syntax errors automatically, (2) I manually checked 5 sample calculations, (3) I verified total counts matched, (4) I did a complete independent audit. Found one column name error which AI fixed. Everything else correct."

### Follow-up: *"What's your confidence level in AI-generated code?"*
**Answer:** "High confidence AFTER validation. AI is excellent at generating boilerplate SQL but makes mistakes on schema details. The key is: treat AI output as a first draft that MUST be tested. Never deploy AI-generated code without verification—that's how you catch the 'contribution_margin' vs 'contribution_margin_final' issues."

---

## MOCK INTERVIEW QUESTIONS (RAPID FIRE)

### Q: What was your sample size for the experiment?
**A:** 42,000 users total. Treatment (free_delivery): 21,098 users, Control: 20,902 users. Perfect 50/50 split with randomization.

### Q: What was your p-value for the main experiment result?
**A:** p < 0.0001 for night order lift (+13.51%). Highly statistically significant—less than 1 in 10,000 chance of observing this by random chance alone.

### Q: Why did you choose 8 weeks for the experiment window?
**A:** Balance between novelty decay and measurement precision. 8 weeks is 2 purchase cycles for food delivery (weekly habit), enough to see behavior stabilize while not so long that external factors confound results.

### Q: What's the business recommendation?
**A:** DO NOT SCALE. Night service loses Rs.34.11/order. Free delivery increases engagement but worsens profitability by Rs.13.53/user. Exit Hyderabad (-Rs.72.71/order) and Gurugram (-Rs.40.53/order) immediately. Restructure or exit night service entirely within 6 months.

### Q: How confident are you in that recommendation?
**A:** Very confident. Three reasons: (1) Independent audit verified all calculations, (2) Result is statistically significant (p<0.0001), (3) Finding is robust across all cities—even best performer (Bengaluru) barely breaks even at night. The data clearly shows current night model is unsustainable.

### Q: What would you do differently?
**A:** Three things: (1) Longer experiment (6 months) to capture seasonality, (2) Test new customer acquisition separately, (3) Survey users to understand WHY night orders are less profitable (smaller baskets? More refunds? Delivery issues?). Current analysis shows WHAT is happening; qualitative research would explain WHY.

---

## KEY TALKING POINTS

1. **SQL-First Architecture:** "All 2,250+ lines of business logic in SQL, Python only for orchestration. This makes analysis auditable—anyone can verify calculations in SQL, not buried in Python code."

2. **Data Quality Obsession:** "Identified 6 major issues in raw data. Without cleaning, results would be garbage. 3,702 duplicates, 102,224 wrong timezones, 13 city name variants—each would skew analysis differently."

3. **User-Level Analysis:** "Experiment analysis at user level, not order level. Including all 42,000 assigned users (even zero-order users) prevents survivor bias. This is Statistics 101 but easy to get wrong."

4. **Statistical Rigor:** "Bootstrap CIs, t-tests, z-tests all agreed: p < 0.0001. Used multiple methods for robustness. Result isn't just statistically significant, it's practically significant—Rs.13.53/user loss adds up fast."

5. **Business Context:** "Night service has structural problems—higher refunds (2.65% vs 1.84%), lower GMV (Rs.489 vs Rs.570), night store costs. Free delivery can't fix fundamentals. This isn't a marketing problem, it's a unit economics problem."

6. **Transparency:** "Full AI usage disclosure with genuine error documented. I'm showing the validation process works, not hiding mistakes. That builds trust with stakeholders."

7. **Actionable Insights:** "Not just 'night loses money'—I identified which cities (Hyderabad -Rs.72.71), which costs hurt most (night store Rs.2,300/night), and provided specific actions (exit 2 cities, don't scale free delivery)."

---

## FINAL PREP TIPS

**Before Interview:**
1. Review your actual SQL files (sql/02_cleaning.sql, sql/03_unit_economics.sql)
2. Know your numbers cold: 173,555 orders, Rs.-34.11 night, +13.51% lift
3. Practice explaining ROW_NUMBER() deduplication out loud
4. Prepare to draw the contribution margin formula on whiteboard

**During Interview:**
1. Use real examples from your data ("In Hyderabad, night orders lost Rs.72.71...")
2. Acknowledge limitations ("8-week experiment doesn't capture seasonality")
3. Connect technical to business ("ROW_NUMBER() ensured accurate financial reporting")
4. Show thinking process ("I validated with 3 methods: syntax, samples, reconciliation")

**Red Flags to Avoid:**
- ❌ "AI generated it and I trusted it" → ✅ "AI generated it, then I validated with 4-layer process"
- ❌ "I used DISTINCT" → ✅ "SELECT DISTINCT wouldn't work because..."
- ❌ "The lift is 13.51%" → ✅ "The lift is 13.51% with p<0.0001, but novelty decay suggests long-term impact is lower"

---

**You're ready. Your analysis is solid, independently audited, and statistically rigorous. Speak confidently about your choices—you have the data to back them up.**
