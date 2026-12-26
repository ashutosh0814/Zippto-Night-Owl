-- =============================================================================
-- Zippto Night Owl - Data Quality Investigation
-- =============================================================================
-- Purpose: Comprehensive data quality audit of raw orders data
-- Primary Source: orders table
-- =============================================================================

-- =============================================================================
-- 1. DUPLICATE ANALYSIS
-- =============================================================================

-- 1.1 Count total duplicate order IDs
CREATE OR REPLACE VIEW vw_duplicate_order_ids AS
SELECT 
    order_id,
    COUNT(*) as occurrence_count
FROM orders
GROUP BY order_id
HAVING COUNT(*) > 1
ORDER BY occurrence_count DESC, order_id;

-- 1.2 Identify exact duplicate rows (all columns match)
CREATE OR REPLACE VIEW vw_exact_duplicates AS
WITH ordered_rows AS (
    SELECT 
        *,
        ROW_NUMBER() OVER (
            PARTITION BY 
                order_id, customer_id, store_id, rider_id, city,
                created_at, source_system, status, gmv, discount,
                delivery_fee, promo_code, promised_minutes, 
                delivered_minutes, is_test
            ORDER BY order_id
        ) as row_num
    FROM orders
)
SELECT *
FROM ordered_rows
WHERE row_num > 1;

-- 1.3 Analyze duplicate pairs to understand differences
CREATE OR REPLACE VIEW vw_duplicate_analysis AS
WITH duplicate_pairs AS (
    SELECT 
        o1.order_id,
        o1.source_system as source_system_1,
        o2.source_system as source_system_2,
        o1.created_at as created_at_1,
        o2.created_at as created_at_2,
        o1.city as city_1,
        o2.city as city_2,
        o1.gmv as gmv_1,
        o2.gmv as gmv_2,
        o1.delivery_fee as delivery_fee_1,
        o2.delivery_fee as delivery_fee_2,
        o1.status as status_1,
        o2.status as status_2,
        -- Check if business fields match
        CASE WHEN o1.gmv = o2.gmv THEN 1 ELSE 0 END as gmv_match,
        CASE WHEN o1.delivery_fee = o2.delivery_fee THEN 1 ELSE 0 END as fee_match,
        CASE WHEN o1.status = o2.status THEN 1 ELSE 0 END as status_match
    FROM orders o1
    INNER JOIN orders o2 
        ON o1.order_id = o2.order_id 
        AND o1.ROWID < o2.ROWID  -- Avoid comparing same row to itself
)
SELECT 
    order_id,
    source_system_1,
    source_system_2,
    city_1,
    city_2,
    gmv_match,
    fee_match,
    status_match,
    CASE 
        WHEN source_system_1 != source_system_2 THEN 'source_system_mismatch'
        WHEN city_1 != city_2 THEN 'city_spelling_mismatch'
        WHEN created_at_1 != created_at_2 THEN 'timestamp_mismatch'
        ELSE 'exact_duplicate'
    END as mismatch_type
FROM duplicate_pairs;

-- =============================================================================
-- 2. TIMESTAMP ANALYSIS
-- =============================================================================

-- 2.1 Identify UTC timestamps (ending in Z)
CREATE OR REPLACE VIEW vw_utc_timestamps AS
SELECT 
    order_id,
    source_system,
    created_at,
    CASE 
        WHEN created_at::VARCHAR LIKE '%Z' THEN 'UTC'
        ELSE 'NAIVE'
    END as timestamp_type
FROM orders
WHERE source_system = 'legacy_pos';

-- 2.2 Count timestamp types by source system
CREATE OR REPLACE VIEW vw_timestamp_summary AS
SELECT 
    source_system,
    COUNT(*) as total_rows,
    SUM(CASE WHEN created_at::VARCHAR LIKE '%Z' THEN 1 ELSE 0 END) as utc_timestamps,
    SUM(CASE WHEN created_at::VARCHAR NOT LIKE '%Z' THEN 1 ELSE 0 END) as naive_timestamps
FROM orders
GROUP BY source_system;

