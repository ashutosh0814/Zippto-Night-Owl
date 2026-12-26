# Zippto Night Owl - Deployment Guide

**Last Updated:** December 24, 2026

---

## 📋 Overview

This guide covers deploying the Zippto Night Owl dashboard to Streamlit Community Cloud for public access.

---

## 🚀 Streamlit Cloud Deployment

### Prerequisites

1. **GitHub account** with public repository containing this project
2. **Streamlit Cloud account** (free at share.streamlit.io)
3. **Processed data** available for dashboard

### Step 1: Prepare Data for Cloud

Since the full database (zippto.duckdb) is too large for Streamlit Cloud, we need to create aggregated data files.

#### Option A: Use Aggregated CSVs

Create lightweight aggregated datasets:

```python
# Generate aggregated data for dashboard
python src/prepare_cloud_data.py
```

This creates:
- `data/cloud/city_metrics.csv` - City-level aggregations
- `data/cloud/hourly_metrics.csv` - Hourly trends
- `data/cloud/experiment_summary.csv` - Experiment results
- `data/cloud/kpi_summary.csv` - Dashboard KPI cards

#### Option B: Use Smaller Filtered Database

Create a filtered version of the database:

```python
# Create cloud-optimized database (< 50MB)
python src/create_cloud_db.py
```

### Step 2: Configure Streamlit App for Cloud

The dashboard is already configured for cloud deployment with:
- Relative paths only (no hardcoded local paths)
- Cached data loading (`@st.cache_resource`)
- Fallback for missing data
- Error handling for database connection issues

**Dashboard entry point:** `dashboard/app.py`

### Step 3: Deploy to Streamlit Cloud

1. **Sign up / Log in**
   - Visit: https://share.streamlit.io
   - Sign in with GitHub account

2. **Connect Repository**
   - Click "New app"
   - Select your GitHub repository: `[username]/zippto-night-owl`
   - Branch: `main` (or your default branch)

3. **Configure Deployment**
   ```
   Main file path: dashboard/app.py
   Python version: 3.12
   ```

4. **Add Secrets (if needed)**
   - Go to App settings → Secrets
   - Add any required configuration (usually not needed for this project)

5. **Deploy**
   - Click "Deploy"
   - Wait for build to complete (2-5 minutes)
   - Streamlit will automatically install dependencies from `requirements.txt`

6. **Test Public URL**
   - Your app will be available at: `https://[app-name].streamlit.app`
   - Verify all sections load correctly
   - Test filters and interactivity
   - Check export functionality

### Step 4: Troubleshooting

#### If deployment fails with "File not found":

**Solution:** Ensure dashboard data files are committed to repository:

```bash
git add data/cloud/*.csv
git commit -m "Add cloud-optimized data for dashboard"
git push origin main
```

#### If database connection fails:

**Solution:** Dashboard will fall back to CSV data sources automatically. Ensure aggregated CSVs exist.

#### If app runs out of memory:

**Solution:** Reduce data size further. Streamlit Cloud has 1GB memory limit.

```python
# In dashboard/app.py, add memory-efficient data loading
@st.cache_data(ttl=3600)
def load_data_chunked():
    # Load only necessary columns
    # Aggregate before returning
    pass
```

---

## 📊 Dashboard Data Requirements

### Minimum Required Data

The dashboard needs these aggregated datasets to function:

1. **City-level metrics** (city, period, order_count, avg_gmv, avg_contribution)
2. **Hourly trends** (hour, period, order_count, avg_gmv)
3. **Experiment results** (experiment_group, users, avg_night_orders, avg_contribution)
4. **KPI summary** (total_orders, night_percentage, avg_contribution_night, avg_contribution_day)

### Data Size Optimization

**Target:** Keep total data size under 50MB for smooth cloud deployment

**Strategies:**
- Use aggregated data only (no row-level)
- Round numbers to 2 decimals
- Remove unused columns
- Use efficient data types (int32 instead of int64)
- Compress with gzip if needed

---

## 🔒 Security Considerations

### ✅ Safe to Deploy

- Aggregated metrics (no individual customer/order IDs)
- Summary statistics (averages, counts, percentages)
- City-level data (no PII)
- Hourly trends (time-based aggregations)

### ❌ Do Not Deploy

- Raw customer data (names, emails, IDs)
- Individual order records
- Rider employee data
- Pricing/cost details (business-sensitive)
- Full experiment assignment list

### Privacy Checklist

- [ ] No customer IDs in deployed data
- [ ] No order IDs in deployed data
- [ ] No personally identifiable information (PII)
- [ ] No business-sensitive pricing details
- [ ] Only aggregated, anonymized metrics

---

## 🧪 Testing Before Deployment

### Local Testing

```bash
# Test dashboard locally first
streamlit run dashboard/app.py

# Verify all sections work:
# 1. Executive Overview
# 2. Unit Economics
# 3. Customer Behavior
# 4. Experiment Analysis
# 5. Data Quality
```

### Pre-Deployment Checklist

- [ ] Dashboard loads without errors
- [ ] All 5 sections display correctly
- [ ] Filters work (city, date range, experiment group)
- [ ] Charts render properly
- [ ] Export functionality works
- [ ] No hardcoded paths in code
- [ ] Data sources available and accessible
- [ ] requirements.txt complete

---

## 📝 Post-Deployment Steps

### 1. Verify Public Access

- [ ] Open dashboard URL in incognito/private browser window
- [ ] Confirm no authentication required
- [ ] Test from different devices/locations
- [ ] Verify all functionality works for anonymous users

### 2. Update Documentation

Add dashboard URL to:
- [ ] README.md (Dashboard section)
- [ ] docs/submission_checklist.md
- [ ] Any assessment submission forms

### 3. Monitor Performance

Check Streamlit Cloud analytics:
- App load time
- Error rate
- Memory usage
- User sessions

### 4. Share Link

Dashboard will be publicly accessible at:
```
https://[your-app-name].streamlit.app
```

Example:
```
https://zippto-night-owl.streamlit.app
```

---

## 🔄 Updating Deployed App

### Automatic Updates

Streamlit Cloud automatically redeploys when you push to GitHub:

```bash
# Make changes locally
git add .
git commit -m "Update dashboard filters"
git push origin main

# Streamlit Cloud will auto-rebuild (2-5 minutes)
```

### Manual Reboot

If needed, manually reboot from Streamlit Cloud dashboard:
1. Go to app management page
2. Click "Reboot app"
3. Wait for restart

---

## 📧 Support

**Streamlit Cloud Documentation:** https://docs.streamlit.io/streamlit-community-cloud  
**Community Forum:** https://discuss.streamlit.io  
**GitHub Issues:** [Your repository issues page]

---

## ✅ Deployment Checklist

### Pre-Deployment
- [ ] GitHub repository created and public
- [ ] All code committed (excluding raw data)
- [ ] README.md complete with documentation
- [ ] requirements.txt up to date
- [ ] .gitignore configured
- [ ] Aggregated data prepared for cloud
- [ ] Dashboard tested locally

### Deployment
- [ ] Streamlit Cloud account created
- [ ] Repository connected to Streamlit Cloud
- [ ] App configured (main file: dashboard/app.py)
- [ ] Deployment triggered
- [ ] Build completed successfully

### Post-Deployment
- [ ] Public URL accessible
- [ ] All dashboard sections working
- [ ] No authentication required
- [ ] Performance acceptable (< 5s load time)
- [ ] URLs updated in documentation

---

**Status:** 🟡 Ready for deployment after GitHub repository creation

**Next Step:** Create public GitHub repository with project files
