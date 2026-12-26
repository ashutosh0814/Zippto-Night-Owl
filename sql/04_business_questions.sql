-- =============================================================================
-- Zippto Night Owl - Official 12 Business Questions
-- =============================================================================
-- Purpose: Answer all official business questions using executable DuckDB SQL
-- Data: Cleaned delivered non-test orders (unless specified otherwise)
-- Night Definition: 00:00 IST inclusive to 04:00 IST exclusive
-- Launch Date: 28 September 2026, 00:00 IST onwards
-- =============================================================================

-- =============================================================================
-- QUESTION 1: Total cleaned delivered orders across all 16 weeks
-- =============================================================================

CREATE OR REPLACE VIEW answer_q1_total_orders AS
SELECT 
    'Q1' as question_number,
    'Total cleaned delivered orders across all 16 weeks' as question,
    COUNT(*) as answer,
    'orders' as unit
FROM cleaned_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00';

-- =============================================================================
-- QUESTION 2: Net GMV by city since launch (Delivered GMV minus linked refunds)
-- =============================================================================
-- Rank cities using DENSE_RANK

CREATE OR REPLACE VIEW answer_q2_net_gmv_by_city AS
WITH delivered_gmv AS (
    -- Total delivered GMV by city
    SELECT 
        city,
        SUM(gmv) as total_delivered_gmv
    FROM cleaned_orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY city
),
refund_gmv AS (
    -- Link refunds to original orders and sum by city
    SELECT 
        o.city,
        SUM(ABS(r.refund_amount)) as total_refund_gmv
    FROM cleaned_refunds r
    INNER JOIN cleaned_orders o ON r.original_order_id = o.order_id
    WHERE o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY o.city
),
net_gmv_calc AS (
    SELECT 
        d.city,
        d.total_delivered_gmv,
        COALESCE(r.total_refund_gmv, 0) as total_refund_gmv,
        d.total_delivered_gmv - COALESCE(r.total_refund_gmv, 0) as net_gmv,
        DENSE_RANK() OVER (ORDER BY d.total_delivered_gmv - COALESCE(r.total_refund_gmv, 0) DESC) as city_rank
    FROM delivered_gmv d
    LEFT JOIN refund_gmv r ON d.city = r.city
)
SELECT 
    'Q2' as question_number,
    'Net GMV by city since launch (Delivered - Refunds, DENSE_RANK)' as question,
    city,
    ROUND(net_gmv, 2) as net_gmv,
    'INR' as unit,
    city_rank
FROM net_gmv_calc
ORDER BY city_rank;

-- =============================================================================
-- QUESTION 3: Percentage of delivered orders since launch that are night orders
-- =============================================================================
-- Night: 00:00 IST inclusive to 04:00 IST exclusive

CREATE OR REPLACE VIEW answer_q3_night_order_percentage AS
WITH order_counts AS (
    SELECT 
        COUNT(*) as total_orders,
        SUM(CASE WHEN is_night_order = TRUE THEN 1 ELSE 0 END) as night_orders
    FROM cleaned_orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
)
SELECT 
    'Q3' as question_number,
    'Percentage of delivered orders since launch that are night orders' as question,
    ROUND((night_orders * 100.0 / NULLIF(total_orders, 0)), 2) as answer,
    'percent' as unit,
    total_orders,
    night_orders
FROM order_counts;

-- =============================================================================
-- QUESTION 4: Average GMV order value for night and day orders
-- =============================================================================

CREATE OR REPLACE VIEW answer_q4_avg_gmv_night_day AS
SELECT 
    'Q4' as question_number,
    'Average GMV order value for night and day orders' as question,
    CASE WHEN is_night_order THEN 'night' ELSE 'day' END as period,
    ROUND(AVG(gmv), 2) as avg_gmv,
    'INR' as unit,
    COUNT(*) as order_count
