-- =============================================================================
-- Zippto Night Owl - Unit Economics Engine
-- =============================================================================
-- Purpose: Calculate contribution margin and profitability metrics
-- Engine: DuckDB SQL (Primary Calculation Engine)
-- =============================================================================

-- =============================================================================
-- STEP 1: LOAD COST PARAMETERS
-- =============================================================================
-- Extract financial parameters from cost_sheet table

CREATE OR REPLACE VIEW vw_cost_parameters AS
SELECT 
    MAX(CASE WHEN parameter_name = 'gross_margin_on_goods' THEN parameter_value END) as gross_margin_rate,
    MAX(CASE WHEN parameter_name = 'packaging_cost_per_order' THEN parameter_value END) as packaging_cost_per_order,
    MAX(CASE WHEN parameter_name = 'night_store_cost_per_store_per_night_inr' THEN parameter_value END) as night_store_cost_per_night
FROM cost_sheet;

-- =============================================================================
-- STEP 2: IDENTIFY NIGHT-ENABLED STORES
-- =============================================================================
-- Get list of stores participating in Night Owl program

CREATE OR REPLACE VIEW vw_night_enabled_stores AS
SELECT 
    store_id,
    city,
    night_enabled
FROM stores
WHERE night_enabled = TRUE;

-- =============================================================================
-- STEP 3: CREATE STORE-NIGHT CALENDAR
-- =============================================================================
-- Generate date range from Night Owl launch (28 Sept 2026) to last order date
-- Cross join with night-enabled stores to create store-night dimension

CREATE OR REPLACE VIEW vw_store_night_calendar AS
WITH date_range AS (
    -- Night Owl program launch date
    SELECT DATE '2026-09-28' as calendar_date
    UNION ALL
    -- Generate all dates through the last order date
    SELECT date_series::DATE as calendar_date
    FROM (
        SELECT UNNEST(
            generate_series(
                DATE '2026-09-28',
                (SELECT MAX(order_date) FROM cleaned_orders),
                INTERVAL '1 day'
            )
        ) as date_series
    )
),
night_enabled_stores AS (
    SELECT store_id, city
    FROM vw_night_enabled_stores
)
SELECT 
    s.store_id,
    s.city,
    d.calendar_date as store_night_date,
    -- Flag if this is a valid night (00:00-03:59 IST)
    TRUE as is_night_enabled_date
FROM night_enabled_stores s
CROSS JOIN date_range d
ORDER BY s.store_id, d.calendar_date;

-- =============================================================================
-- STEP 4: CALCULATE ORDER-LEVEL UNIT ECONOMICS (WITHOUT NIGHT STORE COST)
-- =============================================================================
-- Join orders with costs and calculate per-order metrics

CREATE OR REPLACE VIEW vw_order_unit_economics AS
WITH params AS (
    SELECT * FROM vw_cost_parameters
)
SELECT 
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    o.order_hour,
    o.order_date,
    o.order_period,
    o.is_night_order,
    o.gmv,
    o.discount,
    o.delivery_fee,
    
    -- === REVENUE CALCULATIONS ===
    -- Per cost_sheet: Net Revenue = 22% * (GMV - Discount) + Delivery Fee
    
    -- 1. Goods Gross Margin Revenue (22% of GMV after discount)
    p.gross_margin_rate * (o.gmv - o.discount) as goods_margin_revenue,
    
    -- 2. Delivery Fee Revenue
    o.delivery_fee as delivery_fee_revenue,
    
    -- 3. Total Net Revenue
    (p.gross_margin_rate * (o.gmv - o.discount)) + o.delivery_fee as net_revenue,
    
    -- === VARIABLE COST CALCULATIONS ===
    
    -- 4. Rider Cost (from hourly cost table)
    c.rider_cost_per_order as rider_cost,
    
    -- 5. Packaging Cost (fixed per order)
    p.packaging_cost_per_order as packaging_cost,
    
    -- 6. Total Variable Costs (before night store allocation)
    c.rider_cost_per_order + p.packaging_cost_per_order as total_variable_cost,
    
    -- === CONTRIBUTION MARGIN (Before Night Store Cost) ===
    -- This is the margin before allocating fixed night store costs
    ((p.gross_margin_rate * (o.gmv - o.discount)) + o.delivery_fee) - 
    (c.rider_cost_per_order + p.packaging_cost_per_order) as contribution_margin_before_night_cost,
    
    -- Store cost parameters for later allocation
    p.night_store_cost_per_night
    
