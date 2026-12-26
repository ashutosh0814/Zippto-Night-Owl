-- =============================================================================
-- Zippto Night Owl Analysis - Table Definitions
-- =============================================================================
-- Purpose: Create raw tables for all source data files
-- Database: DuckDB
-- Author: Data Analytics Team
-- =============================================================================

-- Drop existing tables if they exist (for re-runs)
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS stores;
DROP TABLE IF EXISTS riders;
DROP TABLE IF EXISTS experiment_assignment;
DROP TABLE IF EXISTS cost_rider_by_hour;
DROP TABLE IF EXISTS cost_sheet;

-- =============================================================================
-- ORDERS TABLE
-- =============================================================================
-- Source: data/raw/orders.csv
-- Primary Key: order_id
-- Expected Rows: 340,249

CREATE TABLE orders (
    order_id VARCHAR,  -- Note: Contains duplicates in source data
    customer_id VARCHAR NOT NULL,
    store_id VARCHAR NOT NULL,
    rider_id VARCHAR NOT NULL,
    city VARCHAR,
    created_at TIMESTAMP NOT NULL,
    source_system VARCHAR,
    status VARCHAR,
    gmv DECIMAL(10,2),
    discount DECIMAL(10,2),
    delivery_fee DECIMAL(10,2),
    promo_code VARCHAR,
    promised_minutes INTEGER,
    delivered_minutes DECIMAL(10,2),
    is_test BOOLEAN
);

-- Note: order_id has duplicates in raw data, so we cannot enforce PRIMARY KEY constraint
-- This will be addressed in data cleaning phase

-- =============================================================================
-- CUSTOMERS TABLE
-- =============================================================================
-- Source: data/raw/customers.csv
-- Primary Key: customer_id
-- Expected Rows: 42,000

CREATE TABLE customers (
    customer_id VARCHAR PRIMARY KEY,
    city VARCHAR,
    signup_date DATE
);

-- =============================================================================
-- STORES TABLE
-- =============================================================================
-- Source: data/raw/stores.csv
-- Primary Key: store_id
-- Expected Rows: 28

CREATE TABLE stores (
    store_id VARCHAR PRIMARY KEY,
    city VARCHAR,
    night_enabled BOOLEAN
);

-- =============================================================================
-- RIDERS TABLE
-- =============================================================================
-- Source: data/raw/riders.csv
-- Primary Key: rider_id
-- Expected Rows: 240

CREATE TABLE riders (
    rider_id VARCHAR PRIMARY KEY,
    city VARCHAR
);

-- =============================================================================
-- EXPERIMENT_ASSIGNMENT TABLE
-- =============================================================================
-- Source: data/raw/experiment_assignment.csv
-- Primary Key: customer_id
-- Expected Rows: 42,000

CREATE TABLE experiment_assignment (
    customer_id VARCHAR PRIMARY KEY,
    experiment_group VARCHAR NOT NULL,
    assigned_at DATE NOT NULL
);

-- =============================================================================
-- COST_RIDER_BY_HOUR TABLE
-- =============================================================================
-- Source: data/raw/cost_rider_by_hour.csv
-- Primary Key: hour
-- Expected Rows: 24

CREATE TABLE cost_rider_by_hour (
    hour INTEGER PRIMARY KEY,
    rider_cost_per_order DECIMAL(10,2) NOT NULL
);

-- =============================================================================
-- COST_SHEET TABLE
-- =============================================================================
-- Source: data/raw/cost_sheet.json
-- Note: Loaded programmatically from JSON

CREATE TABLE cost_sheet (
    parameter_name VARCHAR PRIMARY KEY,
    parameter_value DECIMAL(10,2),
    notes VARCHAR
);

-- =============================================================================
-- DATA VALIDATION VIEWS
-- =============================================================================

-- View: Row count summary for all tables
CREATE OR REPLACE VIEW vw_row_counts AS
SELECT 'orders' as table_name, COUNT(*) as row_count FROM orders
UNION ALL
SELECT 'customers', COUNT(*) FROM customers
UNION ALL
SELECT 'stores', COUNT(*) FROM stores
UNION ALL
SELECT 'riders', COUNT(*) FROM riders
UNION ALL
SELECT 'experiment_assignment', COUNT(*) FROM experiment_assignment
UNION ALL
SELECT 'cost_rider_by_hour', COUNT(*) FROM cost_rider_by_hour
UNION ALL
SELECT 'cost_sheet', COUNT(*) FROM cost_sheet;

-- View: Expected vs actual row counts
CREATE OR REPLACE VIEW vw_data_validation AS
SELECT 
    table_name,
    expected_rows,
    actual_rows,
    CASE 
        WHEN expected_rows = actual_rows THEN '✓ PASS'
        ELSE '✗ FAIL'
    END as validation_status
FROM (
    SELECT 'orders' as table_name, 340249 as expected_rows, (SELECT COUNT(*) FROM orders) as actual_rows
    UNION ALL
    SELECT 'customers', 42000, (SELECT COUNT(*) FROM customers)
    UNION ALL
    SELECT 'stores', 28, (SELECT COUNT(*) FROM stores)
    UNION ALL
    SELECT 'riders', 240, (SELECT COUNT(*) FROM riders)
    UNION ALL
    SELECT 'experiment_assignment', 42000, (SELECT COUNT(*) FROM experiment_assignment)
    UNION ALL
    SELECT 'cost_rider_by_hour', 24, (SELECT COUNT(*) FROM cost_rider_by_hour)
) counts;