FROM cleaned_orders
WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
GROUP BY is_night_order
ORDER BY is_night_order DESC;

-- =============================================================================
-- QUESTION 5: On-time delivery percentage for night and day
-- =============================================================================
-- On-time: delivered_minutes <= promised_minutes

CREATE OR REPLACE VIEW answer_q5_ontime_percentage AS
WITH delivery_performance AS (
    SELECT 
        is_night_order,
        COUNT(*) as total_orders,
        SUM(CASE 
            WHEN delivered_minutes IS NOT NULL 
                AND delivered_minutes <= promised_minutes 
            THEN 1 ELSE 0 
        END) as ontime_orders
    FROM cleaned_orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
        AND delivered_minutes IS NOT NULL
        AND promised_minutes IS NOT NULL
    GROUP BY is_night_order
)
SELECT 
    'Q5' as question_number,
    'On-time delivery percentage for night and day' as question,
    CASE WHEN is_night_order THEN 'night' ELSE 'day' END as period,
    ROUND((ontime_orders * 100.0 / NULLIF(total_orders, 0)), 2) as ontime_percentage,
    'percent' as unit,
    total_orders,
    ontime_orders
FROM delivery_performance
ORDER BY is_night_order DESC;

-- =============================================================================
-- QUESTION 6: Contribution margin per order for night and day
-- =============================================================================
-- Use complete financial model including ALL night store costs
-- Include zero-order store-nights in total fixed cost calculation

CREATE OR REPLACE VIEW answer_q6_contribution_margin AS
WITH night_period_metrics AS (
    -- Night orders with allocated costs
    SELECT 
        COUNT(*) as night_order_count,
        SUM(contribution_margin_final) as night_total_contribution
    FROM unit_economics_orders
    WHERE is_night_order = TRUE
        AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
day_period_metrics AS (
    -- Day orders (no night store costs)
    SELECT 
        COUNT(*) as day_order_count,
        SUM(contribution_margin_final) as day_total_contribution
    FROM unit_economics_orders
    WHERE is_night_order = FALSE
        AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
),
total_night_fixed_cost AS (
    -- ALL night store fixed costs including zero-order nights
    SELECT SUM(fixed_night_store_cost) as total_fixed_cost
    FROM vw_store_night_cost_allocation
)
SELECT 
    'Q6' as question_number,
    'Contribution margin per order for night and day (complete financial model)' as question,
    period,
    ROUND(contribution_per_order, 2) as contribution_per_order,
    'INR' as unit,
    order_count,
    ROUND(total_contribution, 2) as total_contribution
FROM (
    SELECT 
        'night' as period,
        n.night_order_count as order_count,
        n.night_total_contribution as total_contribution,
        n.night_total_contribution / NULLIF(n.night_order_count, 0) as contribution_per_order
    FROM night_period_metrics n
    
    UNION ALL
    
    SELECT 
        'day' as period,
        d.day_order_count as order_count,
        d.day_total_contribution as total_contribution,
        d.day_total_contribution / NULLIF(d.day_order_count, 0) as contribution_per_order
    FROM day_period_metrics d
) results
ORDER BY period DESC;

-- =============================================================================
-- QUESTION 7: City with the most negative contribution margin per night order
-- =============================================================================

CREATE OR REPLACE VIEW answer_q7_worst_night_city AS
WITH city_night_margins AS (
    SELECT 
        city,
        COUNT(*) as night_order_count,
        SUM(contribution_margin_final) as total_contribution,
        AVG(contribution_margin_final) as avg_contribution_per_order
    FROM unit_economics_orders
    WHERE is_night_order = TRUE
        AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY city
)
SELECT 
    'Q7' as question_number,
    'City with the most negative contribution margin per night order' as question,
    city as answer,
    ROUND(avg_contribution_per_order, 2) as avg_contribution_per_order,
    'INR' as unit,
    night_order_count
FROM city_night_margins
ORDER BY avg_contribution_per_order ASC
LIMIT 1;

-- =============================================================================
-- QUESTION 8: Night repeat rate
-- =============================================================================
-- Customers with ≥1 night order who placed ≥2 distinct night orders
-- Divided by all customers with ≥1 night order

CREATE OR REPLACE VIEW answer_q8_night_repeat_rate AS
WITH customer_night_orders AS (
    SELECT 
        customer_id,
        COUNT(DISTINCT order_id) as night_order_count
    FROM cleaned_orders
    WHERE is_night_order = TRUE
        AND created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY customer_id
),
repeat_metrics AS (
    SELECT 
        COUNT(*) as customers_with_night_orders,
        SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) as repeat_night_customers
    FROM customer_night_orders
)
SELECT 
    'Q8' as question_number,
    'Night repeat rate (customers with ≥2 night orders / customers with ≥1 night order)' as question,
    ROUND((repeat_night_customers * 100.0 / NULLIF(customers_with_night_orders, 0)), 2) as answer,
    'percent' as unit,
    customers_with_night_orders,
    repeat_night_customers
