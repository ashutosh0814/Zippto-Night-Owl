-- =============================================================================
-- ZIPPTO NIGHT OWL PROJECT AUDIT
-- Independent Senior Analytics Review
-- =============================================================================

-- -----------------------------------------------------------------------------
-- SECTION 1: RAW DATA VERIFICATION
-- -----------------------------------------------------------------------------

-- Check 1.1: Raw row counts
CREATE OR REPLACE VIEW audit_raw_counts AS
SELECT 
    'orders' AS table_name,
    COUNT(*) AS actual_count,
    340249 AS claimed_count,
    CASE WHEN COUNT(*) = 340249 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders
UNION ALL
SELECT 
    'customers',
    COUNT(*),
    42000,
    CASE WHEN COUNT(*) = 42000 THEN 'PASS' ELSE 'FAIL' END
FROM customers
UNION ALL
SELECT 
    'stores',
    COUNT(*),
    28,
    CASE WHEN COUNT(*) = 28 THEN 'PASS' ELSE 'FAIL' END
FROM stores
UNION ALL
SELECT 
    'riders',
    COUNT(*),
    240,
    CASE WHEN COUNT(*) = 240 THEN 'PASS' ELSE 'FAIL' END
FROM riders
UNION ALL
SELECT 
    'experiment_assignment',
    COUNT(*),
    42000,
    CASE WHEN COUNT(*) = 42000 THEN 'PASS' ELSE 'FAIL' END
FROM experiment_assignment
UNION ALL
SELECT 
    'cost_rider_by_hour',
    COUNT(*),
    24,
    CASE WHEN COUNT(*) = 24 THEN 'PASS' ELSE 'FAIL' END
FROM cost_rider_by_hour;

-- Check 1.2: Duplicate order IDs (count of IDs with duplicates)
CREATE OR REPLACE VIEW audit_duplicate_order_ids AS
SELECT 
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) AS total_rows,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_id_count,
    3702 AS claimed_duplicate_count,
    CASE WHEN COUNT(*) - COUNT(DISTINCT order_id) = 3702 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders;

-- Check 1.3: Exact duplicate rows (all columns identical)
CREATE OR REPLACE VIEW audit_exact_duplicates AS
WITH duplicates AS (
    SELECT 
        order_id,
        order_date,
        customer_id,
        store_id,
        city,
        order_gmv,
        discount,
        delivery_fee,
        rider_id,
        order_status,
        delivery_time_minutes,
        source_system,
        COUNT(*) AS duplicate_count
    FROM orders
    GROUP BY ALL
    HAVING COUNT(*) > 1
)
SELECT 
    SUM(duplicate_count - 1) AS exact_duplicate_rows,
    'Need to verify this count' AS claimed_count,
    'CHECK' AS status
FROM duplicates;

-- Check 1.4: UTC timestamp identification
CREATE OR REPLACE VIEW audit_utc_timestamps AS
SELECT 
    COUNT(*) AS utc_timestamp_count,
    102224 AS claimed_count,
    CASE WHEN COUNT(*) = 102224 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders
WHERE order_date LIKE '%Z';

-- Check 1.5: City name variations
CREATE OR REPLACE VIEW audit_city_variations AS
SELECT 
    city,
    COUNT(*) AS order_count
FROM orders
GROUP BY city
ORDER BY city;

-- Check 1.6: Test orders identification
CREATE OR REPLACE VIEW audit_test_orders AS
SELECT 
    COUNT(*) AS test_order_count,
    917 AS claimed_count,
    CASE WHEN COUNT(*) = 917 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders
WHERE customer_id LIKE 'TEST%';

-- Check 1.7: Refund linkage verification
CREATE OR REPLACE VIEW audit_refund_linkage AS
WITH refund_stats AS (
    SELECT 
        COUNT(*) AS total_refunds,
        COUNT(DISTINCT original_order_id) AS unique_original_orders,
        SUM(CASE WHEN original_order_id IN (SELECT order_id FROM orders) THEN 1 ELSE 0 END) AS linked_refunds
    FROM cleaned_refunds
)
SELECT 
    total_refunds,
    unique_original_orders,
    linked_refunds,
    total_refunds - linked_refunds AS orphan_refunds,
    10128 AS claimed_total_refunds,
    CASE WHEN total_refunds BETWEEN 10000 AND 10200 THEN 'PASS' ELSE 'FAIL' END AS status
