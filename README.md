# 🦉 Zippto Night Owl Analysis

**Data analytics project analyzing Zippto's night delivery service (00:00-04:00 IST) using SQL-first architecture.**

🔗 **[Live Dashboard](https://zippto-night-owl-008.streamlit.app)**

---

## 📊 Key Findings

| Metric | Night Service | Day Service |
|--------|--------------|-------------|
| **Avg Contribution Margin** | ⚠️ -Rs.20.55 | ✅ Rs.96.55 |
| **Total Orders** | 27,289 (8.61%) | 289,692 |
| **Avg GMV** | Rs.500.17 | Rs.572.96 |

**Bottom Line:** Night service loses Rs.20.55 per order. Total loss: Rs.560,789

---

## 🎯 Business Recommendation

**DO NOT SCALE** - Exit night operations in Hyderabad (-Rs.53.23/order) and Gurugram (-Rs.52.57/order). Only Bengaluru breaks even (+Rs.0.83/order).

**A/B Test Result:** Free delivery increased night orders by 13.53% but worsened profitability by -Rs.13.53 per user.

---

## 🛠 Tech Stack

- **Database:** DuckDB (SQL-first analytics)
- **Language:** Python 3.12
- **Dashboard:** Streamlit + Plotly
- **Statistics:** Bootstrap CIs, hypothesis testing

---

## 📂 Project Structure

```
zippto-night-owl/
├── data/                    # Raw & processed data
│   ├── raw/                # CSV files (not in repo)
│   └── processed/          # DuckDB database
├── sql/                    # SQL analysis scripts
│   ├── 01_data_quality.sql
│   ├── 02_cleaning.sql
│   ├── 03_unit_economics.sql
│   ├── 04_business_questions.sql
│   └── 05_experiment_metrics.sql
├── dashboard/              # Streamlit app
│   └── app.py
├── reports/               # Analysis reports
└── audit/                 # Independent validation
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Load Data
```bash
# Place CSV files in data/raw/
python src/load_data.py
```

### 3. Run Analysis
```bash
# Execute SQL pipeline
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/02_cleaning.sql')"
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/03_unit_economics.sql')"
python -c "from src.run_sql import SQLRunner; runner = SQLRunner(); runner.execute_script('sql/04_business_questions.sql')"

# Statistical analysis
python src/experiment_analysis.py
```

### 4. Launch Dashboard
```bash
streamlit run dashboard/app.py
```
Access at: http://localhost:8501

---

## 📈 Dataset Overview

**316,981 delivered orders** across 4 cities (Bengaluru, Mumbai, Gurugram, Hyderabad)

| File | Rows | Description |
|------|------|-------------|
| orders.csv | 340,249 | All orders (cleaned to 316,981) |
| customers.csv | 42,000 | Customer demographics |
| experiment_assignment.csv | 42,000 | A/B test assignments |
| cost_rider_by_hour.csv | 24 | Hourly delivery costs |

**Data Quality Issues Resolved:**
- ✅ 3,702 duplicate orders removed
- ✅ 102,224 UTC timestamps converted to IST
- ✅ 13 city name variants standardized
- ✅ 917 test orders filtered out

---

## 💡 Key Insights

### 1. City Performance
| City | Night Orders | Avg Contribution |
|------|-------------|------------------|
| Bengaluru | 9,386 | +Rs.0.83 ✅ |
| Mumbai | 8,339 | -Rs.7.53 ⚠️ |
| Gurugram | 4,817 | -Rs.52.57 ❌ |
| Hyderabad | 4,747 | -Rs.53.23 ❌ |

### 2. A/B Experiment Results
- **Treatment:** Free delivery on night orders
- **Sample:** 42,000 users (8 weeks)
- **Engagement:** +13.53% more night orders (p < 0.0001)
- **Profitability:** -Rs.13.53 per user (p < 0.0001)
- **Novelty decay:** 76% reduction from Week 1 to Week 8

### 3. Customer Behavior
- Night repeat rate: 41.35%
- On-time delivery: 93.19%
- Refund rate: 3.16%

---

## 📋 12 Business Questions Answered

1. **Total orders:** 316,981
2. **Net GMV by city:** Bengaluru (Rs.61M), Mumbai (Rs.55M), Gurugram (Rs.32M), Hyderabad (Rs.32M)
3. **Night order %:** 8.61%
4. **Avg GMV:** Night Rs.500.17 vs Day Rs.572.96
5. **On-time delivery:** 93.19%
6. **Avg contribution:** Night -Rs.20.55 vs Day +Rs.96.55
7. **Worst performing city:** Hyderabad (-Rs.53.23)
8. **Repeat customer rate:** 41.35%
9. **Refund rate:** 3.16%
10. **Duplicates removed:** 3,702
11. **UTC timestamps:** 102,224 (30%)
12. **Experiment lift:** +13.53% night orders (but -Rs.13.53 margin)

Full details: `reports/official_12_answers.md`

---

## 🤖 AI Usage & Validation

**AI Tools:** Claude (via Kiro IDE) for code generation (80-95% AI-generated)

**Human Validation:**
- ✅ Independent audit passed (all 316,981 orders reconciled)
- ✅ Manual verification of contribution margin formula
- ✅ Statistical results cross-checked
- ✅ Business logic reviewed by domain expert

**Documented AI Error:** Column name mistake in SQL (`contribution_margin` vs `contribution_margin_final`) - detected and corrected

---

## 📊 Dashboard Features

**6 Interactive Tabs:**
1. **12 Key Insights** - Answers to business questions
2. **City Performance** - Geographic analysis
3. **Hourly Trends** - Time-based patterns
4. **A/B Experiment** - Statistical results
5. **Data Quality** - Pipeline validation
6. **Summary** - Executive overview

**Features:**
- Dark theme with pill-style navigation
- Interactive filters (city, date range)
- Plotly visualizations
- Real-time data from DuckDB

---

## 📄 Reports

Detailed analysis available in `reports/`:
- `final_report.md` - Comprehensive business analysis
- `cfo_memo.md` - One-page executive summary
- `experiment_report.md` - Statistical analysis
- `data_quality_report.md` - Data pipeline documentation

---

## ✅ Validation

All quality checks pass:
```bash
python src/validate_completion.py  # ✅ PASS
python src/validate_experiment.py  # ✅ PASS
python audit/simple_audit.py       # ✅ AUDIT PASSED
```

---

## 📜 License

MIT License - see [LICENSE](LICENSE) file

---

## 🎓 Methodology

**SQL-First Architecture:**
- All business logic in SQL (DuckDB)
- Python for orchestration only
- No hardcoded calculations
- Full audit trail

**Unit Economics Formula:**
```
Revenue = (GMV - Discount + Delivery Fee) × 22% + Delivery Fee
Costs = Rider Cost + Packaging (Rs.7) + Night Store Cost (Rs.2,300/night)
Contribution Margin = Revenue - Costs
```

**Experiment Design:**
- Randomized controlled trial (A/B test)
- 50/50 split (control vs free delivery)
- User-level analysis (not order-level)
- Bootstrap confidence intervals (10,000 samples)
- Statistical significance: p < 0.05

---

**Built with SQL + Python + Streamlit | December 2026**