FROM repeat_metrics;

-- =============================================================================
-- QUESTION 9: Refund rate for night and day
-- =============================================================================
-- Refunded GMV / Delivered GMV
-- Link refund records to original order timestamps to classify as night/day

CREATE OR REPLACE VIEW answer_q9_refund_rate AS
WITH delivered_gmv_by_period AS (
    SELECT 
        CASE WHEN is_night_order THEN 'night' ELSE 'day' END as period,
        SUM(gmv) as total_delivered_gmv
    FROM cleaned_orders
    WHERE created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY is_night_order
),
refunded_gmv_by_period AS (
    SELECT 
        CASE WHEN o.is_night_order THEN 'night' ELSE 'day' END as period,
        SUM(ABS(r.refund_amount)) as total_refunded_gmv
    FROM cleaned_refunds r
    INNER JOIN cleaned_orders o ON r.original_order_id = o.order_id
    WHERE o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    GROUP BY o.is_night_order
)
SELECT 
    'Q9' as question_number,
    'Refund rate for night and day (Refunded GMV / Delivered GMV)' as question,
    d.period,
    ROUND((COALESCE(r.total_refunded_gmv, 0) * 100.0 / NULLIF(d.total_delivered_gmv, 0)), 2) as refund_rate,
    'percent' as unit,
    ROUND(d.total_delivered_gmv, 2) as delivered_gmv,
    ROUND(COALESCE(r.total_refunded_gmv, 0), 2) as refunded_gmv
FROM delivered_gmv_by_period d
LEFT JOIN refunded_gmv_by_period r ON d.period = r.period
ORDER BY d.period DESC;

-- =============================================================================
-- QUESTION 10: Number of duplicate order rows removed
-- =============================================================================
-- From raw orders table to cleaned_orders

CREATE OR REPLACE VIEW answer_q10_duplicates_removed AS
WITH raw_counts AS (
    SELECT COUNT(*) as raw_count FROM orders
),
cleaned_counts AS (
    SELECT COUNT(*) as cleaned_count FROM cleaned_orders
),
removed_duplicates_count AS (
    SELECT COUNT(*) as removed_count FROM removed_duplicates
)
SELECT 
    'Q10' as question_number,
    'Number of duplicate order rows removed during cleaning' as question,
    r.removed_count as answer,
    'rows' as unit,
    raw.raw_count as raw_order_count,
    c.cleaned_count as cleaned_order_count,
    r.removed_count as duplicates_removed
FROM raw_counts raw, cleaned_counts c, removed_duplicates_count r;

-- =============================================================================
-- QUESTION 11: Number of raw rows with UTC timestamps
-- =============================================================================
-- Timestamps ending in 'Z' from legacy_pos system

