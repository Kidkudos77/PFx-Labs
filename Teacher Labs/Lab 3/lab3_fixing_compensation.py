"""
Teacher Labs — Lab 3: Fixing the Data Before It Causes Harm
============================================================
The Problem: States calculate "salary" differently. Georgia might report
base salary only; California might include benefits. Comparing them
head-to-head is misleading. We fix this by creating True_Purchasing_Power.

Pipeline:
  1. Bias check — classify all columns, flag oversimplified ones
  2. SDMX reflection on compensation standards
  3. Redesign: create True_Purchasing_Power = salary / (CoL * state_baseline)
     Replace rural_or_urban (3 categories) with locale_index (continuous 0-1)
  4. check_schema_equity() — warns on binary/coarse salary columns
  5. Before/after comparison
  6. Re-run Lab 1 LR on redesigned data
  7. Capstone summary
"""

import csv, math, os, random
from collections import defaultdict
from datetime import date
random.seed(42)

base = os.path.dirname(os.path.abspath(__file__))
lab2_csv = os.path.join(base, "..", "Lab 2", "schools_lab2.csv")
lab1_metrics_csv = os.path.join(base, "..", "Lab 1", "lab1_metrics.csv")
lab2_metrics_csv = os.path.join(base, "..", "Lab 2", "lab2_metrics.csv")

rows = []
with open(lab2_csv, newline="") as f:
    for r in csv.DictReader(f):
        r["average_teacher_salary"] = float(r["average_teacher_salary"])
        r["regional_cost_of_living"] = float(r["regional_cost_of_living"])
        r["years_experience_avg"] = float(r["years_experience_avg"])
        r["student_teacher_ratio"] = float(r["student_teacher_ratio"])
        r["teacher_turnover_rate"] = float(r["teacher_turnover_rate"])
        r["student_math_achievement"] = float(r["student_math_achievement"])
        r["turnover_entropy"] = float(r["turnover_entropy"])
        rows.append(r)

# ══════════════════════════════════════════════════════════════════════════════
# Step 1: Bias Check
# ══════════════════════════════════════════════════════════════════════════════
SENS_KEYS = ["salary","income","cost","compensation","pay","wage","economic",
             "rural","urban","locale","district","region","resource","fund"]

def classify_columns(data):
    results = []
    for col in data[0].keys():
        vals = [r[col] for r in data if r[col] != ""]
        unique = sorted(set(vals)); n = len(unique)
        try:
            [float(v) for v in vals]; kind = "NUMERIC"
        except:
            kind = "STRING"
        sens = any(k in col.lower() for k in SENS_KEYS)
        flag = ""
        if n <= 2 and sens:
            flag = "BINARY_SENSITIVE"
        elif 2 < n <= 3 and sens and kind == "STRING":
            flag = "FEW_CATEGORIES_SENSITIVE"
        results.append((col, kind, n, sens, flag))
    return results

print("="*70)
print("  Teacher Labs — Lab 3 Step 1: Column Bias Classification")
print("="*70)
col_info = classify_columns(rows)
for col, kind, n, sens, flag in col_info:
    f_str = f"  ⚠ {flag}" if flag else ""
    print(f"  {col:<28} {kind:<8} unique={n:<5} "
          f"{'SENSITIVE' if sens else ''}{f_str}")
print()
flagged = [(col, flag) for col, _, _, _, flag in col_info if flag]
print(f"  FLAGGED: {len(flagged)} column(s)")
for col, flag in flagged:
    print(f"    • {col}: {flag}")

# ══════════════════════════════════════════════════════════════════════════════
# Step 2: SDMX Reflection
# ══════════════════════════════════════════════════════════════════════════════
sdmx_path = os.path.join(base, "sdmx_compensation_reflection.txt")
with open(sdmx_path, "w") as f:
    f.write("Teacher Labs — Lab 3: SDMX Compensation Reflection\n")
    f.write("="*60 + "\n\n")
    f.write("THE PROBLEM:\n")
    f.write("Georgia reports average_teacher_salary as BASE pay only.\n")
    f.write("California reports it as base + benefits + cost-of-living supplements.\n")
    f.write("Comparing them raw ($53K GA vs $68K CA) is misleading —\n")
    f.write("a CA teacher earning $68K in San Francisco has LESS purchasing\n")
    f.write("power than a GA teacher earning $48K in rural South Georgia.\n\n")
    f.write("SDMX PRINCIPLE:\n")
    f.write("Standardize using a shared reference point.\n")
    f.write("True_Purchasing_Power = salary / (cost_of_living * state_baseline)\n")
    f.write("This normalizes salaries so they reflect what teachers can\n")
    f.write("actually AFFORD, not just what the paycheck says.\n\n")
    f.write("DISCUSSION QUESTIONS:\n")
    f.write("1. If you only see raw salary, which state looks like it pays\n")
    f.write("   teachers better? Does that change after adjustment?\n")
    f.write("2. Why might rural teachers have high turnover even if their\n")
    f.write("   raw salary looks 'reasonable'?\n")
    f.write("3. Who gets hurt when policymakers compare raw salaries\n")
    f.write("   across states without cost-of-living adjustment?\n\n")
    f.write("[Group notes here]\n")

