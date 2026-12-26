# Zippto Night Owl Dashboard - Launch Guide

## 🚀 Quick Start

### Local Testing

```bash
# 1. Navigate to project directory
cd c:\Users\ashut\Downloads\AI-OPEN\zippto-night-owl

# 2. Activate virtual environment
.venv\Scripts\activate.ps1  # Windows PowerShell
# OR
.venv\Scripts\activate      # Windows CMD
# OR
source .venv/bin/activate   # Linux/Mac

# 3. Launch dashboard
streamlit run dashboard/app.py
```

Dashboard will open automatically in your browser at **http://localhost:8501**

### Stop Dashboard

Press `Ctrl+C` in the terminal

---

## ✅ Pre-Launch Checklist

### 1. Data Verification

Ensure all analytical tables exist:

```bash
python -c "
from src.run_sql import SQLRunner
runner = SQLRunner()

tables = [
    'unit_economics_orders',
    'cleaned_orders',
    'user_level_experiment',
    'weekly_experiment_metrics',
    'vw_experiment_outcomes'
]

for table in tables:
    result = runner.execute_query(f'SELECT COUNT(*) as cnt FROM {table}')
    print(f'✓ {table}: {result[\"cnt\"].iloc[0]:,} rows')
"
```

Expected output:
```
✓ unit_economics_orders: 316,981 rows
✓ cleaned_orders: 316,981 rows
✓ user_level_experiment: 42,000 rows
✓ weekly_experiment_metrics: 16 rows
✓ vw_experiment_outcomes: 2 rows
```

### 2. File Verification

Check required files exist:

```bash
# Windows PowerShell
Test-Path data/processed/zippto.duckdb
Test-Path data/outputs/experiment_statistical_results.csv
Test-Path dashboard/app.py
Test-Path dashboard/.streamlit/config.toml
```

All should return `True`.

### 3. Dependencies Check

```bash
python -c "
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
print('✓ All dashboard dependencies installed')
print(f'Streamlit version: {st.__version__}')
"
```

---

## 📊 Dashboard Sections Overview

### Section 1: Executive Overview
**Purpose:** High-level KPIs for executive decision-making

**Key Metrics:**
- Total orders: 173,555 (post-launch)
- GMV: ₹95M+
- Night vs Day comparison
- Contribution margins
- On-time delivery %

**Users:** C-suite, VPs, Directors

### Section 2: Unit Economics
**Purpose:** Detailed profitability analysis

**Key Visuals:**
- Revenue waterfall (GMV → Net Revenue)
- Cost breakdown pie chart
- City profitability bar chart
- City × Hour heatmap
- Loss-making segments table

**Users:** Finance, Strategy, Operations

### Section 3: Customer Behavior
**Purpose:** Understanding customer patterns

**Key Metrics:**
- Order frequency distribution
- Night vs day customer split
- Repeat purchase rates
- Customer segmentation

**Users:** Marketing, Product, CRM

### Section 4: Experiment Analysis
**Purpose:** A/B test results and statistical rigor

**Key Features:**
- Treatment vs control comparison
- Statistical significance table (11 metrics)
- Bootstrap confidence intervals
- Weekly novelty effect trends
- Lift visualization

**Users:** Data Science, Product, Executives

### Section 5: Data Quality
**Purpose:** Transparency on data cleaning and validation

**Key Info:**
- Raw → Cleaned pipeline
- Duplicates removed: 3,702
- UTC conversions: 102,224
- Validation status checks

**Users:** Data Engineering, Analytics, Auditors

---

## 🎨 Dashboard Features

### Interactive Filters (Sidebar)

All filters update all relevant sections:

1. **City Filter**
   - Options: All, Bengaluru, Mumbai, Gurugram, Hyderabad
   - Applies to: Overview, Unit Economics, Customer Behavior

2. **Period Filter**
   - Options: All, Night (00:00-04:00), Day
   - Applies to: All sections

3. **Date Range**
   - Min: Sep 28, 2026 (launch date)
   - Max: Jan 10, 2027
   - Applies to: Overview, Unit Economics, Customer Behavior

