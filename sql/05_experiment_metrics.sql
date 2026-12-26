-- =============================================================================
-- Zippto Night Owl - Free Delivery A/B Experiment Analysis
-- =============================================================================
-- Purpose: Comprehensive experiment analysis with proper user-level aggregation
-- 
-- Experiment Design:
--   - Assignment Date: September 28, 2026
--   - Treatment: free_delivery (N=21,098)
--   - Control: control (N=20,902)
--   - Total Assigned: 42,000 customers
--
-- Analysis Period: 8 weeks post-launch (Sep 28 - Nov 23, 2026)
-- 
-- Key Principles:
--   1. User is the unit of analysis (not orders)
--   2. ALL 42,000 assigned users must appear in final table
--   3. Zero-order users are critical for conversion analysis
--   4. Pre-experiment balance checks required
-- =============================================================================

-- =============================================================================
-- STEP 1: BASELINE DEMOGRAPHICS & PRE-EXPERIMENT BEHAVIOR
-- =============================================================================

-- Get customer demographics
CREATE OR REPLACE TABLE customer_demographics AS
SELECT 
    c.customer_id,
    c.city,
    c.signup_date,
    c.signup_date::DATE as signup_date_only,
    -- Calculate days since signup at assignment
    DATE_DIFF('day', c.signup_date::DATE, DATE '2026-09-28') as days_since_signup_at_assignment,
    -- Calculate account age in weeks
    DATE_DIFF('day', c.signup_date::DATE, DATE '2026-09-28') / 7.0 as weeks_since_signup
FROM customers c;

-- Pre-experiment order behavior (before Sep 28, 2026)
CREATE OR REPLACE TABLE pre_experiment_behavior AS
SELECT 
    c.customer_id,
    -- Order counts
    COUNT(o.order_id) as pre_total_orders,
    SUM(CASE WHEN o.is_night_order THEN 1 ELSE 0 END) as pre_night_orders,
    SUM(CASE WHEN NOT o.is_night_order THEN 1 ELSE 0 END) as pre_day_orders,
    -- GMV
    COALESCE(SUM(o.gmv), 0) as pre_total_gmv,
    COALESCE(SUM(CASE WHEN o.is_night_order THEN o.gmv ELSE 0 END), 0) as pre_night_gmv,
    -- Average order value (only for customers with orders)
    CASE WHEN COUNT(o.order_id) > 0 
        THEN AVG(o.gmv) 
        ELSE NULL 
    END as pre_avg_order_value,
    -- First and last order dates
    MIN(o.created_at_ist) as first_order_date,
    MAX(o.created_at_ist) as last_pre_experiment_order_date,
    -- Binary indicators
    CASE WHEN COUNT(o.order_id) > 0 THEN 1 ELSE 0 END as had_pre_orders,
    CASE WHEN SUM(CASE WHEN o.is_night_order THEN 1 ELSE 0 END) > 0 THEN 1 ELSE 0 END as had_pre_night_orders
FROM customers c
LEFT JOIN cleaned_orders o 
    ON c.customer_id = o.customer_id 
    AND o.created_at_ist < TIMESTAMP '2026-09-28 00:00:00'
GROUP BY c.customer_id;

-- =============================================================================
-- STEP 2: POST-EXPERIMENT ORDER BEHAVIOR
-- =============================================================================

-- Define experiment window: 8 weeks (56 days) from Sep 28 to Nov 23, 2026
CREATE OR REPLACE TABLE post_experiment_orders AS
SELECT 
    o.*,
    -- Week number (1-8)
    CAST(DATE_DIFF('day', DATE '2026-09-28', o.created_at_ist::DATE) / 7 AS INTEGER) + 1 as experiment_week,
    -- Days since assignment
    DATE_DIFF('day', DATE '2026-09-28', o.created_at_ist::DATE) as days_since_assignment
FROM cleaned_orders o
WHERE o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00'
    AND o.created_at_ist < TIMESTAMP '2026-11-23 00:00:00'  -- Exactly 8 weeks
    AND o.customer_id IS NOT NULL;