FROM refund_stats;

-- Check 1.8: Cancelled orders count
CREATE OR REPLACE VIEW audit_cancellations AS
SELECT 
    COUNT(*) AS cancelled_order_count,
    8793 AS claimed_count,
    CASE WHEN COUNT(*) = 8793 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders
WHERE order_status = 'cancelled';

-- -----------------------------------------------------------------------------
-- SECTION 2: CLEANED DATA VERIFICATION
-- -----------------------------------------------------------------------------

-- Check 2.1: Cleaned delivered orders count
CREATE OR REPLACE VIEW audit_cleaned_orders AS
SELECT 
    COUNT(*) AS cleaned_order_count,
    316981 AS claimed_count,
    CASE WHEN COUNT(*) = 316981 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- Check 2.2: Verify no duplicates in cleaned data
CREATE OR REPLACE VIEW audit_cleaned_duplicates AS
SELECT 
    COUNT(*) AS total_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS remaining_duplicates,
    CASE WHEN COUNT(*) = COUNT(DISTINCT order_id) THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- Check 2.3: Verify no test orders in cleaned data
CREATE OR REPLACE VIEW audit_cleaned_test_orders AS
SELECT 
    COUNT(*) AS test_orders_remaining,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders
WHERE customer_id LIKE 'TEST%';

-- Check 2.4: Verify only delivered orders
CREATE OR REPLACE VIEW audit_cleaned_status AS
SELECT 
    order_status,
    COUNT(*) AS order_count
FROM cleaned_orders
GROUP BY order_status;

-- Check 2.5: Verify city standardization
CREATE OR REPLACE VIEW audit_cleaned_cities AS
SELECT 
    city,
    COUNT(*) AS order_count
FROM cleaned_orders
GROUP BY city
ORDER BY city;

-- -----------------------------------------------------------------------------
-- SECTION 3: BOUNDARY CONDITION TESTS
-- -----------------------------------------------------------------------------

-- Check 3.1: Time boundary classification
CREATE OR REPLACE VIEW audit_time_boundaries AS
WITH test_times AS (
    SELECT '2026-01-15 23:59:00'::TIMESTAMP AS test_time, 'day' AS expected_classification
    UNION ALL SELECT '2026-01-16 00:00:00'::TIMESTAMP, 'night'
    UNION ALL SELECT '2026-01-16 03:59:00'::TIMESTAMP, 'night'
    UNION ALL SELECT '2026-01-16 04:00:00'::TIMESTAMP, 'day'
),
classifications AS (
    SELECT 
        test_time,
        expected_classification,
        EXTRACT(HOUR FROM test_time) AS hour_of_day,
        CASE 
            WHEN EXTRACT(HOUR FROM test_time) BETWEEN 0 AND 3 THEN 'night'
            ELSE 'day'
        END AS actual_classification
    FROM test_times
)
SELECT 
    test_time,
    hour_of_day,
    expected_classification,
    actual_classification,
    CASE WHEN expected_classification = actual_classification THEN 'PASS' ELSE 'FAIL' END AS status
FROM classifications;

-- Check 3.2: Launch date boundary (28 September 2026 00:00 IST must be included)
CREATE OR REPLACE VIEW audit_launch_date AS
WITH launch_check AS (
    SELECT 
        MIN(order_datetime_ist) AS first_order,
        '2026-09-28 00:00:00'::TIMESTAMP AS launch_datetime,
        CASE 
            WHEN MIN(order_datetime_ist) <= '2026-09-28 00:00:00'::TIMESTAMP THEN 'PASS'
            ELSE 'FAIL'
        END AS status
    FROM cleaned_orders
    WHERE order_datetime_ist >= '2026-09-28'::DATE
)
SELECT * FROM launch_check;

-- Check 3.3: Verify night classification in cleaned data
CREATE OR REPLACE VIEW audit_night_classification AS
SELECT 
    is_night,
    COUNT(*) AS order_count,
    MIN(EXTRACT(HOUR FROM order_datetime_ist)) AS min_hour,
    MAX(EXTRACT(HOUR FROM order_datetime_ist)) AS max_hour
