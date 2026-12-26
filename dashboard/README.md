# Zippto Night Owl - Executive BI Dashboard

Professional business intelligence dashboard built with Streamlit and Plotly.

## Features

### 📊 Section 1: Executive Overview
- **KPI Cards:** Total orders, GMV, AOV, contribution margin, on-time %, repeat rate
- **Night vs Day Comparison:** Side-by-side performance metrics
- **Interactive Charts:** Bar charts comparing key metrics

### 💰 Section 2: Unit Economics
- **Revenue Waterfall:** GMV → Discounts → Delivery Fee → Net Revenue
- **Cost Breakdown:** Pie chart of COGS, packaging, rider, night store costs
- **City Profitability:** Horizontal bar chart of contribution margin by city
- **Heatmap:** City × Hour profitability matrix
- **Loss Segments:** Table identifying unprofitable segments

### 👥 Section 3: Customer Behavior
- **Order Frequency:** Histogram and pie chart of customer segments
- **Night/Day Split:** Customer segmentation by ordering time
- **Repeat Behavior:** Night order repeat rate analysis
- **Distribution Charts:** Night orders per customer

### 🧪 Section 4: Experiment Analysis
- **Treatment vs Control:** Side-by-side KPI comparison
- **Statistical Results:** Full table with significance indicators
- **Lift Visualization:** Bar chart of % lift by metric
- **Weekly Trends:** Line charts showing novelty effect decay
- **Confidence Intervals:** From bootstrap analysis

### ✅ Section 5: Data Quality
- **Pipeline Summary:** Raw → Cleaned order counts
- **Data Funnel:** Visualization of cleaning steps
- **Transformations:** UTC to IST, city standardization
- **Validation Status:** All quality checks

## Sidebar Filters

All sections respect these filters:
- **City:** Bengaluru, Mumbai, Gurugram, Hyderabad, All
- **Period:** Night (00:00-04:00), Day, All
- **Date Range:** Custom date selection
- **Experiment Group:** Treatment, Control, All

## Running Locally

### Prerequisites
- Python 3.12+
- Virtual environment activated
- All dependencies installed (see requirements.txt)

### Start Dashboard
```bash
# From project root
streamlit run dashboard/app.py
```

Dashboard will open at: http://localhost:8501

### Stop Dashboard
Press `Ctrl+C` in terminal

## Data Sources

All metrics sourced from verified DuckDB analytical tables:

| Data Source | Table/View | Purpose |
|-------------|------------|---------|
| Unit Economics | `unit_economics_orders` | Order-level profitability |
| Cleaned Orders | `cleaned_orders` | Validated order data |
| Experiment Users | `user_level_experiment` | 42,000 assigned users |
| Weekly Metrics | `weekly_experiment_metrics` | Time series analysis |
| Statistical Results | `experiment_statistical_results.csv` | Bootstrap CIs, p-values |

**No hardcoded calculations** - all metrics computed in SQL and loaded via SQLRunner.

## Performance Optimization

- **Caching:** `@st.cache_data` on data loading (1 hour TTL)
- **Pre-aggregation:** Uses SQL aggregation tables
- **Resource Caching:** `@st.cache_resource` on SQLRunner initialization
- **Efficient Filtering:** Pandas operations on pre-loaded data

## Deployment to Streamlit Community Cloud

### Step 1: Push to GitHub

```bash
# Create .gitignore if needed
echo "*.pyc" >> .gitignore
echo "__pycache__/" >> .gitignore
echo ".venv/" >> .gitignore

# Commit and push
git add .
git commit -m "Add Streamlit dashboard"
git push origin main
```

### Step 2: Deploy on Streamlit Cloud

1. Go to https://share.streamlit.io/
2. Click "New app"
3. Connect your GitHub repository
4. Set:
   - **Main file path:** `dashboard/app.py`
   - **Python version:** 3.12
5. Click "Deploy"

### Step 3: Configuration

Create `dashboard/.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f8f9fa"
textColor = "#2c3e50"
font = "sans serif"

[server]
headless = true
port = 8501
enableCORS = false
enableXsrfProtection = true
```

### Database Considerations

For Streamlit Cloud deployment:

**Option A: Include DuckDB File (< 1GB)**
- Add `data/processed/zippto.duckdb` to repo
- Pro: Simple, no external dependencies
- Con: Increases repo size

**Option B: Remote DuckDB (Recommended for Production)**
- Use DuckDB with remote storage (S3, GCS)
- Load data on demand
- Pro: Smaller repo, centralized data
- Con: Requires cloud storage setup

**Option C: Export to Parquet**
- Export key tables to Parquet files
- Load from `data/processed/*.parquet`
- Pro: Efficient, version-controlled
- Con: Needs export script

## File Structure

```
dashboard/
├── app.py                 # Main dashboard application
├── README.md              # This file
└── .streamlit/
    └── config.toml        # Theme and server config
```

## Customization

### Adding New Sections

1. Create a new function: `def section_new_name(data, filters):`
2. Add navigation option in sidebar radio
3. Add conditional rendering in main()

### Adding New Filters

1. Add filter control in sidebar
2. Update `filters` dictionary
3. Modify `filter_data()` function to handle new filter

### Styling

Modify CSS in `st.markdown()` at top of `app.py`:
- `.main-header` - Page title
- `.sub-header` - Section headers
- `.metric-card` - KPI cards
- `.info-box` - Information boxes

## Troubleshooting

### Dashboard won't start
```bash
# Check Streamlit installation
streamlit --version

# Reinstall if needed
pip install --upgrade streamlit
```

### Data not loading
```bash
# Verify database exists
ls data/processed/zippto.duckdb

# Test SQLRunner
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); print('OK')"
```

### Import errors
```bash
# Verify all dependencies installed
pip install -r requirements.txt
```

### Slow performance
- Check cache settings in `@st.cache_data`
- Reduce data loading frequency
- Use smaller date range filters

## Known Limitations

1. **Large Datasets:** Dashboard performs best with < 1M rows
2. **Concurrent Users:** Streamlit Community Cloud has resource limits
3. **Real-time Updates:** Data cached for 1 hour (modify TTL if needed)
4. **Mobile:** Some visualizations are better on desktop

## Support

For issues or questions:
1. Check this README
2. Review Streamlit docs: https://docs.streamlit.io/
3. Contact: Data Analytics Team

## Version History

- **v1.0** (Dec 2026) - Initial release with 5 sections
  - Executive Overview
  - Unit Economics
  - Customer Behavior
  - Experiment Analysis
  - Data Quality

## License

Internal use only - Zippto Data Analytics Team
