-- =============================================================================
-- Zippto Night Owl - Data Cleaning
-- =============================================================================
-- Purpose: Clean and normalize raw orders data
-- Target: 316,981 delivered, non-test, deduplicated orders
-- =============================================================================

-- =============================================================================
-- STEP 1: TIMESTAMP NORMALIZATION
-- =============================================================================
-- app timestamps are naive IST
-- legacy_pos timestamps are UTC (ending in Z) and need conversion to IST

CREATE OR REPLACE VIEW vw_orders_with_normalized_timestamps AS
SELECT 
    *,
    CASE 
        -- legacy_pos: Convert UTC to IST (Asia/Kolkata)
        WHEN source_system = 'legacy_pos' AND created_at::VARCHAR LIKE '%Z' THEN
            (created_at AT TIME ZONE 'UTC') AT TIME ZONE 'Asia/Kolkata'
        -- app: Treat as local IST (no conversion needed)
        WHEN source_system = 'app' THEN
            created_at
        -- Fallback for any other cases
        ELSE created_at
    END as created_at_ist
FROM orders;

-- =============================================================================
-- STEP 2: CITY STANDARDIZATION
-- =============================================================================

CREATE OR REPLACE VIEW vw_orders_with_standardized_city AS
SELECT 
    *,
    CASE 
        WHEN LOWER(TRIM(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
        WHEN LOWER(TRIM(city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
        WHEN LOWER(TRIM(city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
        WHEN LOWER(TRIM(city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
        ELSE TRIM(city)  -- Keep as-is if not in mapping
    END as city_clean
FROM vw_orders_with_normalized_timestamps;

-- =============================================================================
-- STEP 3: IDENTIFY CANONICAL RECORDS (DEDUPLICATION STRATEGY)
-- =============================================================================
-- For duplicate order_ids, prefer 'app' source_system over 'legacy_pos'
-- Use ROW_NUMBER() to rank duplicates

CREATE OR REPLACE VIEW vw_orders_with_dedup_rank AS
WITH numbered AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (ORDER BY order_id, created_at_ist) as row_id
    FROM vw_orders_with_standardized_city
)
SELECT 
    *,
    ROW_NUMBER() OVER (
        PARTITION BY order_id
        ORDER BY 
            -- Prefer app over legacy_pos
            CASE WHEN source_system = 'app' THEN 1 ELSE 2 END,
            -- Then prefer earlier timestamp
            created_at_ist,
            -- Use row_id as final tiebreaker
            row_id
    ) as dedup_rank,
    -- Flag if this is a duplicate
    COUNT(*) OVER (PARTITION BY order_id) as duplicate_count
FROM numbered;

-- =============================================================================
-- STEP 4: SEPARATE REFUNDS
-- =============================================================================
-- Refunds have order_id ending in -R
-- Extract original order ID and link to original

CREATE OR REPLACE TABLE cleaned_refunds AS
SELECT 
    order_id as refund_id,
    SUBSTRING(order_id, 1, LENGTH(order_id) - 2) as original_order_id,
    customer_id,
    store_id,
    rider_id,
    city_clean as city,
    created_at_ist,
    source_system,
    status,
    gmv as refund_amount,  -- Will be negative
    discount,
    delivery_fee,
    promo_code,
    dedup_rank,
    duplicate_count
FROM vw_orders_with_dedup_rank
WHERE order_id LIKE '%-R'
    AND dedup_rank = 1;  -- Keep only canonical refund records

-- =============================================================================
-- STEP 5: SEPARATE CANCELLED ORDERS
-- =============================================================================

CREATE OR REPLACE TABLE cleaned_cancellations AS
SELECT 
    order_id,
    customer_id,
    store_id,
    rider_id,
    city_clean as city,
    created_at_ist,
    source_system,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test,
    dedup_rank,
    duplicate_count
FROM vw_orders_with_dedup_rank
WHERE status = 'CANCELLED'
    AND order_id NOT LIKE '%-R'  -- Exclude refunds
    AND dedup_rank = 1;  -- Keep only canonical records

-- =============================================================================
-- STEP 6: CREATE CLEANED DELIVERED ORDERS TABLE
-- =============================================================================
-- Target: 316,981 records
-- Delivered, non-test, non-refund, deduplicated

CREATE OR REPLACE TABLE cleaned_orders AS
SELECT 
    order_id,
    customer_id,
    store_id,
    rider_id,
    city_clean as city,
    created_at_ist,
    EXTRACT(HOUR FROM created_at_ist) as order_hour,
    EXTRACT(DOW FROM created_at_ist) as day_of_week,
    DATE(created_at_ist) as order_date,
    source_system,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test,
    -- Derived fields
    CASE 
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN TRUE
        ELSE FALSE
    END as is_night_order,
    CASE 
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 'night'
        ELSE 'standard'
    END as order_period,
    -- Deduplication tracking
    dedup_rank,
    duplicate_count,
    CASE 
        WHEN duplicate_count > 1 THEN TRUE
        ELSE FALSE
    END as was_duplicate
FROM vw_orders_with_dedup_rank
WHERE status = 'DELIVERED'
    AND is_test = FALSE
    AND order_id NOT LIKE '%-R'  -- Exclude refunds
    AND dedup_rank = 1;  -- Keep only canonical records

-- =============================================================================
-- STEP 7: CLEAN EXPERIMENT ASSIGNMENTS
-- =============================================================================
-- Keep all experiment assignments, but standardize city if needed

CREATE OR REPLACE TABLE cleaned_assignments AS
SELECT 
    ea.customer_id,
    ea.experiment_group,
    ea.assigned_at,
    c.city as customer_city,
    -- Standardize city from customers table
    CASE 
        WHEN LOWER(TRIM(c.city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
        WHEN LOWER(TRIM(c.city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
        WHEN LOWER(TRIM(c.city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
        WHEN LOWER(TRIM(c.city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
        ELSE TRIM(c.city)
    END as city_clean
FROM experiment_assignment ea
LEFT JOIN customers c ON ea.customer_id = c.customer_id;

-- =============================================================================
-- STEP 8: DATA VALIDATION ASSERTIONS
-- =============================================================================

-- Assertion 1: Check cleaned_orders count
CREATE OR REPLACE VIEW vw_cleaning_validation AS
SELECT 
    'cleaned_orders' as table_name,
    COUNT(*) as actual_count,
    316981 as expected_count,
    CASE 
        WHEN COUNT(*) = 316981 THEN '✓ PASS'
        ELSE '✗ FAIL - Investigate discrepancy'
    END as validation_status
FROM cleaned_orders

UNION ALL

-- Assertion 2: Verify no duplicates in cleaned_orders
SELECT 
    'cleaned_orders_uniqueness',
    COUNT(*) - COUNT(DISTINCT order_id),
    0,
    CASE 
        WHEN COUNT(*) = COUNT(DISTINCT order_id) THEN '✓ PASS'
        ELSE '✗ FAIL - Duplicates exist'
    END
FROM cleaned_orders

UNION ALL

-- Assertion 3: Verify no test orders in cleaned_orders
SELECT 
    'cleaned_orders_no_test',
    SUM(CASE WHEN is_test = TRUE THEN 1 ELSE 0 END),
    0,
    CASE 
        WHEN SUM(CASE WHEN is_test = TRUE THEN 1 ELSE 0 END) = 0 THEN '✓ PASS'
        ELSE '✗ FAIL - Test orders found'
    END
FROM cleaned_orders

UNION ALL

-- Assertion 4: Verify no refunds in cleaned_orders
SELECT 
    'cleaned_orders_no_refunds',
    COUNT(*),
    0,
    CASE 
        WHEN COUNT(*) = 0 THEN '✓ PASS'
        ELSE '✗ FAIL - Refunds found'
    END
FROM cleaned_orders
WHERE order_id LIKE '%-R'

UNION ALL

-- Assertion 5: Verify all cleaned_orders are DELIVERED
SELECT 
    'cleaned_orders_all_delivered',
    COUNT(*) - SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END),
    0,
    CASE 
        WHEN COUNT(*) = SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) THEN '✓ PASS'
        ELSE '✗ FAIL - Non-delivered found'
    END
FROM cleaned_orders;

-- =============================================================================
-- STEP 9: CLEANING SUMMARY REPORT
-- =============================================================================

CREATE OR REPLACE VIEW vw_cleaning_summary AS
SELECT 'Raw Orders' as stage, COUNT(*) as record_count FROM orders
UNION ALL
SELECT 'Duplicate Order IDs Removed', SUM(CASE WHEN duplicate_count > 1 AND dedup_rank > 1 THEN 1 ELSE 0 END) FROM vw_orders_with_dedup_rank
UNION ALL
SELECT 'Test Orders Excluded', COUNT(*) FROM orders WHERE is_test = TRUE AND status = 'DELIVERED'
UNION ALL
SELECT 'Refund Records Separated', COUNT(*) FROM cleaned_refunds
UNION ALL
SELECT 'Cancelled Orders Separated', COUNT(*) FROM cleaned_cancellations
UNION ALL
SELECT 'Final Cleaned Orders', COUNT(*) FROM cleaned_orders
UNION ALL
SELECT 'Cleaned Refunds', COUNT(*) FROM cleaned_refunds
UNION ALL
SELECT 'Cleaned Cancellations', COUNT(*) FROM cleaned_cancellations
UNION ALL
SELECT 'Cleaned Assignments', COUNT(*) FROM cleaned_assignments;

-- =============================================================================
-- STEP 10: DUPLICATE TRACKING TABLE
-- =============================================================================
-- Record all removed duplicates for audit trail

CREATE OR REPLACE TABLE removed_duplicates AS
SELECT 
    order_id,
    customer_id,
    store_id,
    city_clean as city,
    created_at_ist,
    source_system,
    status,
    gmv,
    is_test,
    dedup_rank,
    duplicate_count,
    'duplicate_order_id' as removal_reason
FROM vw_orders_with_dedup_rank
WHERE duplicate_count > 1 AND dedup_rank > 1;

-- =============================================================================
-- EXECUTE VALIDATION AND SUMMARY
-- =============================================================================

SELECT '=== CLEANING VALIDATION ===' as section;
SELECT * FROM vw_cleaning_validation;

SELECT '=== CLEANING SUMMARY ===' as section;
SELECT * FROM vw_cleaning_summary;

SELECT '=== REMOVED DUPLICATES SAMPLE ===' as section;
SELECT order_id, source_system, city, dedup_rank, duplicate_count 
FROM removed_duplicates 
LIMIT 10;
