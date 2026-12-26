-- =============================================================================
-- ZIPPTO NIGHT OWL PROJECT AUDIT - SIMPLIFIED QUERIES
-- Using actual table schemas
-- =============================================================================

-- RAW DATA COUNTS
SELECT 'RAW_ORDERS' AS check_name, COUNT(*) AS actual, 340249 AS expected, 
    CASE WHEN COUNT(*) = 340249 THEN 'PASS' ELSE 'FAIL' END AS status FROM orders;

SELECT 'RAW_CUSTOMERS' AS check_name, COUNT(*) AS actual, 42000 AS expected,
    CASE WHEN COUNT(*) = 42000 THEN 'PASS' ELSE 'FAIL' END AS status FROM customers;

SELECT 'RAW_STORES' AS check_name, COUNT(*) AS actual, 28 AS expected,
    CASE WHEN COUNT(*) = 28 THEN 'PASS' ELSE 'FAIL' END AS status FROM stores;

SELECT 'RAW_RIDERS' AS check_name, COUNT(*) AS actual, 240 AS expected,
    CASE WHEN COUNT(*) = 240 THEN 'PASS' ELSE 'FAIL' END AS status FROM riders;

-- DUPLICATE IDS
SELECT 'DUPLICATE_ORDER_IDS' AS check_name,
    COUNT(*) - COUNT(DISTINCT order_id) AS actual,
    3702 AS expected,
    CASE WHEN COUNT(*) - COUNT(DISTINCT order_id) = 3702 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders;

-- UTC TIMESTAMPS (check for 'Z' suffix or timezone info)
SELECT 'UTC_TIMESTAMPS' AS check_name,
    COUNT(*) AS actual,
    102224 AS expected,
    CASE WHEN COUNT(*) BETWEEN 102000 AND 102500 THEN 'PASS' ELSE 'CHECK' END AS status
FROM orders
WHERE created_at::VARCHAR LIKE '%Z' OR created_at::VARCHAR LIKE '%+%' OR created_at::VARCHAR LIKE '%UTC%';

-- TEST ORDERS
SELECT 'TEST_ORDERS' AS check_name,
    SUM(CASE WHEN is_test THEN 1 ELSE 0 END) AS actual,
    917 AS expected,
    CASE WHEN SUM(CASE WHEN is_test THEN 1 ELSE 0 END) = 917 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders;

-- CANCELLED ORDERS
SELECT 'CANCELLED_ORDERS' AS check_name,
    COUNT(*) AS actual,
    8793 AS expected,
    CASE WHEN COUNT(*) = 8793 THEN 'PASS' ELSE 'FAIL' END AS status
FROM orders
WHERE status = 'cancelled';

-- CLEANED ORDERS COUNT
SELECT 'CLEANED_ORDERS' AS check_name,
    COUNT(*) AS actual,
    316981 AS expected,
    CASE WHEN COUNT(*) = 316981 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- NO DUPLICATES IN CLEANED
SELECT 'CLEANED_NO_DUPLICATES' AS check_name,
    COUNT(*) - COUNT(DISTINCT order_id) AS actual,
    0 AS expected,
    CASE WHEN COUNT(*) = COUNT(DISTINCT order_id) THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- NO TEST ORDERS IN CLEANED
SELECT 'CLEANED_NO_TEST' AS check_name,
    SUM(CASE WHEN is_test THEN 1 ELSE 0 END) AS actual,
    0 AS expected,
    CASE WHEN SUM(CASE WHEN is_test THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- NIGHT CLASSIFICATION BOUNDARIES
SELECT 'NIGHT_HOUR_RANGE' AS check_name,
    MIN(order_hour) AS min_hour,
    MAX(order_hour) AS max_hour,
    'Night should be 0-3' AS expected,
    CASE WHEN MIN(order_hour) = 0 AND MAX(order_hour) = 3 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders
WHERE is_night_order = TRUE;

SELECT 'DAY_HOUR_RANGE' AS check_name,
    MIN(order_hour) AS min_hour,
    MAX(order_hour) AS max_hour,
    'Day should be 4-23' AS expected,
    CASE WHEN MIN(order_hour) = 4 AND MAX(order_hour) = 23 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders
WHERE is_night_order = FALSE;

-- NIGHT PERCENTAGE
SELECT 'NIGHT_PERCENTAGE' AS check_name,
    ROUND(100.0 * SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) / COUNT(*), 2) AS actual,
    8.61 AS expected,
    CASE WHEN ABS(ROUND(100.0 * SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) / COUNT(*), 2) - 8.61) < 0.5 THEN 'PASS' ELSE 'FAIL' END AS status
FROM cleaned_orders;

-- UNIT ECONOMICS TABLE ROW COUNT MATCHES
SELECT 'UNIT_ECONOMICS_ROWS' AS check_name,
    COUNT(*) AS actual,
    316981 AS expected,
    CASE WHEN COUNT(*) = 316981 THEN 'PASS' ELSE 'FAIL' END AS status
FROM unit_economics_orders;

-- EXPERIMENT USER COUNT
SELECT 'EXPERIMENT_USERS' AS check_name,
    COUNT(*) AS actual,
    42000 AS expected,
    CASE WHEN COUNT(*) = 42000 THEN 'PASS' ELSE 'FAIL' END AS status
FROM user_level_experiment;

-- EXPERIMENT USER UNIQUENESS
SELECT 'EXPERIMENT_UNIQUE_USERS' AS check_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT customer_id) AS unique_users,
    CASE WHEN COUNT(*) = COUNT(DISTINCT customer_id) THEN 'PASS' ELSE 'FAIL' END AS status
FROM user_level_experiment;

-- CITY STANDARDIZATION
SELECT 'CITY_STANDARDIZATION' AS check_name,
    STRING_AGG(DISTINCT city, ', ' ORDER BY city) AS cities,
    'Should be: Bengaluru, Gurugram, Hyderabad, Mumbai' AS expected,
    CASE WHEN COUNT(DISTINCT city) = 4 THEN 'PASS' ELSE 'CHECK' END AS status
FROM cleaned_orders;

-- REFUND COUNT
SELECT 'REFUND_COUNT' AS check_name,
    COUNT(*) AS actual,
    'Around 10000' AS expected,
    CASE WHEN COUNT(*) BETWEEN 9000 AND 11000 THEN 'PASS' ELSE 'CHECK' END AS status
FROM cleaned_refunds;