-- =============================================================================
-- 3. CITY STANDARDIZATION ANALYSIS
-- =============================================================================

-- 3.1 Find all unique city variations
CREATE OR REPLACE VIEW vw_city_variants AS
SELECT 
    city as raw_city,
    LOWER(TRIM(city)) as normalized_city,
    COUNT(*) as order_count
FROM orders
GROUP BY city
ORDER BY COUNT(*) DESC;

-- 3.2 Compare order cities with store cities
CREATE OR REPLACE VIEW vw_city_store_comparison AS
SELECT 
    o.order_id,
    o.city as order_city,
    s.city as store_city,
    o.store_id,
    CASE 
        WHEN LOWER(TRIM(o.city)) = LOWER(TRIM(s.city)) THEN 'MATCH'
        ELSE 'MISMATCH'
    END as city_match_status
FROM orders o
LEFT JOIN stores s ON o.store_id = s.store_id
WHERE o.city IS NOT NULL AND s.city IS NOT NULL;

-- =============================================================================
-- 4. TEST ORDERS ANALYSIS
-- =============================================================================

-- 4.1 Count test orders
CREATE OR REPLACE VIEW vw_test_orders AS
SELECT 
    is_test,
    status,
    COUNT(*) as order_count,
    COUNT(DISTINCT order_id) as unique_order_ids
FROM orders
GROUP BY is_test, status
ORDER BY is_test DESC, status;

-- =============================================================================
-- 5. REFUND ANALYSIS
-- =============================================================================

-- 5.1 Identify refund records
CREATE OR REPLACE VIEW vw_refund_records AS
SELECT 
    order_id,
    status,
    gmv,
    CASE 
        WHEN order_id LIKE '%-R' THEN SUBSTRING(order_id, 1, LENGTH(order_id) - 2)
        ELSE NULL
    END as original_order_id,
    source_system,
    created_at
FROM orders
WHERE status = 'REFUNDED' OR order_id LIKE '%-R';

-- 5.2 Check refund linkage to original orders
CREATE OR REPLACE VIEW vw_refund_linkage AS
WITH refunds AS (
    SELECT 
        order_id as refund_id,
        SUBSTRING(order_id, 1, LENGTH(order_id) - 2) as original_order_id,
        gmv as refund_gmv,
        status as refund_status
    FROM orders
    WHERE order_id LIKE '%-R'
),
originals AS (
    SELECT 
        order_id,
        gmv as original_gmv,
        status as original_status
    FROM orders
    WHERE order_id NOT LIKE '%-R'
)
SELECT 
    r.refund_id,
    r.original_order_id,
    r.refund_gmv,
    r.refund_status,
    o.original_gmv,
    o.original_status,
    CASE 
        WHEN o.order_id IS NULL THEN 'NO_ORIGINAL_FOUND'
        WHEN o.original_status != 'DELIVERED' THEN 'ORIGINAL_NOT_DELIVERED'
        ELSE 'VALID_REFUND'
    END as linkage_status
FROM refunds r
LEFT JOIN originals o ON r.original_order_id = o.order_id;

-- 5.3 Count duplicate refunds
CREATE OR REPLACE VIEW vw_duplicate_refunds AS
SELECT 
    order_id,
    COUNT(*) as occurrence_count
FROM orders
WHERE order_id LIKE '%-R'
GROUP BY order_id
HAVING COUNT(*) > 1;

-- =============================================================================
-- 6. STATUS DISTRIBUTION
-- =============================================================================

-- 6.1 Overall status breakdown
CREATE OR REPLACE VIEW vw_status_distribution AS
SELECT 
    status,
    COUNT(*) as total_rows,
    COUNT(DISTINCT order_id) as unique_order_ids,
    SUM(CASE WHEN is_test = TRUE THEN 1 ELSE 0 END) as test_orders,
    SUM(CASE WHEN order_id LIKE '%-R' THEN 1 ELSE 0 END) as refund_rows
FROM orders
GROUP BY status
ORDER BY COUNT(*) DESC;

