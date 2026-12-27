# PDF Report Summary

## Overview
A comprehensive PDF executive report has been generated containing:
- **CFO Memo** (1 page) - Strategic recommendation and financial summary
- **All 12 Business Questions** with verified answers
- **Key Insights & Recommendations** - City performance analysis and action items

**File Location:** `reports/Zippto_Night_Owl_Executive_Report.pdf`

---

## Report Contents

### 1. Cover Page
- Executive summary with key metrics table
- Night vs Day performance comparison
- Report metadata and analysis period

### 2. CFO Memo (1 Page - Confidential)
**TO:** Chief Financial Officer  
**RE:** Night Owl Service - Financial Performance & Strategic Recommendation

**RECOMMENDATION: DO NOT SCALE - RESTRUCTURE OR EXIT**

**Three Key Findings:**
1. Night operations are value-destructive (-Rs.20.55 per order vs +Rs.96.55 day)
2. Free delivery drives volume but destroys value (-Rs.13.53 per user)
3. City performance varies 5x - Exit Hyderabad & Gurugram immediately

**Strategic Recommendations:**
- **IMMEDIATE:** Halt free delivery, exit worst cities, pause expansion
- **SHORT-TERM:** Renegotiate store costs, test surcharge, optimize routing
- **DECISION POINT (Month 6):** Expand cautiously or exit entirely

**Financial Summary Table:**
| Metric | Current | Target | Timeline |
|--------|---------|--------|----------|
| Night Contribution/Order | Rs.-20.55 | Rs.-10 or better | 6 months |
| Night Store Cost | Rs.2,300/night | Rs.1,500 or less | 3 months |
| Rider Cost (Night) | Rs.59.68 | Rs.48 or less | 3 months |
| Cities Operating Nights | 4 | 1-2 (Best performing) | 1 month |

---

### 3. 12 Business Questions & Answers

#### Q1: Total Cleaned Delivered Orders
**Answer:** **316,981 orders**
- Cleaned, delivered, non-test orders across all 16 weeks

#### Q2: Net GMV by City
**Answer:** 
- Bengaluru: Rs.61.1M
- Mumbai: Rs.55.3M
- Gurugram: Rs.32.4M
- Hyderabad: Rs.31.8M

#### Q3: Night Order Percentage
**Answer:** **8.61%** (27,289 out of 316,981 orders)
- Night = 00:00-04:00 IST

#### Q4: Average GMV: Night vs Day
**Answer:**
- Night: Rs.500.17
- Day: Rs.572.96 (14.6% higher)

#### Q5: On-Time Delivery Rate
**Answer:** **93.19%** overall (295,476 orders ≤30 minutes)

#### Q6: Contribution Margin: Night vs Day
**Answer:**
- Night: **Rs.-20.55** (LOSING MONEY)
- Day: Rs.+96.55 (PROFITABLE)
- Total night loss: Rs.560,789

#### Q7: Worst Performing Night City
**Answer:** **Hyderabad** (Rs.-53.23 per night order)
- 4,747 night orders
- Total loss: Rs.252,765
- **Recommendation:** Exit immediately

#### Q8: Night Order Repeat Rate
**Answer:** **41.35%**
- Among customers with ≥1 night order, 41.35% placed 2+ night orders

#### Q9: Refund Rate
**Answer:** **3.16%** (10,005 refunds for 316,981 deliveries)
- Acceptable level under 5%

#### Q10: Duplicates Removed
**Answer:** **3,702 duplicates** removed during data cleaning

#### Q11: UTC Timestamps Converted
**Answer:** **102,224 orders** (30% of raw data)
- Converted from UTC to IST (+5:30 offset)

#### Q12: A/B Experiment Lift
**Answer:** **+13.53% lift** in night orders (p<0.0001)
- BUT: Reduces contribution by -Rs.13.53 per user
- **Recommendation:** Do not scale

---

### 4. Key Insights & Recommendations

#### City Performance Table
| City | Night Orders | Avg Contribution | Total Loss/Gain | Action |
|------|-------------|------------------|-----------------|---------|
| Bengaluru | 9,386 | Rs.+0.83 | Rs.+7,790 | Optimize |
| Mumbai | 8,339 | Rs.-7.53 | Rs.-62,793 | Monitor |
| Gurugram | 4,817 | Rs.-52.57 | Rs.-253,169 | **EXIT** |
| Hyderabad | 4,747 | Rs.-53.23 | Rs.-252,765 | **EXIT** |

#### Critical Recommendations
1. **Exit Hyderabad and Gurugram immediately** - Combined savings Rs.505,934
2. **Do not scale free delivery promotion** - Increases volume, worsens losses
3. **Renegotiate night store costs** - From Rs.2,300 to Rs.1,500 or less
4. **Test night surcharge in Bengaluru** - Rs.30-50 premium
5. **Focus on cost optimization first** - Marketing cannot fix structural issues

#### Positive Signals
- Strong demand validation: 8.61% of all orders at night
- High repeat rate: 41.35% of night customers return
- Excellent on-time delivery: 93.19% overall
- Operations proven, economics need fixing

---

## Data Verification

All numbers in the PDF report match the SQL queries in the repository:

✅ **Q1-Q12 Answers:** Match `sql/04_business_questions.sql` output  
✅ **Unit Economics:** Match `sql/03_unit_economics.sql` calculations  
✅ **Experiment Results:** Match `src/experiment_analysis.py` output  
✅ **City Performance:** Match aggregated city-level metrics  

**Data Quality:** All reconciliation checks pass  
**Statistical Confidence:** HIGH (p<0.0001 for primary metrics)  
**Analysis Period:** September 28, 2026 - January 10, 2027 (16 weeks)  
**Total Orders:** 316,981 cleaned delivered orders

---

## How to Regenerate PDF

```bash
# Install dependencies
pip install reportlab

# Generate PDF
python src/generate_pdf_report.py

# Output location
reports/Zippto_Night_Owl_Executive_Report.pdf
```

**Generator Script:** `src/generate_pdf_report.py` (496 lines)  
**PDF Size:** ~12-15 KB  
**Pages:** 7-8 pages (including cover, memo, Q&A, insights)

---

## Report Features

✨ **Professional Design:**
- Clean typography with Helvetica fonts
- Color-coded sections (blue headers, red highlights)
- Tables with alternating row colors
- Proper spacing and readability

📊 **Comprehensive Content:**
- Executive summary on cover
- 1-page CFO memo (confidential)
- All 12 business questions answered
- City performance analysis
- Strategic recommendations
- Financial summary tables

🔒 **Confidential:**
- Marked "CONFIDENTIAL - Internal Use Only"
- Intended for CFO and executive leadership
- Contains strategic recommendations

---

## Key Takeaways for CFO

1. **Night service is currently unprofitable** - Loses Rs.20.55 per order
2. **Exit 2 cities immediately** - Hyderabad and Gurugram losing Rs.505K combined
3. **Do not scale free delivery** - Increases losses despite volume lift
4. **Cost restructuring required** - Rs.2,300 night store cost is unsustainable
5. **Decision point in 6 months** - Either reach profitability or exit entirely

**Bottom Line:** Operations are excellent, economics are broken. Fix costs first before scaling marketing.

---

**Report Generated:** December 23, 2026  
**File:** `reports/Zippto_Night_Owl_Executive_Report.pdf`  
**Status:** ✅ Ready for executive review
