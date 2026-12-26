# CONFIDENTIAL MEMO

**TO:** Chief Financial Officer  
**FROM:** Data Analytics Team  
**DATE:** December 24, 2026  
**RE:** Night Owl Service - Financial Performance & Strategic Recommendation

---

## RECOMMENDATION: DO NOT SCALE - RESTRUCTURE OR EXIT

Night Owl service is **economically unviable**. Each night order loses ₹34.11 while day orders earn ₹95.74. Free delivery experiment confirmed demand elasticity (+13.5% lift, p<0.0001) but worsened losses by ₹13.53 per assigned user. **Immediate action required.**

---

## THREE KEY FINDINGS

**1. NIGHT OPERATIONS ARE VALUE-DESTRUCTIVE**
- Night orders: -₹34.11 contribution per order vs. Day: +₹95.74 (₹129 gap)
- 8-week loss: ₹814K on night orders (23,876 orders × -₹34.11)
- Root cause: ₹2,300 fixed store cost/night = ₹75.01 per order (220% of gross margin)

**2. FREE DELIVERY DRIVES VOLUME BUT DESTROYS VALUE**
- Treatment: +13.51% night order lift (0.6043 vs 0.5323 orders/user, p<0.0001)
- But: -₹13.53 worse contribution per user (₹315.06 vs ₹328.59, p<0.0001)
- 8-week impact: +1,518 night orders but -₹285K total contribution
- Annualized: **-₹1.85M if scaled**

**3. CITY PERFORMANCE VARIES 5× - EXIT WORST PERFORMERS**
- Hyderabad: -₹72.71 per night order (worst) → **Exit immediately** (save ₹299K)
- Gurugram: -₹40.53 per night order → **Exit immediately** (save ₹181K)
- Mumbai: -₹26.24 per night order → Monitor
- Bengaluru: -₹13.59 per night order (best) → Optimize only

---

## STRATEGIC RECOMMENDATIONS

**IMMEDIATE (Week 1):**
- **Halt free delivery rollout** - confirmed value-destructive
- **Exit Hyderabad & Gurugram night operations** - combined savings ₹480K over 8 weeks
- **Pause night expansion** pending cost restructuring

**SHORT-TERM (Months 1-3):**
- **Renegotiate night store costs:** Target ₹1,500/night (-35%) or ₹1,000/night (-57%)
- **Test ₹30-50 night surcharge** in Bengaluru only
- **Optimize rider routing:** Reduce ₹59.68 night delivery cost by 20%

**DECISION POINT (Month 6):**
- If contribution/order reaches -₹10 or better: Cautiously expand
- If still <-₹20: **Exit night service entirely**, reallocate to profitable day operations

---

## KEY FINANCIAL RISK

**Novelty Effect Overstates Long-Term Impact:** Free delivery lift decayed 76% from Week 1 (29%) to Week 8 (7%). True steady-state lift likely 8-10%, not 13.5%. Current 8-week ROI calculations may overestimate by 2-3×. Any future tests must run ≥16 weeks to capture true baseline.

---

## EXPERIMENT LIMITATION

**Sample Bias:** 42,000 assigned users had pre-experiment average of 3.4 orders (highly engaged). Results may not generalize to new/inactive customers. Additionally, possible network effects not measured (treatment users may influence control users).

---

## POSITIVE SIGNALS (OPERATIONS EXCELLENCE)

Despite financial challenges:
- **Night on-time delivery: 78.84%** (11.5pp better than day 67.31%)
- **Night repeat rate: 58.48%** among customers who tried night service
- **Demand validated:** 13.76% of orders occur at night (1 in 7)

Operations are strong. Economics are broken. **Fix costs first.**

---

## NEXT STEPS (30 DAYS)

1. **Present findings to executive committee** - Recommend night operations restructuring
2. **Negotiate store cost reductions** - CFO to engage procurement (target: 40% reduction)
3. **Exit Hyderabad & Gurugram nights** - Ops to execute wind-down plan
4. **Cost-benefit analysis** - Finance to model break-even scenarios
5. **Pilot surcharge in Bengaluru** - If costs reduced, test ₹30 night fee (4-week A/B test)

**Decision Authority Required:** VP Operations (city exits), CFO (store negotiations), CEO (strategic pivot if full exit needed)

---

## FINANCIAL SUMMARY

| Metric | Current | Target | Timeline |
|--------|---------|--------|----------|
| Night Contribution/Order | **-₹34.11** | -₹10 or better | 6 months |
| Night Store Cost | **₹2,300/night** | ₹1,500 or less | 3 months |
| Rider Cost (Night) | **₹59.68** | ₹48 or less | 3 months |
| Cities Operating Nights | **4** | 1-2 (Bengaluru, Mumbai) | 1 month |

**Break-Even Scenario:** Need 70% reduction in night costs OR ₹50+ price increase to reach profitability.

---

**Analysis Period:** Sep 28, 2026 - Jan 10, 2027 (16 weeks, 316,981 cleaned orders, 42,000 experiment users)  
**Data Quality:** All reconciliation checks pass. Statistical significance confirmed (p<0.0001 for primary metrics).  
**Confidence Level:** High - results validated across SQL, Python, and manual checks.

---

**ATTACHMENTS:**
1. Full Technical Report (reports/final_report.md)
2. Unit Economics Deep Dive (reports/unit_economics_report.md)
3. Experiment Analysis (reports/experiment_report.md)
4. Executive Dashboard (dashboard/app.py - Streamlit)

**FOR DISCUSSION:** Executive meeting recommended within 7 days to align on strategic direction.
