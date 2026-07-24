# Teacher Labs — Capstone Summary
**Generated:** July 24, 2026
**Focus:** K-12 Teacher Shortages, Compensation Inequity, and Student Impact
**States:** Georgia + California (600 schools, synthetic data)

---

## Lab 1 — Predicting Teacher Turnover

**Dataset:** 600 schools (300 GA + 300 CA)
**Target:** high_turnover (turnover rate > 15%)
**High-turnover schools:** 174 (29%)

| Metric | Logistic Regression | Random Forest |
|---|---|---|
| Accuracy | 68.3% | — |
| Precision | 46.2% | — |
| Recall | 33.3% | — |

**Key finding:** Schools with low salary relative to cost-of-living
AND rural locations have the highest turnover rates.

---

## Lab 2 — How Turnover Destroys Student Achievement

**Top feature (MI):** `teacher_turnover_rate` (MI = 0.1382)
**Top permutation feature:** `teacher_turnover_rate` (+18.9 MSE)
**Neural net RMSE:** 8.98 points

**The Cluster That Tells the Story:**
Cluster 3 — highest turnover (21.4%), lowest salary ($48K), lowest math scores (68.8).
This is the group of schools where underpaid teachers are leaving AND
students are falling behind. It's not a coincidence.

### District Gaps

| State | Lowest District | Highest District | Gap |
|---|---|---|---|
| Georgia | Central Georgia (73.5) | Metro Atlanta (76.2) | 2.8 pts |
| California | Bay Area (74.3) | Sacramento Region (76.3) | 2.0 pts |

---

## Lab 3 — Fixing Compensation Data

### Schema Redesign

| Old Column | Problem | New Column |
|---|---|---|
| `average_teacher_salary` | Raw $ — can't compare across states with different CoL | `true_purchasing_power` (salary / CoL / state baseline) |
| `rural_or_urban` | 3 coarse categories | `locale_index` (continuous 0–1) |
| _(none)_ | No salary categorization | `salary_band` (5 levels) |

### Equity Checker Results

| | Warnings |
|---|---|
| Original data | 1 |
| Redesigned data | 0 |
| Improvement | 1 warning(s) removed |

### Model After Redesign

| Metric | Original | With True_Purchasing_Power |
|---|---|---|
| Accuracy | 68.3% | 73.3% |
| Precision | 46.2% | 37.5% |
| Recall | 33.3% | 34.6% |

---

## Capstone Reflection

**1. One way Lab 1's tool could be unfair:**
Using raw salary to predict turnover is misleading — a $50K salary in rural
Georgia has different purchasing power than $50K in San Francisco. The model
might under-predict turnover for teachers in high-cost areas.

**2. One gap found in Lab 2:**
Bay Area has the lowest student math scores in
California (74.3), and it overlaps with
Cluster 3 (high turnover + low salary). Teacher shortages here directly
correlate with student outcomes.

**3. One problem fixed in Lab 3:**
Replaced raw `average_teacher_salary` with `true_purchasing_power` — a
cost-of-living-adjusted metric that lets policymakers fairly compare teacher
compensation across states and locales.

**4. Advice for policymakers:**
Don't just raise nominal salaries. Target purchasing-power parity: ensure
teachers in high-cost and rural areas can afford comparable lifestyles.
Use standardized metrics (like SDMX-aligned True_Purchasing_Power) so that
cross-state comparisons actually mean something.

---

*All data is synthetic. No real school or teacher records were used.*
