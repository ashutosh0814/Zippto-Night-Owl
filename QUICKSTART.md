# Zippto Night Owl - Quick Start Guide

**Get the project running in 5 minutes**

---

## 📋 Prerequisites

- Python 3.12+
- pip (Python package manager)
- Git

---

## 🚀 Setup

### 1. Clone Repository

```bash
git clone https://github.com/[username]/zippto-night-owl.git
cd zippto-night-owl
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Mac/Linux
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 📊 If You Have Raw Data

### 4a. Place Raw Data Files

Place the following CSV files in `data/raw/`:
- `orders.csv`
- `customers.csv`
- `stores.csv`
- `riders.csv`
- `experiment_assignment.csv`
- `cost_rider_by_hour.csv`
- `cost_sheet.json`
- `refunds.csv`
- `cancellations.csv`

### 5a. Load Data

```bash
python src/load_data.py
```

Creates `data/processed/zippto.duckdb`

### 6a. Run SQL Pipeline

```bash
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/02_cleaning.sql')"
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/03_unit_economics.sql')"
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/04_business_questions.sql')"
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/05_experiment_metrics.sql')"
```

### 7a. Generate Cloud Data (Optional)

```bash
python src/prepare_cloud_data.py
```

---

## 🌐 If You DON'T Have Raw Data (Cloud Deployment)

The repository includes pre-generated aggregated data in `data/cloud/` for the dashboard.

### 4b. Verify Cloud Data

```bash
ls data/cloud/
```

Should show:
- `city_metrics.csv`
- `hourly_metrics.csv`
- `experiment_summary.csv`
- etc.

---

## 📈 Launch Dashboard

```bash
streamlit run dashboard/app.py
```

Opens at: http://localhost:8501

---

## 🧪 Validate (Optional)

Run validation checks:

```bash
python src/validate_completion.py
python src/validate_experiment.py
```

Run independent audit:

```bash
python audit/simple_audit.py
```

---

## 📚 Documentation

- **Full README:** [README.md](README.md)
- **Methodology:** [docs/methodology.md](docs/methodology.md)
- **Data Dictionary:** [docs/data_dictionary.md](docs/data_dictionary.md)
- **Final Report:** [reports/final_report.md](reports/final_report.md)
- **Audit Report:** [audit/INDEPENDENT_AUDIT_REPORT.md](audit/INDEPENDENT_AUDIT_REPORT.md)

---

## 🔍 Key Findings

- **Night service loses Rs.20.55 per order** (vs Rs.+96.55 for day)
- **Hyderabad worst performer** at Rs.-53.23 per night order
- **Free delivery increases engagement** (+13.53%) **but hurts profitability** (-Rs.13.53/user)
- **Recommendation:** DO NOT SCALE night operations

---

## 🆘 Troubleshooting

**Database not found:**
```bash
python src/load_data.py
```

**Missing dependencies:**
```bash
pip install -r requirements.txt
```

**Dashboard won't load:**
Check that cloud data exists:
```bash
ls data/cloud/*.csv
```

---

## 📧 Support

- **Issues:** [GitHub Issues](https://github.com/[username]/zippto-night-owl/issues)
- **Documentation:** [Full README](README.md)

---

**Status:** ✅ Project complete and independently audited  
**Version:** 1.0.0  
**Last Updated:** December 2026