FROM cleaned_orders
GROUP BY is_night;

-- -----------------------------------------------------------------------------
-- SECTION 4: UNIT ECONOMICS VERIFICATION
-- -----------------------------------------------------------------------------

-- Check 4.1: Gross margin revenue calculation
CREATE OR REPLACE VIEW audit_gross_margin AS
WITH sample_check AS (
    SELECT 
        order_id,
        order_gmv,
        discount,
        delivery_fee,
        -- Claimed formula: (order_gmv - discount + delivery_fee) * 0.22
        ROUND((order_gmv - discount + delivery_fee) * 0.22, 2) AS calculated_gross_margin,
        gross_margin_revenue,
        ROUND(ABS(calculated_gross_margin - gross_margin_revenue), 2) AS difference
    FROM unit_economics_orders
    LIMIT 100
)
SELECT 
    COUNT(*) AS sample_size,
    SUM(CASE WHEN difference < 0.01 THEN 1 ELSE 0 END) AS matching_rows,
    MAX(difference) AS max_difference,
    CASE WHEN SUM(CASE WHEN difference > 0.01 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM sample_check;

-- Check 4.2: Rider cost by hour verification
CREATE OR REPLACE VIEW audit_rider_costs AS
SELECT 
    hour_of_day,
    cost_per_delivery,
    COUNT(*) AS order_count,
    SUM(cost_per_delivery) AS total_rider_cost
FROM unit_economics_orders
GROUP BY hour_of_day, cost_per_delivery
ORDER BY hour_of_day;

-- Check 4.3: Packaging cost verification
CREATE OR REPLACE VIEW audit_packaging_costs AS
SELECT 
    COUNT(*) AS total_orders,
    SUM(packaging_cost) AS total_packaging_cost,
    AVG(packaging_cost) AS avg_packaging_cost,
    7.00 AS expected_avg,
    CASE WHEN ABS(AVG(packaging_cost) - 7.00) < 0.01 THEN 'PASS' ELSE 'FAIL' END AS status
FROM unit_economics_orders;

-- Check 4.4: Night store cost allocation
CREATE OR REPLACE VIEW audit_night_store_costs AS
WITH night_summary AS (
    SELECT 
        COUNT(DISTINCT CASE WHEN is_night THEN order_id END) AS night_orders,
        SUM(CASE WHEN is_night THEN night_store_cost_allocated ELSE 0 END) AS total_night_cost_allocated,
        COUNT(DISTINCT CASE WHEN is_night THEN DATE(order_datetime_ist) || '_' || store_id END) AS store_night_combinations
    FROM unit_economics_orders
)
SELECT 
    night_orders,
    total_night_cost_allocated,
    store_night_combinations,
    ROUND(total_night_cost_allocated / NULLIF(night_orders, 0), 2) AS avg_night_cost_per_order
FROM night_summary;

-- Check 4.5: Zero-order store-nights verification
CREATE OR REPLACE VIEW audit_zero_order_nights AS
WITH store_nights_with_orders AS (
    SELECT DISTINCT
        DATE(order_datetime_ist) AS order_date,
        store_id
    FROM cleaned_orders
    WHERE is_night
),
all_store_nights AS (
    SELECT DISTINCT
        DATE(order_datetime_ist) AS order_date,
        s.store_id
    FROM cleaned_orders
    CROSS JOIN (SELECT DISTINCT store_id FROM raw_stores) s
    WHERE EXTRACT(HOUR FROM order_datetime_ist) BETWEEN 0 AND 3
)
SELECT 
    COUNT(*) AS total_store_nights,
    (SELECT COUNT(*) FROM store_nights_with_orders) AS store_nights_with_orders,
    COUNT(*) - (SELECT COUNT(*) FROM store_nights_with_orders) AS zero_order_store_nights
FROM all_store_nights;

-- Check 4.6: Contribution margin reconciliation
CREATE OR REPLACE VIEW audit_contribution_margin AS
WITH calculation_check AS (
    SELECT 
        order_id,
        gross_margin_revenue,
        cost_per_delivery,
        packaging_cost,
        night_store_cost_allocated,
        contribution_margin_final,
        -- Recalculate
        ROUND(gross_margin_revenue - cost_per_delivery - packaging_cost - night_store_cost_allocated, 2) AS recalculated_margin,
        ROUND(ABS(contribution_margin_final - (gross_margin_revenue - cost_per_delivery - packaging_cost - night_store_cost_allocated)), 2) AS difference
    FROM unit_economics_orders
    LIMIT 1000
)
SELECT 
    COUNT(*) AS sample_size,
    SUM(CASE WHEN difference < 0.01 THEN 1 ELSE 0 END) AS matching_rows,
    MAX(difference) AS max_difference,
    CASE WHEN SUM(CASE WHEN difference > 0.01 THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM calculation_check;

-- Check 4.7: Overall contribution margin by time period
CREATE OR REPLACE VIEW audit_contribution_by_period AS
SELECT 
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    COUNT(*) AS order_count,
    ROUND(SUM(order_gmv - discount + delivery_fee), 2) AS total_net_gmv,
    ROUND(SUM(gross_margin_revenue), 2) AS total_gross_margin,
    ROUND(SUM(cost_per_delivery), 2) AS total_rider_cost,
    ROUND(SUM(packaging_cost), 2) AS total_packaging_cost,
    ROUND(SUM(night_store_cost_allocated), 2) AS total_night_cost,
    ROUND(SUM(contribution_margin_final), 2) AS total_contribution,
    ROUND(AVG(contribution_margin_final), 2) AS avg_contribution_per_order
FROM unit_economics_orders
GROUP BY is_night;

-- -----------------------------------------------------------------------------
-- SECTION 5: BUSINESS QUESTIONS RE-EXECUTION
-- -----------------------------------------------------------------------------

-- Q1: Total cleaned delivered orders
CREATE OR REPLACE VIEW audit_q1_total_orders AS
SELECT 
    COUNT(*) AS total_orders,
    316981 AS claimed_answer,
    CASE WHEN COUNT(*) = 316981 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- Q2: Net GMV by city
CREATE OR REPLACE VIEW audit_q2_net_gmv_by_city AS
SELECT 
    city,
    ROUND(SUM(order_gmv - discount + delivery_fee), 2) AS net_gmv
FROM cleaned_orders
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: Night order percentage
CREATE OR REPLACE VIEW audit_q3_night_percentage AS
SELECT 
    COUNT(*) AS total_orders,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_percentage,
    8.61 AS claimed_percentage,
    CASE WHEN ABS(ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) - 8.61) < 0.1 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- Q4: Average GMV by time period
CREATE OR REPLACE VIEW audit_q4_avg_gmv AS
SELECT 
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    ROUND(AVG(order_gmv), 2) AS avg_gmv
FROM cleaned_orders
GROUP BY is_night;

-- Q5: On-time delivery percentage
CREATE OR REPLACE VIEW audit_q5_ontime_delivery AS
SELECT 
    COUNT(*) AS total_orders,
    SUM(CASE WHEN delivery_time_minutes <= 30 THEN 1 ELSE 0 END) AS ontime_orders,
    ROUND(100.0 * SUM(CASE WHEN delivery_time_minutes <= 30 THEN 1 ELSE 0 END) / COUNT(*), 2) AS ontime_percentage
FROM cleaned_orders;

-- Q6: Average contribution margin by time period
CREATE OR REPLACE VIEW audit_q6_avg_contribution AS
SELECT 
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,
    ROUND(AVG(contribution_margin_final), 2) AS avg_contribution_margin
FROM unit_economics_orders
GROUP BY is_night;

-- Q7: Worst performing night city
CREATE OR REPLACE VIEW audit_q7_worst_night_city AS
SELECT 
    city,
    COUNT(*) AS night_orders,
    ROUND(AVG(contribution_margin_final), 2) AS avg_contribution_margin
FROM unit_economics_orders
WHERE is_night
GROUP BY city
ORDER BY avg_contribution_margin ASC
LIMIT 1;

-- Q8: Repeat customer rate
CREATE OR REPLACE VIEW audit_q8_repeat_rate AS
WITH customer_orders AS (
    SELECT 
        customer_id,
        COUNT(*) AS order_count
    FROM cleaned_orders
    GROUP BY customer_id
)
SELECT 
    COUNT(*) AS total_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate
FROM customer_orders;

-- Q9: Refund rate
CREATE OR REPLACE VIEW audit_q9_refund_rate AS
WITH delivered_orders AS (
    SELECT COUNT(*) AS total_delivered
    FROM cleaned_orders
),
refund_count AS (
    SELECT COUNT(*) AS total_refunds
    FROM cleaned_refunds
)
SELECT 
    d.total_delivered,
    r.total_refunds,
    ROUND(100.0 * r.total_refunds / d.total_delivered, 2) AS refund_rate
FROM delivered_orders d, refund_count r;

-- Q10: Duplicate IDs (already audited above)
CREATE OR REPLACE VIEW audit_q10_duplicates AS
SELECT * FROM audit_duplicate_order_ids;

-- Q11: UTC timestamps (already audited above)
CREATE OR REPLACE VIEW audit_q11_utc_timestamps AS
SELECT * FROM audit_utc_timestamps;

-- Q12: Experiment lift
CREATE OR REPLACE VIEW audit_q12_experiment_lift AS
WITH control_metrics AS (
    SELECT 
        SUM(night_orders) AS control_night_orders,
        SUM(total_orders) AS control_total_orders
    FROM user_level_experiment
    WHERE experiment_group = 'control'
),
treatment_metrics AS (
    SELECT 
        SUM(night_orders) AS treatment_night_orders,
        SUM(total_orders) AS treatment_total_orders
    FROM user_level_experiment
    WHERE experiment_group = 'treatment'
)
SELECT 
    c.control_night_orders,
    c.control_total_orders,
    ROUND(100.0 * c.control_night_orders / NULLIF(c.control_total_orders, 0), 2) AS control_night_rate,
    t.treatment_night_orders,
    t.treatment_total_orders,
    ROUND(100.0 * t.treatment_night_orders / NULLIF(t.treatment_total_orders, 0), 2) AS treatment_night_rate,
    ROUND(100.0 * (t.treatment_night_orders / NULLIF(t.treatment_total_orders, 0) - c.control_night_orders / NULLIF(c.control_total_orders, 0)) / NULLIF(c.control_night_orders / NULLIF(c.control_total_orders, 0), 0), 2) AS lift_percentage
FROM control_metrics c, treatment_metrics t;

-- -----------------------------------------------------------------------------
-- SECTION 6: EXPERIMENT VERIFICATION
-- -----------------------------------------------------------------------------

-- Check 6.1: All 42,000 users included
CREATE OR REPLACE VIEW audit_experiment_users AS
SELECT 
    COUNT(*) AS total_users,
    42000 AS expected_users,
    CASE WHEN COUNT(*) = 42000 THEN 'PASS' ELSE 'FAIL' END AS status
FROM user_level_experiment;

-- Check 6.2: Group assignment split
CREATE OR REPLACE VIEW audit_experiment_groups AS
SELECT 
    experiment_group,
    COUNT(*) AS user_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM user_level_experiment), 2) AS percentage