4. **Experiment Group**
   - Options: All, free_delivery, control
   - Applies to: Experiment Analysis section

### Export Functionality

**Download Filtered Data:**
1. Apply desired filters in sidebar
2. Click "Download Filtered Results" button
3. Click "Download CSV" to save

**Use Cases:**
- Export night-only Bengaluru orders
- Get treatment group data for further analysis
- Create custom reports from filtered data

### Hover Details

All charts support hover to see:
- Exact values
- Metric labels
- Additional context

### Responsive Design

Dashboard adapts to:
- Desktop (optimal: 1920×1080 or higher)
- Laptop (1366×768 minimum)
- Tablet (portrait/landscape)

---

## 🔧 Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'streamlit'"

**Solution:**
```bash
pip install streamlit
```

### Issue: "Database not found"

**Solution:**
```bash
# Verify database exists
dir data\processed\zippto.duckdb  # Windows
ls data/processed/zippto.duckdb   # Linux/Mac

# If missing, regenerate:
python src/load_data.py
python src/run_sql.py sql/01_data_quality.sql
python src/run_sql.py sql/02_cleaning.sql
python src/run_sql.py sql/03_unit_economics.sql
python src/run_sql.py sql/05_experiment_metrics.sql
```

### Issue: Dashboard loads but shows errors

**Solution:**
Check data integrity:
```bash
python src/validate_completion.py
python src/validate_experiment.py
```

### Issue: Slow performance

**Solutions:**
1. Reduce date range filter
2. Select specific city instead of "All"
3. Increase cache TTL in app.py (line ~56): `@st.cache_data(ttl=7200)`
4. Close other applications

### Issue: Charts not displaying

**Solution:**
```bash
pip install --upgrade plotly
```

---

## 🌐 Deployment to Streamlit Cloud

### Prerequisites

1. GitHub account
2. Repository with code pushed
3. Streamlit Cloud account (free): https://share.streamlit.io/

### Step-by-Step Deployment

#### 1. Prepare Repository

```bash
# Create .gitignore (if not exists)
cat > .gitignore << EOF
*.pyc
__pycache__/
.venv/
.env
.DS_Store
*.log
EOF

# Add database (if < 1GB)
git add data/processed/zippto.duckdb
git add data/outputs/experiment_statistical_results.csv

# Commit all changes
git add .
git commit -m "Add Streamlit dashboard for deployment"
git push origin main
```

#### 2. Deploy on Streamlit Cloud

1. Go to https://share.streamlit.io/
2. Click **"New app"**
3. **Connect GitHub:** Authorize Streamlit to access your repo
4. **Configure app:**
   - Repository: `your-username/zippto-night-owl`
   - Branch: `main`
   - Main file path: `dashboard/app.py`
   - Python version: `3.12`
5. Click **"Deploy!"**

#### 3. Wait for Deployment

- Initial deployment: 5-10 minutes
- Status updates shown in deployment log
- Dashboard URL will be provided when ready

#### 4. Access Dashboard

Your dashboard will be live at:
```
https://your-app-name.streamlit.app
```

Share this URL with stakeholders!

### Deployment Considerations

**Database Size:**
- DuckDB file: ~50MB (should be fine)
- If > 100MB, consider alternative storage

**Alternative: Use Parquet Files**

If database is too large:

```python
# Export tables to Parquet
from src.run_sql import SQLRunner
runner = SQLRunner()

tables = ['unit_economics_orders', 'cleaned_orders', 'user_level_experiment']
for table in tables:
    df = runner.execute_query(f"SELECT * FROM {table}")
    df.to_parquet(f"data/processed/{table}.parquet")
```

Then modify `app.py` load_data() to read from Parquet instead of DuckDB.

**Resource Limits:**
- Streamlit Community Cloud: 1 GB RAM
- If exceeded, upgrade to paid tier or optimize data loading

---

## 📱 Sharing Dashboard

### Internal Sharing (Local Network)

If running locally, share with team on same network:

1. Find your IP address:
```bash
# Windows
ipconfig | findstr IPv4

# Linux/Mac
ifconfig | grep inet
```