-- Post-experiment behavior aggregated by user
CREATE OR REPLACE TABLE post_experiment_behavior AS
SELECT 
    c.customer_id,
    -- Order counts
    COUNT(po.order_id) as post_total_orders,
    SUM(CASE WHEN po.is_night_order THEN 1 ELSE 0 END) as post_night_orders,
    SUM(CASE WHEN NOT po.is_night_order THEN 1 ELSE 0 END) as post_day_orders,
    -- GMV
    COALESCE(SUM(po.gmv), 0) as post_total_gmv,
    COALESCE(SUM(CASE WHEN po.is_night_order THEN po.gmv ELSE 0 END), 0) as post_night_gmv,
    COALESCE(SUM(CASE WHEN NOT po.is_night_order THEN po.gmv ELSE 0 END), 0) as post_day_gmv,
    -- Average order value (only for customers with orders)
    CASE WHEN COUNT(po.order_id) > 0 
        THEN AVG(po.gmv) 
        ELSE NULL 
    END as post_avg_order_value,
    -- Contribution margin (from unit_economics_orders)
    COALESCE(SUM(ue.contribution_margin_final), 0) as post_total_contribution,
    COALESCE(SUM(CASE WHEN po.is_night_order THEN ue.contribution_margin_final ELSE 0 END), 0) as post_night_contribution,
    COALESCE(SUM(CASE WHEN NOT po.is_night_order THEN ue.contribution_margin_final ELSE 0 END), 0) as post_day_contribution,
    -- Binary conversion indicators
    CASE WHEN COUNT(po.order_id) > 0 THEN 1 ELSE 0 END as converted_overall,
    CASE WHEN SUM(CASE WHEN po.is_night_order THEN 1 ELSE 0 END) > 0 THEN 1 ELSE 0 END as converted_night,
    -- Repeat purchase indicators
    CASE WHEN COUNT(po.order_id) >= 2 THEN 1 ELSE 0 END as repeat_overall,
    CASE WHEN SUM(CASE WHEN po.is_night_order THEN 1 ELSE 0 END) >= 2 THEN 1 ELSE 0 END as repeat_night,
    -- First order timing
    MIN(po.created_at_ist) as first_post_order_date,
    MIN(CASE WHEN po.is_night_order THEN po.created_at_ist ELSE NULL END) as first_night_order_date
FROM customers c
LEFT JOIN post_experiment_orders po ON c.customer_id = po.customer_id
LEFT JOIN unit_economics_orders ue ON po.order_id = ue.order_id
GROUP BY c.customer_id;

-- =============================================================================
-- STEP 3: USER-LEVEL EXPERIMENT TABLE (PRIMARY ANALYTICAL TABLE)
-- =============================================================================
-- Every assigned customer appears exactly once
-- Includes zero-order customers for proper conversion analysis

CREATE OR REPLACE TABLE user_level_experiment AS
SELECT 
    -- Experiment assignment
    ea.customer_id,
    ea.experiment_group,
    ea.assigned_at,
    
    -- Demographics
    cd.city,
    cd.signup_date,
    cd.days_since_signup_at_assignment,
    cd.weeks_since_signup,
    
    -- Pre-experiment behavior (baseline)
    COALESCE(pre.pre_total_orders, 0) as pre_total_orders,
    COALESCE(pre.pre_night_orders, 0) as pre_night_orders,
    COALESCE(pre.pre_day_orders, 0) as pre_day_orders,
    COALESCE(pre.pre_total_gmv, 0) as pre_total_gmv,
    COALESCE(pre.pre_night_gmv, 0) as pre_night_gmv,
    pre.pre_avg_order_value,
    COALESCE(pre.had_pre_orders, 0) as had_pre_orders,
    COALESCE(pre.had_pre_night_orders, 0) as had_pre_night_orders,
    
    -- Post-experiment behavior (outcomes)
    COALESCE(post.post_total_orders, 0) as post_total_orders,
    COALESCE(post.post_night_orders, 0) as post_night_orders,
    COALESCE(post.post_day_orders, 0) as post_day_orders,
    COALESCE(post.post_total_gmv, 0) as post_total_gmv,
    COALESCE(post.post_night_gmv, 0) as post_night_gmv,
    COALESCE(post.post_day_gmv, 0) as post_day_gmv,
    post.post_avg_order_value,
    COALESCE(post.post_total_contribution, 0) as post_total_contribution,
    COALESCE(post.post_night_contribution, 0) as post_night_contribution,
    COALESCE(post.post_day_contribution, 0) as post_day_contribution,
    
    -- Conversion indicators
    COALESCE(post.converted_overall, 0) as converted_overall,
    COALESCE(post.converted_night, 0) as converted_night,
    COALESCE(post.repeat_overall, 0) as repeat_overall,
    COALESCE(post.repeat_night, 0) as repeat_night,
    
    -- Timing
    post.first_post_order_date,
    post.first_night_order_date