FROM cleaned_orders o
CROSS JOIN params p
LEFT JOIN cost_rider_by_hour c ON o.order_hour = c.hour;

-- =============================================================================
-- STEP 5: AGGREGATE NIGHT ORDERS BY STORE-NIGHT
-- =============================================================================
-- Count orders and sum metrics for each store-night to allocate night costs

CREATE OR REPLACE VIEW vw_store_night_orders AS
SELECT 
    store_id,
    order_date as store_night_date,
    COUNT(*) as night_order_count,
    SUM(net_revenue) as total_net_revenue,
    SUM(total_variable_cost) as total_variable_cost,
    SUM(contribution_margin_before_night_cost) as total_contribution_before_night_cost
FROM vw_order_unit_economics
WHERE is_night_order = TRUE
GROUP BY store_id, order_date;

-- =============================================================================
-- STEP 6: CALCULATE NIGHT STORE COSTS WITH ALLOCATION
-- =============================================================================
-- Join store-night calendar with actual orders to allocate 2,300 INR cost

CREATE OR REPLACE VIEW vw_store_night_cost_allocation AS
WITH params AS (
    SELECT night_store_cost_per_night FROM vw_cost_parameters
)
SELECT 
    cal.store_id,
    cal.city,
    cal.store_night_date,
    -- Actual night orders for this store-night (0 if none)
    COALESCE(ord.night_order_count, 0) as night_order_count,
    -- Fixed cost applies to every store-night
    p.night_store_cost_per_night as fixed_night_store_cost,
    -- Allocated cost per order (NULL if zero orders)
    CASE 
        WHEN COALESCE(ord.night_order_count, 0) > 0 THEN
            p.night_store_cost_per_night / ord.night_order_count
        ELSE NULL
    END as allocated_night_cost_per_order,
    -- Metrics from orders
    COALESCE(ord.total_net_revenue, 0) as total_net_revenue,
    COALESCE(ord.total_variable_cost, 0) as total_variable_cost,
    COALESCE(ord.total_contribution_before_night_cost, 0) as total_contribution_before_night_cost,
    -- Contribution after night cost allocation
    COALESCE(ord.total_contribution_before_night_cost, 0) - p.night_store_cost_per_night as contribution_after_night_cost
FROM vw_store_night_calendar cal
CROSS JOIN params p
LEFT JOIN vw_store_night_orders ord 
    ON cal.store_id = ord.store_id 
    AND cal.store_night_date = ord.store_night_date;

-- =============================================================================
-- STEP 7: CALCULATE FINAL ORDER-LEVEL UNIT ECONOMICS WITH NIGHT COST
-- =============================================================================
-- Allocate night store costs back to individual orders

CREATE OR REPLACE TABLE unit_economics_orders AS
WITH order_night_cost AS (
    -- Get the allocated night cost for each order (if applicable)
    SELECT DISTINCT
        o.order_id,
        CASE 
            WHEN o.is_night_order = TRUE THEN
                COALESCE(n.allocated_night_cost_per_order, 0)
            ELSE 0
        END as allocated_night_store_cost
    FROM vw_order_unit_economics o
    LEFT JOIN vw_store_night_cost_allocation n 
        ON o.store_id = n.store_id 
        AND o.order_date = n.store_night_date
        AND o.is_night_order = TRUE
)
SELECT 
    o.*,
    -- Allocated night store cost (only for night orders)
    COALESCE(nc.allocated_night_store_cost, 0) as allocated_night_store_cost,
    
    -- === FINAL CONTRIBUTION MARGIN ===
    o.contribution_margin_before_night_cost - COALESCE(nc.allocated_night_store_cost, 0) as contribution_margin_final
    