CREATE OR REPLACE VIEW answer_q11_utc_timestamps AS
SELECT 
    'Q11' as question_number,
    'Number of raw rows with UTC timestamps (ending in Z)' as question,
    COUNT(*) as answer,
    'rows' as unit,
    source_system
FROM orders
WHERE created_at::VARCHAR LIKE '%Z'
GROUP BY source_system;

-- =============================================================================
-- QUESTION 12: Experiment - Night orders per assigned user
-- =============================================================================
-- Preserve ALL 42,000 assigned users (including zero-order users)
-- Calculate night orders per user for free_delivery vs control
-- Calculate percentage lift

CREATE OR REPLACE VIEW answer_q12_experiment_lift AS
WITH user_night_orders AS (
    -- LEFT JOIN to preserve all assigned users
    SELECT 
        ea.customer_id,
        ea.experiment_group,
        COUNT(CASE 
            WHEN o.is_night_order = TRUE 
                AND o.created_at_ist >= ea.assigned_at 
            THEN o.order_id 
            ELSE NULL 
        END) as night_order_count
    FROM cleaned_assignments ea
    LEFT JOIN cleaned_orders o 
        ON ea.customer_id = o.customer_id
        AND o.created_at_ist >= ea.assigned_at
        AND o.is_night_order = TRUE
    GROUP BY ea.customer_id, ea.experiment_group
),
group_metrics AS (
    SELECT 
        experiment_group,
        COUNT(*) as total_users,
        SUM(night_order_count) as total_night_orders,
        AVG(night_order_count) as avg_night_orders_per_user
    FROM user_night_orders
    GROUP BY experiment_group
),
lift_calculation AS (
    SELECT 
        c.experiment_group as control_group,
        c.avg_night_orders_per_user as control_avg,
        t.experiment_group as treatment_group,
        t.avg_night_orders_per_user as treatment_avg,
        ((t.avg_night_orders_per_user - c.avg_night_orders_per_user) / 
            NULLIF(c.avg_night_orders_per_user, 0) * 100) as percentage_lift
    FROM group_metrics c
    CROSS JOIN group_metrics t
    WHERE c.experiment_group = 'control'
        AND t.experiment_group = 'free_delivery'
)
SELECT 
    'Q12' as question_number,
    'Experiment: Night orders per assigned user (free_delivery vs control) with % lift' as question,
    experiment_group,
    ROUND(avg_night_orders_per_user, 4) as avg_night_orders_per_user,
    'orders per user' as unit,
    total_users,
    total_night_orders
FROM group_metrics

UNION ALL

SELECT 
    'Q12' as question_number,
    'Percentage lift (treatment vs control)' as question,
    'free_delivery vs control' as experiment_group,
    ROUND(percentage_lift, 2) as avg_night_orders_per_user,
    'percent' as unit,
    NULL as total_users,
    NULL as total_night_orders
FROM lift_calculation;

-- =============================================================================
-- CONSOLIDATED ANSWERS TABLE
-- =============================================================================

CREATE OR REPLACE VIEW official_12_answers AS
SELECT 'Q1' as q, question_number, question, answer::VARCHAR as value, unit, NULL as details
FROM answer_q1_total_orders

UNION ALL

SELECT 'Q2' as q, question_number, question || ' - ' || city, net_gmv::VARCHAR, unit, 
    'Rank: ' || city_rank::VARCHAR as details
FROM answer_q2_net_gmv_by_city

UNION ALL

SELECT 'Q3' as q, question_number, question, answer::VARCHAR, unit, 
    'Night: ' || night_orders::VARCHAR || ' of ' || total_orders::VARCHAR as details
FROM answer_q3_night_order_percentage

UNION ALL

SELECT 'Q4' as q, question_number, question || ' - ' || period, avg_gmv::VARCHAR, unit,
    'Orders: ' || order_count::VARCHAR as details
FROM answer_q4_avg_gmv_night_day

UNION ALL