FROM cleaned_assignments ea
LEFT JOIN customer_demographics cd ON ea.customer_id = cd.customer_id
LEFT JOIN pre_experiment_behavior pre ON ea.customer_id = pre.customer_id
LEFT JOIN post_experiment_behavior post ON ea.customer_id = post.customer_id;

-- Validation: Ensure all 42,000 users present
CREATE OR REPLACE VIEW vw_user_level_validation AS
SELECT 
    COUNT(*) as total_users,
    COUNT(DISTINCT customer_id) as unique_users,
    SUM(CASE WHEN experiment_group = 'free_delivery' THEN 1 ELSE 0 END) as treatment_count,
    SUM(CASE WHEN experiment_group = 'control' THEN 1 ELSE 0 END) as control_count,
    -- Should be 42,000
    CASE WHEN COUNT(*) = 42000 THEN '✓ PASS' ELSE '✗ FAIL' END as row_count_check,
    -- Should be 42,000
    CASE WHEN COUNT(DISTINCT customer_id) = 42000 THEN '✓ PASS' ELSE '✗ FAIL' END as uniqueness_check
FROM user_level_experiment;

-- =============================================================================
-- STEP 4: RANDOMIZATION BALANCE CHECKS
-- =============================================================================

-- Check 1: Group sizes
CREATE OR REPLACE VIEW vw_balance_group_sizes AS
SELECT 
    experiment_group,
    COUNT(*) as n_users,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) as pct_of_total
FROM user_level_experiment
GROUP BY experiment_group
ORDER BY experiment_group;

-- Check 2: City distribution balance
CREATE OR REPLACE VIEW vw_balance_city_distribution AS
SELECT 
    city,
    experiment_group,
    COUNT(*) as n_users,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY experiment_group), 2) as pct_within_group
FROM user_level_experiment
GROUP BY city, experiment_group
ORDER BY city, experiment_group;

-- Check 3: Account age balance
CREATE OR REPLACE VIEW vw_balance_account_age AS
SELECT 
    experiment_group,
    COUNT(*) as n_users,
    ROUND(AVG(days_since_signup_at_assignment), 2) as avg_days_since_signup,
    ROUND(STDDEV(days_since_signup_at_assignment), 2) as stddev_days_since_signup,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY days_since_signup_at_assignment), 2) as median_days_since_signup
FROM user_level_experiment
GROUP BY experiment_group
ORDER BY experiment_group;

-- Check 4: Pre-experiment order frequency balance
CREATE OR REPLACE VIEW vw_balance_pre_orders AS
SELECT 
    experiment_group,
    COUNT(*) as n_users,
    ROUND(AVG(pre_total_orders), 4) as avg_pre_total_orders,
    ROUND(STDDEV(pre_total_orders), 4) as stddev_pre_total_orders,
    ROUND(AVG(pre_night_orders), 4) as avg_pre_night_orders,
    ROUND(AVG(CAST(had_pre_orders AS DOUBLE)), 4) as pct_had_pre_orders,
    ROUND(AVG(CAST(had_pre_night_orders AS DOUBLE)), 4) as pct_had_pre_night_orders
FROM user_level_experiment
GROUP BY experiment_group
ORDER BY experiment_group;

-- Check 5: Pre-experiment GMV balance
CREATE OR REPLACE VIEW vw_balance_pre_gmv AS
SELECT 
    experiment_group,
    COUNT(*) as n_users,
    ROUND(AVG(pre_total_gmv), 2) as avg_pre_total_gmv,
    ROUND(STDDEV(pre_total_gmv), 2) as stddev_pre_total_gmv,
    ROUND(AVG(pre_night_gmv), 2) as avg_pre_night_gmv
FROM user_level_experiment
GROUP BY experiment_group
ORDER BY experiment_group;

-- =============================================================================
-- STEP 5: EXPERIMENT OUTCOME METRICS (USER-LEVEL AGGREGATES)
-- =============================================================================

