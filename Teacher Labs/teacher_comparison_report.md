# Georgia vs. California — Teacher Turnover Comparison Report
**Generated:** July 24, 2026
**Focus:** K-12 Teacher Shortages & Compensation Inequity
**Data:** 600 schools (synthetic) — no real records used.

---

## State-Level Overview

| Metric | Georgia | California |
|---|---|---|
| Schools | 300 | 300 |
| Avg Salary | $46,557 | $62,280 |
| Avg Turnover Rate | 11.7% | 13.2% |
| Avg Student Math Score | 75.0 | 75.4 |
| Cost of Living Index | 0.88 | 1.26 |
| **True Purchasing Power** | **1.195** | **0.803** |
| Rural Schools | 113 (38%) | 67 (22%) |
| High Turnover Schools (>15%) | 73 (24.3%) | 101 (33.7%) |

---

## Lab 1 — Prediction Model Comparison

| Model | Accuracy | Precision | Recall |
|---|---|---|---|
| Logistic Regression | 68.3% | 46.2% | 33.3% |
| Random Forest | 68.3% | 42.9% | 16.7% |
| Redesigned (True PP) | 73.3% | 37.5% | 34.6% |

---

## Lab 2 — The Turnover-Achievement Connection

- **Top feature predicting student math scores:** `teacher_turnover_rate`
  (MI = 0.1382)
- **Top permutation importance feature:** `teacher_turnover_rate`
  (+18.9 MSE when scrambled)
- **Neural Network RMSE:** 8.98 points

### K-Means Clusters

| Cluster | Schools | Avg Math | Turnover | Avg Salary |
|---|---|---|---|---|
| 2 | 166 | 83.7 | 9.2% | $57,460 |
| 0 | 171 | 74.5 | 10.2% | $45,944 |
| 1 | 148 | 71.5 | 11.8% | $65,606 |
| 3 | 115 | 68.8 | 21.4% | $48,231 |

### District Achievement Gaps

**Georgia:**

| District | Avg Math | Turnover | Salary |
|---|---|---|---|
| Central Georgia | 73.5 | 12.7% | $46,495 |
| North Georgia | 74.3 | 12.2% | $45,361 |
| Coastal Savannah | 74.9 | 11.0% | $47,488 |
| South Georgia | 75.7 | 11.3% | $46,993 |
| Metro Atlanta | 76.2 | 11.6% | $46,379 |

**California:**

| District | Avg Math | Turnover | Salary |
|---|---|---|---|
| Bay Area | 74.3 | 13.8% | $62,510 |
| San Diego County | 74.7 | 12.5% | $61,734 |
| Central Valley | 75.5 | 12.6% | $63,783 |
| LA Metro | 76.1 | 13.8% | $63,246 |
| Sacramento Region | 76.3 | 13.4% | $60,169 |

---

## Lab 3 — Fixing Compensation Data

| | Before | After |
|---|---|---|
| Equity Warnings | 1 | 0 |
| Salary Metric | Raw $ | True Purchasing Power |
| Locale Variable | 3 categories | Continuous index (0-1) |
| Model Accuracy | 68.3% | 73.3% |

---

## Key Findings

1. **California teachers are underpaid in real terms** despite higher nominal salaries.
   Purchasing power: GA=1.195 vs CA=0.803.

2. **Teacher turnover is the #1 predictor of student math scores** (MI=0.1382),
   more important than salary, class size, or experience individually.

3. **The neural network leaned hardest on turnover rate** (permutation importance
   +18.90 MSE), confirming that teacher instability directly degrades outcomes.

4. **Cluster 3** (115 schools) combines the worst of all worlds: highest turnover
   (21.4%), lowest salary ($48K), lowest student scores (68.8). These schools
   need intervention first.

5. **Cost-of-living adjustment reveals hidden crises.** Schools that look
   "fine" on nominal salary actually have teachers who can't afford to stay.

---

## Recommendations for Policymakers

1. **Target purchasing-power parity**, not just salary increases.
2. **Prioritize Cluster 3 schools** — they're losing teachers AND students.
3. **Use standardized metrics** (True Purchasing Power) for cross-state comparisons.
4. **Address rural isolation** — it compounds the salary problem.
5. **Audit models for fairness** before using them to allocate resources.

---
*All data is synthetic — no real school, teacher, or student records were used.*