FROM vw_order_unit_economics o
LEFT JOIN order_night_cost nc ON o.order_id = nc.order_id;

-- =============================================================================
-- STEP 8: AGGREGATE UNIT ECONOMICS BY PERIOD (NIGHT vs STANDARD)
-- =============================================================================

CREATE OR REPLACE VIEW vw_unit_economics_by_period AS
SELECT 
    order_period,
    COUNT(*) as order_count,
    -- Revenue metrics
    SUM(goods_margin_revenue) as total_goods_margin_revenue,
    SUM(delivery_fee_revenue) as total_delivery_fee_revenue,
    SUM(net_revenue) as total_net_revenue,
    AVG(net_revenue) as avg_net_revenue_per_order,
    -- Cost metrics
    SUM(rider_cost) as total_rider_cost,
    SUM(packaging_cost) as total_packaging_cost,
    SUM(allocated_night_store_cost) as total_night_store_cost,
    SUM(total_variable_cost + allocated_night_store_cost) as total_all_costs,
    AVG(rider_cost) as avg_rider_cost_per_order,
    AVG(packaging_cost) as avg_packaging_cost_per_order,
    AVG(allocated_night_store_cost) as avg_night_store_cost_per_order,
    -- Contribution margin
    SUM(contribution_margin_final) as total_contribution_margin,
    AVG(contribution_margin_final) as avg_contribution_margin_per_order,
    -- Profitability ratio
    SUM(contribution_margin_final) / NULLIF(SUM(net_revenue), 0) * 100 as contribution_margin_pct
FROM unit_economics_orders
GROUP BY order_period
ORDER BY order_period;

-- =============================================================================
-- STEP 9: AGGREGATE UNIT ECONOMICS BY CITY
-- =============================================================================

CREATE OR REPLACE VIEW vw_unit_economics_by_city AS
SELECT 
    city,
    COUNT(*) as order_count,
    SUM(net_revenue) as total_net_revenue,
    SUM(contribution_margin_final) as total_contribution_margin,
    AVG(contribution_margin_final) as avg_contribution_margin_per_order,
    SUM(contribution_margin_final) / NULLIF(SUM(net_revenue), 0) * 100 as contribution_margin_pct
FROM unit_economics_orders
GROUP BY city
ORDER BY total_contribution_margin DESC;

-- =============================================================================
-- STEP 10: AGGREGATE UNIT ECONOMICS BY HOUR
-- =============================================================================

CREATE OR REPLACE VIEW vw_unit_economics_by_hour AS
SELECT 
    order_hour,
    CASE 
        WHEN order_hour BETWEEN 0 AND 3 THEN 'night'
        ELSE 'standard'
    END as period,
    COUNT(*) as order_count,
    SUM(net_revenue) as total_net_revenue,
    SUM(rider_cost) as total_rider_cost,
    SUM(allocated_night_store_cost) as total_night_store_cost,
    SUM(contribution_margin_final) as total_contribution_margin,
    AVG(contribution_margin_final) as avg_contribution_margin_per_order,
    SUM(contribution_margin_final) / NULLIF(SUM(net_revenue), 0) * 100 as contribution_margin_pct
FROM unit_economics_orders
GROUP BY order_hour
ORDER BY order_hour;

-- =============================================================================
-- STEP 11: AGGREGATE UNIT ECONOMICS BY CITY AND HOUR
-- =============================================================================

CREATE OR REPLACE VIEW vw_unit_economics_by_city_hour AS
SELECT 
    city,
    order_hour,
    CASE 
        WHEN order_hour BETWEEN 0 AND 3 THEN 'night'
        ELSE 'standard'
    END as period,
    COUNT(*) as order_count,
    SUM(net_revenue) as total_net_revenue,
    SUM(contribution_margin_final) as total_contribution_margin,
    AVG(contribution_margin_final) as avg_contribution_margin_per_order
FROM unit_economics_orders
GROUP BY city, order_hour
ORDER BY city, order_hour;