-- Primary outcomes by experiment group
CREATE OR REPLACE VIEW vw_experiment_outcomes AS
SELECT 
    experiment_group,
    COUNT(*) as n_users,
    
    -- Conversion rates
    ROUND(AVG(CAST(converted_overall AS DOUBLE)) * 100, 2) as overall_conversion_rate_pct,
    ROUND(AVG(CAST(converted_night AS DOUBLE)) * 100, 2) as night_conversion_rate_pct,
    
    -- Orders per assigned user
    ROUND(AVG(post_total_orders), 4) as avg_total_orders_per_user,
    ROUND(AVG(post_night_orders), 4) as avg_night_orders_per_user,
    ROUND(AVG(post_day_orders), 4) as avg_day_orders_per_user,
    
    -- GMV per assigned user
    ROUND(AVG(post_total_gmv), 2) as avg_total_gmv_per_user,
    ROUND(AVG(post_night_gmv), 2) as avg_night_gmv_per_user,
    ROUND(AVG(post_day_gmv), 2) as avg_day_gmv_per_user,
    
    -- Average order value (among converters only)
    ROUND(AVG(post_avg_order_value), 2) as avg_order_value,
    
    -- Contribution margin per assigned user
    ROUND(AVG(post_total_contribution), 2) as avg_total_contribution_per_user,
    ROUND(AVG(post_night_contribution), 2) as avg_night_contribution_per_user,
    ROUND(AVG(post_day_contribution), 2) as avg_day_contribution_per_user,
    
    -- Repeat rates
    ROUND(AVG(CAST(repeat_overall AS DOUBLE)) * 100, 2) as overall_repeat_rate_pct,
    ROUND(AVG(CAST(repeat_night AS DOUBLE)) * 100, 2) as night_repeat_rate_pct,
    
    -- Total counts
    SUM(post_total_orders) as total_orders,
    SUM(post_night_orders) as total_night_orders,
    SUM(post_day_orders) as total_day_orders
    
FROM user_level_experiment
GROUP BY experiment_group
ORDER BY experiment_group DESC;  -- free_delivery first

-- =============================================================================
-- STEP 6: WEEKLY TIME SERIES (NOVELTY EFFECT ANALYSIS)
-- =============================================================================

-- Weekly orders per user by experiment group
CREATE OR REPLACE TABLE weekly_experiment_metrics AS
WITH weekly_orders AS (
    SELECT 
        po.customer_id,
        ea.experiment_group,
        po.experiment_week,
        COUNT(*) as week_total_orders,
        SUM(CASE WHEN po.is_night_order THEN 1 ELSE 0 END) as week_night_orders,
        SUM(CASE WHEN NOT po.is_night_order THEN 1 ELSE 0 END) as week_day_orders,
        SUM(po.gmv) as week_total_gmv,
        SUM(CASE WHEN po.is_night_order THEN po.gmv ELSE 0 END) as week_night_gmv
    FROM post_experiment_orders po
    INNER JOIN cleaned_assignments ea ON po.customer_id = ea.customer_id
    WHERE po.experiment_week BETWEEN 1 AND 8
    GROUP BY po.customer_id, ea.experiment_group, po.experiment_week
),
all_user_weeks AS (
    -- Create cartesian product: all users × all weeks (1-8)
    SELECT 
        ule.customer_id,
        ule.experiment_group,
        w.week_num as experiment_week
    FROM user_level_experiment ule
    CROSS JOIN (
        SELECT UNNEST(GENERATE_SERIES(1, 8, 1)) as week_num
    ) w
)
SELECT 
    auw.experiment_group,
    auw.experiment_week,
    COUNT(DISTINCT auw.customer_id) as n_users,
    
    -- Orders per assigned user (including zero-order users)
    ROUND(AVG(COALESCE(wo.week_total_orders, 0)), 6) as avg_total_orders_per_user,
    ROUND(AVG(COALESCE(wo.week_night_orders, 0)), 6) as avg_night_orders_per_user,
    ROUND(AVG(COALESCE(wo.week_day_orders, 0)), 6) as avg_day_orders_per_user,
    
    -- GMV per assigned user
    ROUND(AVG(COALESCE(wo.week_total_gmv, 0)), 2) as avg_total_gmv_per_user,
    ROUND(AVG(COALESCE(wo.week_night_gmv, 0)), 2) as avg_night_gmv_per_user,
    
    -- Total orders
    SUM(COALESCE(wo.week_total_orders, 0)) as total_orders,
    SUM(COALESCE(wo.week_night_orders, 0)) as total_night_orders
    
FROM all_user_weeks auw
LEFT JOIN weekly_orders wo 
    ON auw.customer_id = wo.customer_id 
    AND auw.experiment_week = wo.experiment_week
GROUP BY auw.experiment_group, auw.experiment_week
ORDER BY auw.experiment_week, auw.experiment_group DESC;