SELECT 'Q5' as q, question_number, question || ' - ' || period, ontime_percentage::VARCHAR, unit,
    ontime_orders::VARCHAR || ' of ' || total_orders::VARCHAR as details
FROM answer_q5_ontime_percentage

UNION ALL

SELECT 'Q6' as q, question_number, question || ' - ' || period, contribution_per_order::VARCHAR, unit,
    'Total: ' || total_contribution::VARCHAR as details
FROM answer_q6_contribution_margin

UNION ALL

SELECT 'Q7' as q, question_number, question, answer::VARCHAR, 'city' as unit,
    'Avg margin: ' || avg_contribution_per_order::VARCHAR || ' INR' as details
FROM answer_q7_worst_night_city

UNION ALL

SELECT 'Q8' as q, question_number, question, answer::VARCHAR, unit,
    repeat_night_customers::VARCHAR || ' of ' || customers_with_night_orders::VARCHAR as details
FROM answer_q8_night_repeat_rate

UNION ALL

SELECT 'Q9' as q, question_number, question || ' - ' || period, refund_rate::VARCHAR, unit,
    'Refunded: ' || refunded_gmv::VARCHAR || ' of ' || delivered_gmv::VARCHAR as details
FROM answer_q9_refund_rate

UNION ALL

SELECT 'Q10' as q, question_number, question, answer::VARCHAR, unit,
    'Raw: ' || raw_order_count::VARCHAR || ' → Cleaned: ' || cleaned_order_count::VARCHAR as details
FROM answer_q10_duplicates_removed

UNION ALL

SELECT 'Q11' as q, question_number, question || ' - ' || source_system, answer::VARCHAR, unit,
    'Source: ' || source_system as details
FROM answer_q11_utc_timestamps

UNION ALL

SELECT 'Q12' as q, question_number, question || ' - ' || experiment_group, 
    avg_night_orders_per_user::VARCHAR, unit,
    COALESCE('Users: ' || total_users::VARCHAR || ', Orders: ' || total_night_orders::VARCHAR, 'Lift calculation') as details
FROM answer_q12_experiment_lift;

-- =============================================================================
-- EXECUTE ALL QUESTIONS
-- =============================================================================

SELECT '=== OFFICIAL 12 ANSWERS ===' as section;
SELECT * FROM official_12_answers ORDER BY q, question;

-- Individual question results for verification
SELECT '=== Q1: TOTAL ORDERS ===' as section;
SELECT * FROM answer_q1_total_orders;

SELECT '=== Q2: NET GMV BY CITY ===' as section;
SELECT * FROM answer_q2_net_gmv_by_city;

SELECT '=== Q3: NIGHT ORDER PERCENTAGE ===' as section;
SELECT * FROM answer_q3_night_order_percentage;

SELECT '=== Q4: AVG GMV NIGHT/DAY ===' as section;
SELECT * FROM answer_q4_avg_gmv_night_day;

SELECT '=== Q5: ON-TIME PERCENTAGE ===' as section;
SELECT * FROM answer_q5_ontime_percentage;

SELECT '=== Q6: CONTRIBUTION MARGIN ===' as section;
SELECT * FROM answer_q6_contribution_margin;

SELECT '=== Q7: WORST NIGHT CITY ===' as section;
SELECT * FROM answer_q7_worst_night_city;

SELECT '=== Q8: NIGHT REPEAT RATE ===' as section;
SELECT * FROM answer_q8_night_repeat_rate;

SELECT '=== Q9: REFUND RATE ===' as section;
SELECT * FROM answer_q9_refund_rate;

SELECT '=== Q10: DUPLICATES REMOVED ===' as section;
SELECT * FROM answer_q10_duplicates_removed;

SELECT '=== Q11: UTC TIMESTAMPS ===' as section;
SELECT * FROM answer_q11_utc_timestamps;

SELECT '=== Q12: EXPERIMENT LIFT ===' as section;
SELECT * FROM answer_q12_experiment_lift;