-- =============================================================================
-- 7. COMPREHENSIVE DATA QUALITY AUDIT
-- =============================================================================

CREATE OR REPLACE VIEW vw_data_quality_audit AS
SELECT 
    'Total Raw Records' as metric,
    COUNT(*)::VARCHAR as count,
    'Baseline' as category
FROM orders

UNION ALL

SELECT 
    'Unique Order IDs',
    COUNT(DISTINCT order_id)::VARCHAR,
    'Baseline'
FROM orders

UNION ALL

SELECT 
    'Duplicate Order IDs',
    COUNT(DISTINCT order_id)::VARCHAR,
    'Duplicates'
FROM orders
GROUP BY order_id
HAVING COUNT(*) > 1

UNION ALL

SELECT 
    'Exact Duplicate Rows',
    COUNT(*)::VARCHAR,
    'Duplicates'
FROM vw_exact_duplicates

UNION ALL

SELECT 
    'UTC Timestamp Rows',
    SUM(utc_timestamps)::VARCHAR,
    'Timestamps'
FROM vw_timestamp_summary

UNION ALL

SELECT 
    'Unique City Variations',
    COUNT(DISTINCT city)::VARCHAR,
    'City'
FROM orders

UNION ALL

SELECT 
    'Test Orders (is_test=TRUE)',
    COUNT(*)::VARCHAR,
    'Test Data'
FROM orders
WHERE is_test = TRUE

UNION ALL

SELECT 
    'Test Orders Delivered',
    COUNT(*)::VARCHAR,
    'Test Data'
FROM orders
WHERE is_test = TRUE AND status = 'DELIVERED'

UNION ALL

SELECT 
    'Refund Records (status=REFUNDED)',
    COUNT(*)::VARCHAR,
    'Refunds'
FROM orders
WHERE status = 'REFUNDED'

UNION ALL

SELECT 
    'Refund Records (-R suffix)',
    COUNT(*)::VARCHAR,
    'Refunds'
FROM orders
WHERE order_id LIKE '%-R'

UNION ALL

SELECT 
    'Duplicate Refund IDs',
    COUNT(*)::VARCHAR,
    'Refunds'
FROM vw_duplicate_refunds

UNION ALL

SELECT 
    'Cancelled Orders',
    COUNT(*)::VARCHAR,
    'Status'
FROM orders
WHERE status = 'CANCELLED'

UNION ALL

SELECT 
    'Delivered Orders',
    COUNT(*)::VARCHAR,
    'Status'
FROM orders
WHERE status = 'DELIVERED';

-- =============================================================================
-- EXECUTE AUDIT QUERIES
-- =============================================================================

-- Display duplicate summary
SELECT '=== DUPLICATE ORDER IDS ===' as section;
SELECT COUNT(*) as duplicate_order_id_count FROM vw_duplicate_order_ids;
SELECT * FROM vw_duplicate_order_ids LIMIT 10;

-- Display exact duplicate count
SELECT '=== EXACT DUPLICATES ===' as section;
SELECT COUNT(*) as exact_duplicate_count FROM vw_exact_duplicates;

-- Display timestamp summary
SELECT '=== TIMESTAMP ANALYSIS ===' as section;
SELECT * FROM vw_timestamp_summary;

-- Display city variants
SELECT '=== CITY VARIANTS ===' as section;
SELECT * FROM vw_city_variants;

-- Display test orders
SELECT '=== TEST ORDERS ===' as section;
SELECT * FROM vw_test_orders;

-- Display refund summary
SELECT '=== REFUND RECORDS ===' as section;
SELECT 
    COUNT(*) as total_refund_rows,
    COUNT(DISTINCT order_id) as unique_refund_ids
FROM vw_refund_records;

-- Display status distribution
SELECT '=== STATUS DISTRIBUTION ===' as section;
SELECT * FROM vw_status_distribution;

-- Display comprehensive audit
SELECT '=== COMPREHENSIVE AUDIT ===' as section;
SELECT * FROM vw_data_quality_audit ORDER BY category, metric;