-- Weekly lift calculation
CREATE OR REPLACE VIEW vw_weekly_lift AS
WITH treatment AS (
    SELECT 
        experiment_week,
        avg_night_orders_per_user as treatment_night_orders
    FROM weekly_experiment_metrics
    WHERE experiment_group = 'free_delivery'
),
control AS (
    SELECT 
        experiment_week,
        avg_night_orders_per_user as control_night_orders
    FROM weekly_experiment_metrics
    WHERE experiment_group = 'control'
)
SELECT 
    t.experiment_week,
    t.treatment_night_orders,
    c.control_night_orders,
    ROUND(t.treatment_night_orders - c.control_night_orders, 6) as absolute_lift,
    ROUND(((t.treatment_night_orders / NULLIF(c.control_night_orders, 0)) - 1) * 100, 2) as pct_lift
FROM treatment t
INNER JOIN control c ON t.experiment_week = c.experiment_week
ORDER BY t.experiment_week;

-- =============================================================================
-- VALIDATION QUERIES
-- =============================================================================

-- Final validation summary
CREATE OR REPLACE VIEW vw_experiment_validation_summary AS
SELECT 
    'Total users in experiment table' as check_description,
    (SELECT COUNT(*) FROM user_level_experiment) as actual_value,
    42000 as expected_value,
    CASE WHEN (SELECT COUNT(*) FROM user_level_experiment) = 42000 
        THEN '✓ PASS' ELSE '✗ FAIL' 
    END as status
UNION ALL
SELECT 
    'Unique customer_ids',
    (SELECT COUNT(DISTINCT customer_id) FROM user_level_experiment),
    42000,
    CASE WHEN (SELECT COUNT(DISTINCT customer_id) FROM user_level_experiment) = 42000 
        THEN '✓ PASS' ELSE '✗ FAIL' 
    END
UNION ALL
SELECT 
    'Treatment group size',
    (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group = 'free_delivery'),
    21098,
    CASE WHEN (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group = 'free_delivery') = 21098 
        THEN '✓ PASS' ELSE '✗ FAIL' 
    END
UNION ALL
SELECT 
    'Control group size',
    (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group = 'control'),
    20902,
    CASE WHEN (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group = 'control') = 20902 
        THEN '✓ PASS' ELSE '✗ FAIL' 
    END
UNION ALL
SELECT 
    'Users with NULL experiment_group',
    (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group IS NULL),
    0,
    CASE WHEN (SELECT COUNT(*) FROM user_level_experiment WHERE experiment_group IS NULL) = 0 
        THEN '✓ PASS' ELSE '✗ FAIL' 
    END;

-- =============================================================================
-- EXPORT QUERIES
-- =============================================================================

-- Export user-level table (will be saved as parquet by Python)
CREATE OR REPLACE VIEW vw_export_user_level AS
SELECT * FROM user_level_experiment;

-- Export experiment results summary
CREATE OR REPLACE VIEW vw_export_experiment_results AS
SELECT * FROM vw_experiment_outcomes;

-- Export weekly metrics
CREATE OR REPLACE VIEW vw_export_weekly_metrics AS
SELECT * FROM weekly_experiment_metrics;

-- Export weekly lift
CREATE OR REPLACE VIEW vw_export_weekly_lift AS
SELECT * FROM vw_weekly_lift;

-- Export all balance checks
CREATE OR REPLACE VIEW vw_export_balance_checks AS
SELECT 
    'Group Sizes' as check_category,
    experiment_group,
    CAST(n_users AS VARCHAR) as metric_value,
    'count' as metric_type
FROM vw_balance_group_sizes
UNION ALL
SELECT 
    'Account Age (days)',
    experiment_group,
    CAST(avg_days_since_signup AS VARCHAR),
    'mean'
FROM vw_balance_account_age
UNION ALL
SELECT 
    'Pre-experiment Orders',
    experiment_group,
    CAST(avg_pre_total_orders AS VARCHAR),
    'mean'
FROM vw_balance_pre_orders
UNION ALL
SELECT 
    'Pre-experiment GMV',
    experiment_group,
    CAST(avg_pre_total_gmv AS VARCHAR),
    'mean'
FROM vw_balance_pre_gmv
ORDER BY check_category, experiment_group;

-- =============================================================================
-- END OF SQL SCRIPT
-- =============================================================================

-- Display validation results
SELECT '=== EXPERIMENT TABLE VALIDATION ===' as message;
SELECT * FROM vw_experiment_validation_summary;

SELECT '=== RANDOMIZATION BALANCE CHECKS ===' as message;
SELECT * FROM vw_balance_group_sizes;

SELECT '=== EXPERIMENT OUTCOMES ===' as message;
SELECT * FROM vw_experiment_outcomes;

SELECT '=== WEEKLY LIFT TREND ===' as message;
SELECT * FROM vw_weekly_lift;