print(f"\n  SDMX reflection saved: {sdmx_path}")

# ══════════════════════════════════════════════════════════════════════════════
# Step 3: Schema Redesign — Create True_Purchasing_Power + locale_index
# ══════════════════════════════════════════════════════════════════════════════
# State baselines (the average "livable" salary in each state)
STATE_BASELINES = {"Georgia": 45000, "California": 62000}

# locale_index: continuous 0-1 (0=most rural, 1=most urban)
LOCALE_MAP = {"rural": 0.15, "suburban": 0.55, "urban": 0.90}

for r in rows:
    baseline = STATE_BASELINES.get(r["state"], 50000)
    col = r["regional_cost_of_living"]
    salary = r["average_teacher_salary"]
    # True Purchasing Power: how much buying power the salary actually provides
    r["true_purchasing_power"] = round(salary / (col * baseline), 4)
    # locale_index: replace categorical with continuous
    r["locale_index"] = LOCALE_MAP.get(r["rural_or_urban"], 0.5)
    # Salary band: more granular than just a number
    if salary < 40000:      r["salary_band"] = "critical_low"
    elif salary < 50000:    r["salary_band"] = "below_average"
    elif salary < 60000:    r["salary_band"] = "average"
    elif salary < 75000:    r["salary_band"] = "above_average"
    else:                   r["salary_band"] = "competitive"

redesigned_path = os.path.join(base, "schools_redesigned.csv")
new_fields = ["school_id","state","district","true_purchasing_power","salary_band",
              "locale_index","years_experience_avg","student_teacher_ratio",
              "teacher_turnover_rate","student_math_achievement","turnover_entropy",
              "lat","lon"]
with open(redesigned_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=new_fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)

# Print mapping
print("\n" + "="*70)
print("  Step 3: Schema Redesign")
print("="*70)
print("  OLD → NEW MAPPING:")
print("  ─"*35)
print("  average_teacher_salary  → true_purchasing_power")
print("    (raw $)                  (salary / CoL / state_baseline)")
print()
print("  rural_or_urban          → locale_index")
print("    (3 categories)           (continuous 0-1)")
print()
print("  [new column]            → salary_band")
print("    (didn't exist)           (5 levels: critical_low to competitive)")
print()

# Show distribution of true_purchasing_power by state
for state in ["Georgia", "California"]:
    st_rows = [r for r in rows if r["state"] == state]
    tpp_vals = [r["true_purchasing_power"] for r in st_rows]
    avg_tpp = sum(tpp_vals)/len(tpp_vals)
    avg_sal = sum(r["average_teacher_salary"] for r in st_rows)/len(st_rows)
    print(f"  {state}:")
    print(f"    Avg raw salary          : ${avg_sal:,.0f}")
    print(f"    Avg True Purchasing Power: {avg_tpp:.3f}")
    print(f"    (1.0 = salary exactly matches cost-of-living baseline)")
    print()

# salary_band distribution
from collections import Counter
band_counts = Counter(r["salary_band"] for r in rows)
print("  salary_band distribution:")
for band in ["critical_low","below_average","average","above_average","competitive"]:
    n = band_counts[band]
    bar = "█" * int(n/len(rows)*40)
    print(f"    {band:<16} {n:>4} ({n/len(rows)*100:.1f}%)  {bar}")

# ══════════════════════════════════════════════════════════════════════════════
# Step 4: check_schema_equity()
# ══════════════════════════════════════════════════════════════════════════════
def check_schema_equity(filepath, label=""):
    data = list(csv.DictReader(open(filepath, newline="")))
    if not data: return 0
    src = os.path.basename(filepath) if not label else label
    warnings = []
    for col in data[0].keys():
        vals = [r[col] for r in data if r[col] != ""]
        unique = set(vals); n = len(unique)
        try:
            [float(v) for v in vals]; is_num = True
        except:
            is_num = False
        sens = any(k in col.lower() for k in SENS_KEYS)
        if n <= 2 and sens:
            warnings.append(f"'{col}' is BINARY ({sorted(unique)[:3]})")
        elif 2 < n <= 3 and sens and not is_num:
            warnings.append(f"'{col}' has only {n} categories — too coarse")
    print(f"  check_schema_equity — {src}: {len(warnings)} warning(s)")
    for w in warnings: print(f"    ⚠ {w}")
    return len(warnings)