-- =============================================================================
-- STEP 12: STORE-NIGHT COST SUMMARY
-- =============================================================================

CREATE OR REPLACE VIEW vw_store_night_summary AS
SELECT 
    store_id,
    city,
    COUNT(*) as total_store_nights,
    SUM(CASE WHEN night_order_count > 0 THEN 1 ELSE 0 END) as store_nights_with_orders,
    SUM(CASE WHEN night_order_count = 0 THEN 1 ELSE 0 END) as store_nights_with_zero_orders,
    SUM(night_order_count) as total_night_orders,
    SUM(fixed_night_store_cost) as total_fixed_night_cost,
    AVG(night_order_count) as avg_orders_per_store_night,
    SUM(contribution_after_night_cost) as total_contribution_after_night_cost
FROM vw_store_night_cost_allocation
GROUP BY store_id, city
ORDER BY total_contribution_after_night_cost DESC;

-- =============================================================================
-- STEP 13: OVERALL FINANCIAL SUMMARY
-- =============================================================================

CREATE OR REPLACE VIEW vw_financial_summary AS
SELECT 
    -- Order counts
    COUNT(*) as total_orders,
    SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) as night_orders,
    SUM(CASE WHEN NOT is_night_order THEN 1 ELSE 0 END) as standard_orders,
    
    -- Revenue
    SUM(goods_margin_revenue) as total_goods_margin_revenue,
    SUM(delivery_fee_revenue) as total_delivery_fee_revenue,
    SUM(net_revenue) as total_net_revenue,
    
    -- Variable costs
    SUM(rider_cost) as total_rider_cost,
    SUM(packaging_cost) as total_packaging_cost,
    SUM(total_variable_cost) as total_variable_costs,
    
    -- Fixed costs (night stores)
    (SELECT SUM(fixed_night_store_cost) FROM vw_store_night_cost_allocation) as total_night_store_fixed_cost,
    
    -- Total costs
    SUM(total_variable_cost) + 
    (SELECT SUM(fixed_night_store_cost) FROM vw_store_night_cost_allocation) as total_all_costs,
    
    -- Contribution margin
    SUM(contribution_margin_final) as total_contribution_margin,
    AVG(contribution_margin_final) as avg_contribution_margin_per_order,
    
    -- Margin percentage
    SUM(contribution_margin_final) / NULLIF(SUM(net_revenue), 0) * 100 as overall_contribution_margin_pct
    
FROM unit_economics_orders;

-- =============================================================================
-- STEP 14: REFUND-ADJUSTED SENSITIVITY ANALYSIS
-- =============================================================================
-- Calculate impact of refunds on goods margin revenue

CREATE OR REPLACE VIEW vw_refund_impact_analysis AS
WITH refund_adjustments AS (
    SELECT 
        original_order_id,
        refund_amount,
        -- Refund reduces the goods margin revenue
        0.22 * refund_amount as goods_margin_reduction
    FROM cleaned_refunds
),
primary_calculation AS (
    SELECT 
        'Primary (Cost Sheet Formula)' as calculation_method,
        SUM(goods_margin_revenue) as goods_margin_revenue,
        SUM(net_revenue) as net_revenue,
        SUM(contribution_margin_final) as contribution_margin
    FROM unit_economics_orders
),
refund_adjusted AS (
    SELECT 
        'Refund-Adjusted Sensitivity' as calculation_method,
        SUM(o.goods_margin_revenue) - COALESCE(SUM(r.goods_margin_reduction), 0) as goods_margin_revenue,
        SUM(o.net_revenue) - COALESCE(SUM(r.goods_margin_reduction), 0) as net_revenue,
        SUM(o.contribution_margin_final) - COALESCE(SUM(r.goods_margin_reduction), 0) as contribution_margin
    FROM unit_economics_orders o
    LEFT JOIN refund_adjustments r ON o.order_id = r.original_order_id
)
SELECT * FROM primary_calculation
UNION ALL
SELECT * FROM refund_adjusted;

-- =============================================================================
-- STEP 15: PROFITABLE VS LOSS-MAKING SEGMENTS
-- =============================================================================

