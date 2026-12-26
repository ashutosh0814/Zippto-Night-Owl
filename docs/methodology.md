# Zippto Night Owl - Analysis Methodology

**Project:** Zippto Night Owl Service Analysis  
**Version:** 1.0  
**Date:** December 23, 2026

---

## Project Overview

This document describes the analytical methodology for evaluating the Zippto Night Owl service - a late-night delivery offering tested through an A/B experiment.

### Business Context

Zippto is a food delivery platform operating in Bengaluru, Mumbai, and Gurugram. The Night Owl service aims to capture late-night demand (00:00-04:00 IST) by offering free delivery during these hours to a treatment group.

---

## Architecture Philosophy

### SQL-First Approach

**Core Principle:** SQL (via DuckDB) is the PRIMARY analytical engine.

#### Why SQL-First?

1. **Professional Best Practice**: Data analysts work primarily in SQL in production environments
2. **Performance**: DuckDB is optimized for analytical queries
3. **Transparency**: SQL logic is explicit and reviewable
4. **Portability**: SQL queries can be version-controlled and deployed
5. **Skill Demonstration**: Shows advanced SQL capabilities (CTEs, window functions, etc.)

#### Python's Role

Python serves as the **orchestration layer**:
- Loading data into DuckDB
- Executing SQL scripts
- Statistical analysis (scipy, statsmodels)
- Visualization (plotly)
- Dashboard creation (streamlit)
- Report generation

---

## Data Pipeline

### Stage 1: Data Loading

```
Raw CSV/JSON → DuckDB Tables → Validation
```

**Script:** `src/load_data.py`

1. **Table Creation**: Execute `sql/00_create_tables.sql`
2. **Data Import**: Load all CSV files maintaining original structure
3. **Cost Parameters**: Parse JSON and store in normalized table
4. **Validation**:
   - Verify row counts match expectations
   - Check primary key uniqueness
   - Validate foreign key relationships

### Stage 2: Data Cleaning (SQL)

**Script:** `sql/02_cleaning.sql`

- Standardize city names (lowercase, trim whitespace)
- Parse timestamps consistently
- Handle NULL values
- Filter test orders (`is_test = False`)
- Create derived fields (order_hour, day_of_week, is_night_order)

### Stage 3: Feature Engineering (SQL)

**Scripts:** 
- `sql/03_unit_economics.sql`
- `sql/04_business_questions.sql`

- Calculate revenue metrics
- Apply cost formulas
- Derive contribution margins
- Create analytical views

### Stage 4: Experiment Analysis

**Components:**
- SQL aggregations (`sql/05_experiment_metrics.sql`)
- Statistical tests (Python: `src/experiment_analysis.py`)
- Effect size calculations
- Power analysis

---

## Key Analytical Components

### 1. Unit Economics

**Goal:** Calculate profitability per order

**Formula:**
```
Net Revenue = 0.22 × (GMV - Discount) + Delivery Fee

Variable Costs = Packaging Cost + Rider Cost

Contribution Margin = Net Revenue - Variable Costs
```

**SQL Approach:**
- Use CTEs for intermediate calculations
- Join with cost tables
- Apply hourly rider costs based on order timestamp

### 2. Night Order Definition

**Night Hours:** 00:00 - 03:59 IST

**SQL Logic:**
```sql
CASE 
    WHEN EXTRACT(HOUR FROM created_at) BETWEEN 0 AND 3 THEN 'night'
    ELSE 'standard'
END as order_period
```

### 3. Night Store Cost Allocation

**Rule:** ₹2,300 per night-enabled store per night, allocated across night orders

**SQL Approach:**
```sql
WITH night_orders_per_store_per_night AS (
    SELECT 
        store_id,
        DATE(created_at) as order_date,
        COUNT(*) as night_order_count
    FROM orders
    WHERE EXTRACT(HOUR FROM created_at) BETWEEN 0 AND 3
    GROUP BY store_id, DATE(created_at)
)
SELECT 
    store_id,
    order_date,
    2300.0 / NULLIF(night_order_count, 0) as night_cost_per_order
FROM night_orders_per_store_per_night;
```

### 4. A/B Test Analysis

**Experimental Design:**
- **Control Group**: Standard delivery fees during night hours
- **Treatment Group**: Free delivery during night hours (00:00-03:59)
- **Assignment**: September 28, 2026
- **Sample Size**: 42,000 customers

**Primary Metrics:**
1. Night order volume (count)
2. Total order volume (count)
3. Total GMV (₹)
4. Contribution margin (₹)

**Statistical Tests:**
- **T-test**: For continuous metrics (GMV, order count per customer)
- **Chi-square**: For categorical metrics (conversion rate)
- **Significance Level**: α = 0.05
- **Effect Size**: Cohen's d

