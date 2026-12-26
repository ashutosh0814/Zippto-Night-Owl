# Zippto Night Owl - Data Dictionary

**Version:** 1.0  
**Last Updated:** December 23, 2026  
**Database:** DuckDB (data/processed/zippto.duckdb)

---

## Table of Contents

1. [Orders](#orders)
2. [Customers](#customers)
3. [Stores](#stores)
4. [Riders](#riders)
5. [Experiment Assignment](#experiment-assignment)
6. [Cost Rider by Hour](#cost-rider-by-hour)
7. [Cost Sheet](#cost-sheet)

---

## Orders

**Source:** `data/raw/orders.csv`  
**Expected Rows:** 340,249  
**Primary Key:** `order_id`

Order transaction data for all deliveries on the Zippto platform.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `order_id` | VARCHAR | Unique order identifier | O0070731 | Primary key |
| `customer_id` | VARCHAR | Customer who placed the order | C035633 | Foreign key to customers |
| `store_id` | VARCHAR | Store that fulfilled the order | SGUR06 | Foreign key to stores |
| `rider_id` | VARCHAR | Rider who delivered the order | RGUR039 | Foreign key to riders |
| `city` | VARCHAR | City where order was placed | Bengaluru, Mumbai, Gurugram | May have inconsistent casing |
| `created_at` | TIMESTAMP | Order creation timestamp | 2026-08-24T13:17:47Z | ISO 8601 format or similar |
| `source_system` | VARCHAR | System that generated the order | app, legacy_pos | |
| `status` | VARCHAR | Order status | DELIVERED | Most orders are DELIVERED |
| `gmv` | DECIMAL(10,2) | Gross merchandise value (₹) | 675.72 | Total order value before discounts |
| `discount` | DECIMAL(10,2) | Discount applied (₹) | 0.0 | |
| `delivery_fee` | DECIMAL(10,2) | Delivery fee charged (₹) | 15.0 | |
| `promo_code` | VARCHAR | Promotional code used | NULL | Usually NULL |
| `promised_minutes` | INTEGER | Promised delivery time (minutes) | 10 | |
| `delivered_minutes` | DECIMAL(10,2) | Actual delivery time (minutes) | 13.0 | May be NULL if not delivered |
| `is_test` | BOOLEAN | Test order flag | False | Filter out test orders if True |

---

## Customers

**Source:** `data/raw/customers.csv`  
**Expected Rows:** 42,000  
**Primary Key:** `customer_id`

Customer master data.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `customer_id` | VARCHAR | Unique customer identifier | C000000 | Primary key |
| `city` | VARCHAR | Customer's primary city | Bengaluru | |
| `signup_date` | DATE | Date customer signed up | 2026-04-28 | |

---

## Stores

**Source:** `data/raw/stores.csv`  
**Expected Rows:** 28  
**Primary Key:** `store_id`

Store/restaurant information.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `store_id` | VARCHAR | Unique store identifier | SBEN00 | Primary key |
| `city` | VARCHAR | City where store is located | Bengaluru | |
| `night_enabled` | BOOLEAN | Whether store has night service | True/False | Critical for Night Owl analysis |

---

## Riders

**Source:** `data/raw/riders.csv`  
**Expected Rows:** 240  
**Primary Key:** `rider_id`

Rider/delivery driver information.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `rider_id` | VARCHAR | Unique rider identifier | RBEN000 | Primary key |
| `city` | VARCHAR | City where rider operates | Bengaluru | |

---

## Experiment Assignment

**Source:** `data/raw/experiment_assignment.csv`  
**Expected Rows:** 42,000  
**Primary Key:** `customer_id`

A/B test experiment assignment for Night Owl service.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `customer_id` | VARCHAR | Customer in experiment | C000000 | Primary key, foreign key to customers |
| `experiment_group` | VARCHAR | Experiment group assignment | control, free_delivery | |
| `assigned_at` | DATE | Date assigned to experiment | 2026-09-28 | |

**Experiment Groups:**
- `control`: Control group (no treatment)
- `free_delivery`: Treatment group (free delivery promotion for night orders)

---

## Cost Rider by Hour

**Source:** `data/raw/cost_rider_by_hour.csv`  
**Expected Rows:** 24  
**Primary Key:** `hour`

Hourly rider cost structure.

| Column Name | Data Type | Description | Example | Notes |
|-------------|-----------|-------------|---------|-------|
| `hour` | INTEGER | Hour of day (0-23) | 0 | Primary key |
| `rider_cost_per_order` | DECIMAL(10,2) | Cost per delivery (₹) | 58.0 | Higher during night hours (0-3, 22-23) |

**Cost Structure:**
- Night hours (0-3): ₹58 per order
- Evening peak (22-23): ₹42 per order  
- Early morning (4-5): ₹42 per order
- Standard hours (6-21): ₹34 per order

---

## Cost Sheet

**Source:** `data/raw/cost_sheet.json`  
**Expected Rows:** 4+ parameters

Business cost and revenue parameters.

| Parameter Name | Value | Description |
|----------------|-------|-------------|
| `gross_margin_on_goods` | 0.22 | 22% commission on (GMV - discount) |
| `packaging_cost_per_order` | 7.0 | ₹7 packaging cost per order |
| `night_store_cost_per_store_per_night_inr` | 2300.0 | ₹2,300 cost per night-enabled store per night |

**Revenue Formula:**
```
Net Revenue = 0.22 × (GMV - discount) + delivery_fee
```

**Night Store Cost:**
- Applies to stores with `night_enabled = True`
- Charged for every night (00:00-04:00 IST) since launch
- Spread over all orders from that store during night hours

---

## Data Relationships

```
orders
├── customer_id → customers.customer_id
├── store_id → stores.store_id
└── rider_id → riders.rider_id

experiment_assignment
└── customer_id → customers.customer_id
```

---

## Data Quality Notes

1. **City Name Inconsistency**: City names may have inconsistent casing (e.g., "mumbai", "Mumbai", "bengaluru ", "Bengaluru")
2. **Timestamp Formats**: `created_at` may have mixed formats (ISO 8601 vs. space-separated)
3. **Missing Values**: Some `delivered_minutes` values may be NULL
4. **Test Orders**: Filter out orders where `is_test = True` for analysis

---

## Usage Examples

### Calculate Net Revenue per Order
```sql
SELECT 
    order_id,
    0.22 * (gmv - discount) + delivery_fee as net_revenue
FROM orders;
```

### Identify Night Orders
```sql
SELECT 
    order_id,
    EXTRACT(HOUR FROM created_at) as order_hour,
    CASE 
        WHEN EXTRACT(HOUR FROM created_at) BETWEEN 0 AND 3 THEN 'night'
        ELSE 'day'
    END as period
FROM orders;
```

### Join with Cost Data
```sql
SELECT 
    o.*,
    c.rider_cost_per_order
FROM orders o
LEFT JOIN cost_rider_by_hour c 
    ON EXTRACT(HOUR FROM o.created_at) = c.hour;
```