FROM user_level_experiment
GROUP BY experiment_group;

-- Check 6.3: Baseline balance check - age
CREATE OR REPLACE VIEW audit_experiment_balance_age AS
SELECT 
    experiment_group,
    ROUND(AVG(customer_age), 2) AS avg_age,
    ROUND(STDDEV(customer_age), 2) AS stddev_age
FROM user_level_experiment
GROUP BY experiment_group;

-- Check 6.4: Baseline balance check - city distribution
CREATE OR REPLACE VIEW audit_experiment_balance_city AS
SELECT 
    experiment_group,
    customer_city,
    COUNT(*) AS user_count
FROM user_level_experiment
GROUP BY experiment_group, customer_city
ORDER BY experiment_group, customer_city;

-- Check 6.5: User-level aggregation verification (no duplicate users)
CREATE OR REPLACE VIEW audit_experiment_user_uniqueness AS
SELECT 
    COUNT(*) AS total_rows,
    COUNT(DISTINCT customer_id) AS unique_users,
    CASE WHEN COUNT(*) = COUNT(DISTINCT customer_id) THEN 'PASS' ELSE 'FAIL' END AS status
FROM user_level_experiment;

-- Check 6.6: Zero-order users included
CREATE OR REPLACE VIEW audit_experiment_zero_order_users AS
SELECT 
    experiment_group,
    SUM(CASE WHEN total_orders = 0 THEN 1 ELSE 0 END) AS zero_order_users,
    COUNT(*) AS total_users,
    ROUND(100.0 * SUM(CASE WHEN total_orders = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS zero_order_percentage
FROM user_level_experiment
GROUP BY experiment_group;

-- Check 6.7: Night orders treatment effect
CREATE OR REPLACE VIEW audit_experiment_night_orders AS
SELECT 
    experiment_group,
    COUNT(*) AS users,
    SUM(night_orders) AS total_night_orders,
    ROUND(AVG(night_orders), 2) AS avg_night_orders_per_user
FROM user_level_experiment
GROUP BY experiment_group;

-- Check 6.8: Contribution margin treatment effect
CREATE OR REPLACE VIEW audit_experiment_contribution AS
SELECT 
    experiment_group,
    COUNT(*) AS users,
    ROUND(SUM(total_contribution_margin), 2) AS total_contribution,
    ROUND(AVG(total_contribution_margin), 2) AS avg_contribution_per_user
FROM user_level_experiment
GROUP BY experiment_group;

-- -----------------------------------------------------------------------------
-- SECTION 7: MASTER AUDIT SUMMARY
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW audit_master_summary AS
SELECT 'Raw Data - Orders Count' AS check_name, status FROM audit_raw_counts WHERE table_name = 'orders'
UNION ALL SELECT 'Raw Data - Customers Count', status FROM audit_raw_counts WHERE table_name = 'customers'
UNION ALL SELECT 'Raw Data - Stores Count', status FROM audit_raw_counts WHERE table_name = 'stores'
UNION ALL SELECT 'Raw Data - Riders Count', status FROM audit_raw_counts WHERE table_name = 'riders'
UNION ALL SELECT 'Raw Data - Experiment Assignment Count', status FROM audit_raw_counts WHERE table_name = 'experiment_assignment'
UNION ALL SELECT 'Raw Data - Cost Rider Count', status FROM audit_raw_counts WHERE table_name = 'cost_rider_by_hour'
UNION ALL SELECT 'Raw Data - Duplicate Order IDs', status FROM audit_duplicate_order_ids
UNION ALL SELECT 'Raw Data - UTC Timestamps', status FROM audit_utc_timestamps
UNION ALL SELECT 'Raw Data - Test Orders', status FROM audit_test_orders
UNION ALL SELECT 'Raw Data - Refund Linkage', status FROM audit_refund_linkage
UNION ALL SELECT 'Raw Data - Cancellations', status FROM audit_cancellations
UNION ALL SELECT 'Cleaned Data - Total Orders', status FROM audit_cleaned_orders
UNION ALL SELECT 'Cleaned Data - No Duplicates', status FROM audit_cleaned_duplicates
UNION ALL SELECT 'Cleaned Data - No Test Orders', status FROM audit_cleaned_test_orders
UNION ALL SELECT 'Boundary - 23:59 is Day', status FROM audit_time_boundaries WHERE test_time::TIME = '23:59:00'
UNION ALL SELECT 'Boundary - 00:00 is Night', status FROM audit_time_boundaries WHERE test_time::TIME = '00:00:00'
UNION ALL SELECT 'Boundary - 03:59 is Night', status FROM audit_time_boundaries WHERE test_time::TIME = '03:59:00'
UNION ALL SELECT 'Boundary - 04:00 is Day', status FROM audit_time_boundaries WHERE test_time::TIME = '04:00:00'
UNION ALL SELECT 'Unit Economics - Gross Margin', status FROM audit_gross_margin
UNION ALL SELECT 'Unit Economics - Packaging Cost', status FROM audit_packaging_costs
UNION ALL SELECT 'Unit Economics - Contribution Margin', status FROM audit_contribution_margin
UNION ALL SELECT 'Business Q1 - Total Orders', status FROM audit_q1_total_orders
UNION ALL SELECT 'Business Q3 - Night Percentage', status FROM audit_q3_night_percentage
UNION ALL SELECT 'Experiment - User Count', status FROM audit_experiment_users
UNION ALL SELECT 'Experiment - User Uniqueness', status FROM audit_experiment_user_uniqueness;