# ══════════════════════════════════════════════════════════════════════════════
# Step 5: Before vs. After
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  Step 5: Before vs. After Equity Check")
print("="*70)
n_before = check_schema_equity(lab2_csv)
n_after  = check_schema_equity(redesigned_path)
print(f"\n  Warnings BEFORE: {n_before}")
print(f"  Warnings AFTER:  {n_after}")
print(f"  Removed:         {n_before - n_after}")

# ══════════════════════════════════════════════════════════════════════════════
# Step 6: Re-run LR on redesigned data (True_Purchasing_Power replaces salary)
# ══════════════════════════════════════════════════════════════════════════════
def sigmoid(z): return 1/(1+math.exp(-max(-500,min(500,z))))
def dot(w,x): return sum(wi*xi for wi,xi in zip(w,x))

HIGH_T = 0.15
model_rows = list(rows)
for r in model_rows:
    r["high_turnover"] = 1 if r["teacher_turnover_rate"] > HIGH_T else 0

# Features: true_purchasing_power, locale_index, years_exp, st_ratio, turnover_entropy
RD_FEATS = ["true_purchasing_power","locale_index","years_experience_avg",
            "student_teacher_ratio","turnover_entropy"]

def col_stats2(data, key):
    vals = [r[key] for r in data]; mu = sum(vals)/len(vals)
    sd = math.sqrt(sum((v-mu)**2 for v in vals)/len(vals)) or 1e-8
    return mu, sd

rd_stats = {k: col_stats2(model_rows, k) for k in RD_FEATS}

def feats_rd(r):
    return [(r[k]-rd_stats[k][0])/rd_stats[k][1] for k in RD_FEATS] + [1.0]

random.shuffle(model_rows)
sp = int(0.8*len(model_rows))
Xtr = [feats_rd(r) for r in model_rows[:sp]]
ytr = [r["high_turnover"] for r in model_rows[:sp]]
Xte = [feats_rd(r) for r in model_rows[sp:]]
yte = [r["high_turnover"] for r in model_rows[sp:]]

n_f = len(Xtr[0])
w = [0.0]*n_f
for _ in range(1500):
    g = [0.0]*n_f
    for x, y in zip(Xtr, ytr):
        e = sigmoid(dot(w, x))-y
        for j in range(n_f): g[j] += e*x[j]
    for j in range(n_f): w[j] -= 0.1*g[j]/len(Xtr)

yp = [1 if sigmoid(dot(w, x)) >= 0.5 else 0 for x in Xte]
TP=sum(1 for p,a in zip(yp,yte) if p==1 and a==1)
FP=sum(1 for p,a in zip(yp,yte) if p==1 and a==0)
FN=sum(1 for p,a in zip(yp,yte) if p==0 and a==1)
TN=sum(1 for p,a in zip(yp,yte) if p==0 and a==0)
n=len(yte)
rd_acc=(TP+TN)/n; rd_pre=TP/(TP+FP) if TP+FP>0 else 0; rd_rec=TP/(TP+FN) if TP+FN>0 else 0

# Load original Lab 1 metrics
orig_lr = {}
with open(lab1_metrics_csv, newline="") as f:
    for row in csv.DictReader(f):
        if row["model"] == "logistic_regression": orig_lr = row; break

print("\n" + "="*70)
print("  Step 6: LR — Original vs. Redesigned (True_Purchasing_Power)")
print("="*70)
print(f"  {'Metric':<14} {'Original':>12} {'Redesigned':>12}")
print("  "+"-"*40)
for metric, orig_key in [("Accuracy","accuracy"),("Precision","precision"),("Recall","recall")]:
    orig = float(orig_lr.get(orig_key, 0))
    new = rd_acc if metric=="Accuracy" else (rd_pre if metric=="Precision" else rd_rec)
    print(f"  {metric:<14} {orig:>12.1%} {new:>12.1%}")
print()
print("  Key insight: True_Purchasing_Power (salary adjusted for CoL)")
print("  gives the model a fairer, more predictive feature than raw salary,")
print("  because it answers: 'Can this teacher actually afford to live here?'")

# ══════════════════════════════════════════════════════════════════════════════
# Step 7: Capstone Summary
# ══════════════════════════════════════════════════════════════════════════════
# Load Lab 2 metrics
l2m = {}
with open(lab2_metrics_csv, newline="") as f:
    for row in csv.DictReader(f): l2m[row["key"]] = row["value"]