**SQL Aggregation:**
```sql
SELECT 
    ea.experiment_group,
    COUNT(DISTINCT ea.customer_id) as customers,
    COUNT(o.order_id) as total_orders,
    SUM(CASE WHEN EXTRACT(HOUR FROM o.created_at) BETWEEN 0 AND 3 
        THEN 1 ELSE 0 END) as night_orders,
    AVG(o.gmv) as avg_gmv
FROM experiment_assignment ea
LEFT JOIN orders o 
    ON ea.customer_id = o.customer_id 
    AND o.created_at >= ea.assigned_at
GROUP BY ea.experiment_group;
```

**Python Statistical Analysis:**
```python
from scipy import stats
from statsmodels.stats.power import TTestIndPower

# T-test
t_stat, p_value = stats.ttest_ind(treatment_data, control_data)

# Effect size
cohens_d = (treatment_mean - control_mean) / pooled_std

# Power analysis
power = TTestIndPower().solve_power(effect_size=cohens_d, 
                                     nobs1=len(treatment_data),
                                     alpha=0.05)
```

---

## Advanced SQL Techniques Used

### 1. Common Table Expressions (CTEs)
- Multi-stage calculations
- Improved readability
- Modular query structure

### 2. Window Functions
```sql
-- Rank stores by revenue
DENSE_RANK() OVER (ORDER BY total_revenue DESC) as revenue_rank

-- Running totals
SUM(revenue) OVER (ORDER BY order_date 
                   ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as cumulative_revenue

-- Customer cohort analysis
ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at) as order_sequence
```

### 3. Conditional Aggregation
```sql
SUM(CASE WHEN order_period = 'night' THEN gmv ELSE 0 END) as night_gmv,
SUM(CASE WHEN order_period = 'standard' THEN gmv ELSE 0 END) as standard_gmv
```

### 4. Joins
- **INNER JOIN**: For guaranteed matches
- **LEFT JOIN**: For preserving all base records
- **Self-joins**: For customer behavior analysis

### 5. Subqueries
- **Scalar subqueries**: In SELECT clause for lookups
- **Table subqueries**: In FROM clause for pre-aggregation
- **Correlated subqueries**: For row-by-row calculations

---

## Data Quality Checks

### Automated Validations

1. **Row Count Verification**
   - Orders: 340,249
   - Customers: 42,000
   - Stores: 28
   - Riders: 240
   - Experiment Assignment: 42,000
   - Cost Rider by Hour: 24

2. **Primary Key Uniqueness**
   - No duplicate IDs in any table

3. **Foreign Key Integrity**
   - All order customers exist in customers table
   - All order stores exist in stores table
   - All order riders exist in riders table

4. **Null Value Checks**
   - Critical fields (IDs, timestamps) have no nulls
   - Business fields documented where nulls expected

5. **Data Range Validation**
   - Dates within expected ranges
   - Numeric values non-negative where required
   - City values match expected set

---

## Output Deliverables

### 1. Data Quality Report
- Validation results
- Data profiling statistics
- Anomaly detection

### 2. Business Metrics Dashboard
- Interactive Streamlit dashboard
- Key KPIs
- Trend visualizations

### 3. Experiment Results Report
- Statistical test results
- Effect sizes and confidence intervals
- Recommendation summary

### 4. CFO Memo
- Executive summary
- Financial impact analysis
- Go/no-go recommendation

### 5. Technical Documentation
- Data dictionary
- SQL query catalog
- Reproducibility guide

---

## Reproducibility Standards

### Version Control
- All SQL scripts tracked in git
- Requirements.txt for Python dependencies
- Data dictionary versioned

### Parameterized Paths
- No hardcoded absolute paths
- Relative paths from project root
- Configurable via environment variables

### Logging
- Detailed execution logs
- Error messages with context
- Timing information

### Testing
- Unit tests for Python functions
- SQL query validation tests
- End-to-end pipeline tests

---

## Tools & Technologies

| Tool | Purpose | Why Selected |
|------|---------|--------------|
| **DuckDB** | Analytical database | Fast, embedded, SQL-based, no server required |
| **Python 3.12** | Orchestration | Industry standard for data pipelines |
| **Pandas** | Data manipulation | Integration with DuckDB |
| **SciPy** | Statistical tests | T-tests, chi-square tests |
| **Statsmodels** | Advanced stats | Power analysis, effect sizes |
| **Plotly** | Visualization | Interactive charts |
| **Streamlit** | Dashboard | Rapid dashboard development |
| **pytest** | Testing | Unit and integration tests |

---

## Best Practices Followed

1. ✓ **SQL-First**: Analytics logic in SQL, not Python
2. ✓ **Modular Design**: Separate scripts for each stage
3. ✓ **Documentation**: Inline comments and external docs
4. ✓ **Validation**: Automated checks at every stage
5. ✓ **Error Handling**: Graceful failures with meaningful messages
6. ✓ **Professional Naming**: Clear, consistent naming conventions
7. ✓ **Code Review Ready**: Well-structured, readable code

---

## Future Enhancements

- Incremental data loading for new data
- Automated alerting for data quality issues
- ML-based forecasting models
- Automated report generation and distribution
- API for real-time metrics querying

---

**Document Owner:** Data Analytics Team  
**Review Cycle:** Quarterly  
**Next Review:** March 2027