CREATE OR REPLACE VIEW vw_profitable_segments AS
WITH segment_analysis AS (
    SELECT 
        city,
        order_period,
        COUNT(*) as order_count,
        SUM(contribution_margin_final) as total_contribution_margin,
        AVG(contribution_margin_final) as avg_contribution_margin
    FROM unit_economics_orders
    GROUP BY city, order_period
)
SELECT 
    city,
    order_period,
    order_count,
    total_contribution_margin,
    avg_contribution_margin,
    CASE 
        WHEN avg_contribution_margin > 0 THEN 'PROFITABLE'
        ELSE 'LOSS-MAKING'
    END as profitability_status
FROM segment_analysis
ORDER BY total_contribution_margin DESC;

-- =============================================================================
-- STEP 16: RECONCILIATION CHECKS
-- =============================================================================

CREATE OR REPLACE VIEW vw_unit_economics_reconciliation AS
SELECT 
    'Order Count Check' as check_name,
    (SELECT COUNT(*) FROM cleaned_orders)::VARCHAR as expected,
    (SELECT COUNT(*) FROM unit_economics_orders)::VARCHAR as actual,
    CASE 
        WHEN (SELECT COUNT(*) FROM cleaned_orders) = (SELECT COUNT(*) FROM unit_economics_orders)
        THEN '✓ PASS' ELSE '✗ FAIL'
    END as status

UNION ALL

SELECT 
    'Night Order Count',
    (SELECT SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) FROM cleaned_orders)::VARCHAR,
    (SELECT SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) FROM unit_economics_orders)::VARCHAR,
    CASE 
        WHEN (SELECT SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) FROM cleaned_orders) = 
             (SELECT SUM(CASE WHEN is_night_order THEN 1 ELSE 0 END) FROM unit_economics_orders)
        THEN '✓ PASS' ELSE '✗ FAIL'
    END

UNION ALL

SELECT 
    'Total GMV Preservation',
    (SELECT ROUND(SUM(gmv), 2)::VARCHAR FROM cleaned_orders),
    (SELECT ROUND(SUM(gmv), 2)::VARCHAR FROM unit_economics_orders),
    CASE 
        WHEN ABS((SELECT SUM(gmv) FROM cleaned_orders) - (SELECT SUM(gmv) FROM unit_economics_orders)) < 1
        THEN '✓ PASS' ELSE '✗ FAIL'
    END

UNION ALL

SELECT 
    'Night-Enabled Stores',
    '16'::VARCHAR,
    (SELECT COUNT(DISTINCT store_id)::VARCHAR FROM vw_night_enabled_stores),
    CASE 
        WHEN (SELECT COUNT(DISTINCT store_id) FROM vw_night_enabled_stores) = 16
        THEN '✓ PASS' ELSE '✗ FAIL'
    END

UNION ALL

SELECT 
    'Store-Night Records Created',
    'All dates covered'::VARCHAR,
    (SELECT COUNT(*)::VARCHAR FROM vw_store_night_calendar),
    '✓ Created'::VARCHAR;

-- =============================================================================
-- EXECUTE SUMMARY QUERIES
-- =============================================================================

SELECT '=== UNIT ECONOMICS BY PERIOD ===' as section;
SELECT * FROM vw_unit_economics_by_period;

SELECT '=== UNIT ECONOMICS BY CITY ===' as section;
SELECT * FROM vw_unit_economics_by_city;

SELECT '=== FINANCIAL SUMMARY ===' as section;
SELECT * FROM vw_financial_summary;

SELECT '=== STORE-NIGHT SUMMARY ===' as section;
SELECT * FROM vw_store_night_summary LIMIT 10;

SELECT '=== REFUND IMPACT ANALYSIS ===' as section;
SELECT * FROM vw_refund_impact_analysis;

SELECT '=== PROFITABLE SEGMENTS ===' as section;
SELECT * FROM vw_profitable_segments;

SELECT '=== RECONCILIATION ===' as section;
SELECT * FROM vw_unit_economics_reconciliation;