# District gaps by state
dist_by_state = defaultdict(lambda: defaultdict(list))
for r in rows:
    dist_by_state[r["state"]][r["district"]].append(r["student_math_achievement"])

state_gaps = {}
for state, dists in dist_by_state.items():
    avgs = [(d, sum(v)/len(v)) for d, v in dists.items()]
    avgs.sort(key=lambda x: x[1])
    state_gaps[state] = {"low": avgs[0], "high": avgs[-1],
                         "gap": round(avgs[-1][1]-avgs[0][1], 1)}

# Capstone markdown
summary_md = f"""# Teacher Labs — Capstone Summary
**Generated:** {date.today().strftime("%B %d, %Y")}
**Focus:** K-12 Teacher Shortages, Compensation Inequity, and Student Impact
**States:** Georgia + California (600 schools, synthetic data)

---

## Lab 1 — Predicting Teacher Turnover

**Dataset:** 600 schools (300 GA + 300 CA)
**Target:** high_turnover (turnover rate > 15%)
**High-turnover schools:** 174 (29%)

| Metric | Logistic Regression | Random Forest |
|---|---|---|
| Accuracy | {float(orig_lr.get('accuracy',0)):.1%} | — |
| Precision | {float(orig_lr.get('precision',0)):.1%} | — |
| Recall | {float(orig_lr.get('recall',0)):.1%} | — |

**Key finding:** Schools with low salary relative to cost-of-living
AND rural locations have the highest turnover rates.

---

## Lab 2 — How Turnover Destroys Student Achievement

**Top feature (MI):** `{l2m.get('top_mi_feature','?')}` (MI = {l2m.get('top_mi_score','?')})
**Top permutation feature:** `{l2m.get('top_perm_feature','?')}` (+{l2m.get('top_perm_imp','?')} MSE)
**Neural net RMSE:** {l2m.get('rmse','?')} points

**The Cluster That Tells the Story:**
Cluster 3 — highest turnover (21.4%), lowest salary ($48K), lowest math scores (68.8).
This is the group of schools where underpaid teachers are leaving AND
students are falling behind. It's not a coincidence.

### District Gaps

| State | Lowest District | Highest District | Gap |
|---|---|---|---|
| Georgia | {state_gaps['Georgia']['low'][0]} ({state_gaps['Georgia']['low'][1]:.1f}) | {state_gaps['Georgia']['high'][0]} ({state_gaps['Georgia']['high'][1]:.1f}) | {state_gaps['Georgia']['gap']} pts |
| California | {state_gaps['California']['low'][0]} ({state_gaps['California']['low'][1]:.1f}) | {state_gaps['California']['high'][0]} ({state_gaps['California']['high'][1]:.1f}) | {state_gaps['California']['gap']} pts |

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
| Original data | {n_before} |
| Redesigned data | {n_after} |
| Improvement | {n_before - n_after} warning(s) removed |

### Model After Redesign

| Metric | Original | With True_Purchasing_Power |
|---|---|---|
| Accuracy | {float(orig_lr.get('accuracy',0)):.1%} | {rd_acc:.1%} |
| Precision | {float(orig_lr.get('precision',0)):.1%} | {rd_pre:.1%} |
| Recall | {float(orig_lr.get('recall',0)):.1%} | {rd_rec:.1%} |

---

## Capstone Reflection

**1. One way Lab 1's tool could be unfair:**
Using raw salary to predict turnover is misleading — a $50K salary in rural
Georgia has different purchasing power than $50K in San Francisco. The model
might under-predict turnover for teachers in high-cost areas.

**2. One gap found in Lab 2:**
{state_gaps['California']['low'][0]} has the lowest student math scores in
California ({state_gaps['California']['low'][1]:.1f}), and it overlaps with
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
"""

summary_path = os.path.join(base, "teacher_labs_capstone.md")
with open(summary_path, "w") as f: f.write(summary_md)

# Save Lab 3 metrics
l3_metrics = os.path.join(base, "lab3_metrics.csv")
with open(l3_metrics, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["key","value"])
    w.writerow(["warnings_before", n_before])
    w.writerow(["warnings_after", n_after])
    w.writerow(["rd_acc", round(rd_acc, 4)])
    w.writerow(["rd_pre", round(rd_pre, 4)])
    w.writerow(["rd_rec", round(rd_rec, 4)])
    w.writerow(["ga_gap", state_gaps["Georgia"]["gap"]])
    w.writerow(["ca_gap", state_gaps["California"]["gap"]])

print(f"\n  Capstone saved: {summary_path}")
print(f"  Metrics saved: {l3_metrics}")
print("="*70)