2. Share URL with team:
```
http://YOUR_IP_ADDRESS:8501
```

**Note:** Firewall may block external access. Configure if needed.

### Public Sharing (Streamlit Cloud)

Best for:
- External stakeholders
- Executive presentations
- Cross-functional teams
- 24/7 access

**Security:**
- Streamlit Cloud is HTTPS by default
- No login required (public link)
- For authentication, use Streamlit's built-in auth or custom solution

---

## 🎯 Best Practices

### For Presenters

1. **Start with Executive Overview**
   - Shows big picture first
   - Establishes context

2. **Drill Down Based on Questions**
   - Use sidebar filters to focus
   - Export filtered data if needed

3. **Highlight Statistical Rigor**
   - Show Experiment Analysis section
   - Emphasize p-values and CIs
   - Explain novelty effect

4. **Address Data Quality**
   - Show Section 5 to establish trust
   - Demonstrate validation checks

### For Analysts

1. **Use Filters Extensively**
   - Isolate segments of interest
   - Compare cities side-by-side

2. **Export Data for Deep Dives**
   - Download filtered CSVs
   - Further analysis in Excel/Python

3. **Monitor Trends**
   - Weekly experiment section
   - Identify decay patterns

### For Executives

1. **Focus on Section 1 & 4**
   - Executive Overview: Business health
   - Experiment: Strategic decision

2. **Key Metrics:**
   - Night contribution: -₹34.11/order ❌
   - Experiment lift: +13.51% ✅
   - But profitability: -₹13.53/user ❌

3. **Decision:**
   - DO NOT scale free delivery
   - Fix costs first

---

## 📈 Performance Benchmarks

Expected load times (local):
- Initial load: 2-5 seconds
- Filter change: < 1 second
- Section switch: < 0.5 seconds

Expected load times (Streamlit Cloud):
- Initial load: 5-10 seconds
- Filter change: 1-2 seconds
- Section switch: < 1 second

If slower, check:
- Database size
- Network connection
- Cache configuration

---

## 🔐 Security Considerations

### Local Deployment
- Dashboard runs on localhost only
- No external access unless port forwarded
- Database credentials not exposed

### Streamlit Cloud Deployment
- **Public URL:** Anyone with link can access
- **Data Sensitivity:** Ensure no PII exposed
- **Access Control:** Use Streamlit auth if needed

**For Production:**
1. Enable authentication
2. Use environment variables for credentials
3. Implement role-based access control
4. Regular security audits

---

## 📞 Support

### Common Questions

**Q: Can I run dashboard on a different port?**
A: Yes, modify `.streamlit/config.toml`:
```toml
[server]
port = 8502  # Change to desired port
```

**Q: How do I update data?**
A: Re-run SQL scripts, dashboard will reload on refresh:
```bash
python src/run_sql.py sql/03_unit_economics.sql
python src/run_sql.py sql/05_experiment_metrics.sql
```

**Q: Can multiple users access simultaneously?**
A: Yes, Streamlit supports concurrent users (Streamlit Cloud has limits).

**Q: How do I add custom metrics?**
A: 
1. Add metric to SQL tables
2. Update `load_data()` in app.py
3. Create visualization in relevant section

### Contact

For technical issues:
- **Data Team:** analytics@zippto.com
- **GitHub Issues:** Create issue in repository
- **Streamlit Support:** https://discuss.streamlit.io/

---

## ✅ Final Checklist Before Going Live

- [ ] All 5 sections load without errors
- [ ] Filters work across all sections
- [ ] Export functionality tested
- [ ] Charts display correctly
- [ ] Data matches SQL verification queries
- [ ] Dashboard tested on different screen sizes
- [ ] README.md reviewed and accurate
- [ ] Stakeholders notified of dashboard URL
- [ ] Support contact information updated

---

## 🎉 You're Ready to Launch!

**Local Launch:**
```bash
streamlit run dashboard/app.py
```

**Share Link (after Streamlit Cloud deployment):**
```
https://zippto-night-owl.streamlit.app
```

**Enjoy your professional executive BI dashboard!** 📊🦉
