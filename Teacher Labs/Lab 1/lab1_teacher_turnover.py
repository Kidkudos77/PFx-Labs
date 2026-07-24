"""
Teacher Labs — Lab 1: Predicting Teacher Turnover
=================================================
Generates a 600-school synthetic dataset across two states (Georgia & California)
focused on teacher compensation and turnover — the core crisis driving K-12 shortages.

Columns:
  school_id              : unique identifier
  state                  : Georgia or California
  regional_cost_of_living: index (1.0 = national average)
  average_teacher_salary : annual salary ($)
  rural_or_urban         : rural / suburban / urban
  years_experience_avg   : average years of teacher experience at the school
  student_teacher_ratio  : students per teacher
  teacher_turnover_rate  : target variable (0-1, proportion leaving per year)
  student_math_achievement: standardized math score (0-100)

Pipeline:
  1. Generate synthetic dataset (300 GA + 300 CA schools)
  2. Median imputation on missing values
  3. Logistic Regression (predict high_turnover: rate > 0.20)
  4. Random Forest comparison
  5. Turnover entropy (volatility across 6 semesters)
"""

import csv, math, os, random
random.seed(42)

base = os.path.dirname(os.path.abspath(__file__))

def clamp(v, lo, hi): return max(lo, min(hi, v))
def normal(mu, sigma, lo=None, hi=None):
    for _ in range(300):
        u1 = random.random() or 1e-10; u2 = random.random()
        z = math.sqrt(-2*math.log(u1)) * math.cos(2*math.pi*u2)
        v = mu + sigma*z
        if (lo is None or v >= lo) and (hi is None or v <= hi):
            return v
    return clamp(mu, lo or mu-3*sigma, hi or mu+3*sigma)

# ── State profiles ────────────────────────────────────────────────────────────
# Georgia: lower cost of living, lower salaries, more rural
# California: higher cost of living, higher nominal salaries, more urban
PROFILES = {
    "Georgia": {
        "col_mu": 0.88, "col_sd": 0.10,  # cost of living index
        "sal_base": 42000, "sal_range": 18000,
        "rural_weights": [0.40, 0.35, 0.25],  # rural, suburban, urban
    },
    "California": {
        "col_mu": 1.25, "col_sd": 0.15,
        "sal_base": 55000, "sal_range": 25000,
        "rural_weights": [0.20, 0.35, 0.45],
    },
}

MISSING_RATE = 0.06  # ~6% missing in salary and experience columns

rows = []
for state, prof in PROFILES.items():
    for i in range(300):
        school_id = f"{'GA' if state=='Georgia' else 'CA'}{i+1:04d}"

        # Cost of living
        col = round(normal(prof["col_mu"], prof["col_sd"], 0.5, 2.0), 3)

        # Rural/suburban/urban
        rw = prof["rural_weights"]
        r = random.random()
        if r < rw[0]: locale = "rural"
        elif r < rw[0]+rw[1]: locale = "suburban"
        else: locale = "urban"

        # Salary — lower in rural, higher in urban, scaled by cost of living
        locale_adj = {"rural": -5000, "suburban": 0, "urban": 6000}[locale]
        salary = round(normal(prof["sal_base"] + locale_adj + col*5000,
                              prof["sal_range"]*0.3, 28000, 110000))

        # Experience — rural schools tend to have less experienced teachers
        exp_mu = {"rural": 7, "suburban": 11, "urban": 13}[locale]
        experience = round(normal(exp_mu, 3, 1, 35), 1)

        # Student-teacher ratio — higher in underfunded areas
        str_mu = {"rural": 22, "suburban": 18, "urban": 20}[locale]
        st_ratio = round(normal(str_mu, 4, 8, 40), 1)

        # Teacher turnover rate — the TARGET
        # Driven by: low salary relative to CoL, rural isolation, low experience
        purchasing_power = salary / (col * 50000)  # normalized
        turnover_score = (
            -2.2
            + (1 - purchasing_power) * 2.2    # low purchasing power → high turnover
            + (1 if locale == "rural" else 0) * 0.35
            + (1 - experience/35) * 1.0       # less experience → higher turnover
            + (st_ratio / 40) * 0.5           # overcrowded → higher turnover
        )
        turnover_prob = 1 / (1 + math.exp(-turnover_score))
        turnover_rate = round(clamp(normal(turnover_prob * 0.45, 0.06, 0.03, 0.55), 0.03, 0.55), 4)

        # Student math achievement — inversely related to turnover
        ach_base = 75 - turnover_rate * 40 + experience * 0.5
        math_ach = round(clamp(normal(ach_base, 8, 0, 100), 0, 100), 1)

        # Introduce missing values
        sal_val = None if random.random() < MISSING_RATE else salary
        exp_val = None if random.random() < MISSING_RATE else experience

        rows.append({
            "school_id": school_id,
            "state": state,
            "regional_cost_of_living": col,
            "average_teacher_salary": sal_val,
            "rural_or_urban": locale,
            "years_experience_avg": exp_val,
            "student_teacher_ratio": st_ratio,
            "teacher_turnover_rate": turnover_rate,
            "student_math_achievement": math_ach,
        })

# ── Save raw dataset ──────────────────────────────────────────────────────────
FIELDS = ["school_id","state","regional_cost_of_living","average_teacher_salary",
          "rural_or_urban","years_experience_avg","student_teacher_ratio",
          "teacher_turnover_rate","student_math_achievement"]

raw_path = os.path.join(base, "schools_raw.csv")
with open(raw_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)

# ── Step 2: Median Imputation ─────────────────────────────────────────────────
sal_vals = sorted(r["average_teacher_salary"] for r in rows if r["average_teacher_salary"] is not None)
exp_vals = sorted(r["years_experience_avg"]   for r in rows if r["years_experience_avg"]   is not None)
sal_median = sal_vals[len(sal_vals)//2]
exp_median = exp_vals[len(exp_vals)//2]

sal_missing = sum(1 for r in rows if r["average_teacher_salary"] is None)
exp_missing = sum(1 for r in rows if r["years_experience_avg"] is None)

for r in rows:
    if r["average_teacher_salary"] is None: r["average_teacher_salary"] = sal_median
    if r["years_experience_avg"]   is None: r["years_experience_avg"]   = exp_median

clean_path = os.path.join(base, "schools_clean.csv")
with open(clean_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)

# ── Step 3 & 4: Classification Models ─────────────────────────────────────────
# Target: high_turnover = 1 if turnover_rate > 0.20
HIGH_TURNOVER_THRESHOLD = 0.15

def sigmoid(z): return 1/(1+math.exp(-max(-500,min(500,z))))
def dot(w,x): return sum(wi*xi for wi,xi in zip(w,x))

model_rows = list(rows)  # all rows cleaned now
for r in model_rows:
    r["high_turnover"] = 1 if r["teacher_turnover_rate"] > HIGH_TURNOVER_THRESHOLD else 0
    r["_salary"] = float(r["average_teacher_salary"])
    r["_col"]    = float(r["regional_cost_of_living"])
    r["_exp"]    = float(r["years_experience_avg"])
    r["_str"]    = float(r["student_teacher_ratio"])
    r["_rural"]  = 1.0 if r["rural_or_urban"] == "rural" else 0.0
    r["_urban"]  = 1.0 if r["rural_or_urban"] == "urban" else 0.0

FEAT_KEYS = ["_salary","_col","_exp","_str","_rural","_urban"]

def col_stats(data, key):
    vals = [r[key] for r in data]; mu = sum(vals)/len(vals)
    sd = math.sqrt(sum((v-mu)**2 for v in vals)/len(vals)) or 1e-8
    return mu, sd

stats = {k: col_stats(model_rows, k) for k in FEAT_KEYS}

def feats_lr(r):
    return [(r[k]-stats[k][0])/stats[k][1] for k in FEAT_KEYS] + [1.0]

random.shuffle(model_rows)
split = int(0.8*len(model_rows))
train, test = model_rows[:split], model_rows[split:]

Xtr = [feats_lr(r) for r in train]; ytr = [r["high_turnover"] for r in train]
Xte = [feats_lr(r) for r in test];  yte = [r["high_turnover"] for r in test]

# Logistic Regression
n_f = len(Xtr[0])
wlr = [0.0]*n_f
for _ in range(1500):
    g = [0.0]*n_f
    for x,y in zip(Xtr,ytr):
        e = sigmoid(dot(wlr,x))-y
        for j in range(n_f): g[j]+=e*x[j]
    for j in range(n_f): wlr[j]-=0.1*g[j]/len(Xtr)

yp_lr = [1 if sigmoid(dot(wlr,x))>=0.5 else 0 for x in Xte]

def metrics(yp,ya):
    TP=sum(1 for p,a in zip(yp,ya) if p==1 and a==1)
    FP=sum(1 for p,a in zip(yp,ya) if p==1 and a==0)
    FN=sum(1 for p,a in zip(yp,ya) if p==0 and a==1)
    TN=sum(1 for p,a in zip(yp,ya) if p==0 and a==0)
    n=len(ya)
    return {"acc":(TP+TN)/n,"pre":TP/(TP+FP) if TP+FP>0 else 0,
            "rec":TP/(TP+FN) if TP+FN>0 else 0,"TP":TP,"FP":FP,"FN":FN,"TN":TN}

lr_m = metrics(yp_lr, yte)

# Random Forest
def feats_rf(r): return [r["_salary"],r["_col"],r["_exp"],r["_str"],r["_rural"],r["_urban"]]
def gini(labels):
    n=len(labels)
    if n==0: return 0
    p=sum(labels)/n; return 1-p**2-(1-p)**2
def best_split(X,y,fi_list):
    best_g,best_f,best_t=-1,None,None; pg=gini(y); n=len(y)
    for fi in fi_list:
        vals=sorted(set(x[fi] for x in X))
        for i in range(len(vals)-1):
            th=(vals[i]+vals[i+1])/2
            ly=[y[k] for k in range(n) if X[k][fi]<=th]
            ry=[y[k] for k in range(n) if X[k][fi]>th]
            if not ly or not ry: continue
            g=pg-(len(ly)/n*gini(ly)+len(ry)/n*gini(ry))
            if g>best_g: best_g,best_f,best_t=g,fi,th
    if best_f is None: return None
    lm=[i for i in range(n) if X[i][best_f]<=best_t]
    rm=[i for i in range(n) if X[i][best_f]>best_t]
    return best_f,best_t,lm,rm
def build_tree(X,y,fi,md,ms):
    if len(y)<ms or md==0 or len(set(y))==1: return int(round(sum(y)/len(y)))
    r=best_split(X,y,fi)
    if r is None: return int(round(sum(y)/len(y)))
    f,t,li,ri=r
    return {"f":f,"t":t,
            "l":build_tree([X[i] for i in li],[y[i] for i in li],fi,md-1,ms),
            "r":build_tree([X[i] for i in ri],[y[i] for i in ri],fi,md-1,ms)}
def pred_tree(node,x):
    if isinstance(node,int): return node
    return pred_tree(node["l"],x) if x[node["f"]]<=node["t"] else pred_tree(node["r"],x)

Xtr_rf=[feats_rf(r) for r in train]; Xte_rf=[feats_rf(r) for r in test]
trees=[]
for _ in range(100):
    idx=[random.randint(0,len(Xtr_rf)-1) for _ in range(len(Xtr_rf))]
    Xb=[Xtr_rf[i] for i in idx]; yb=[ytr[i] for i in idx]
    fi=random.sample(range(6),3)
    trees.append(build_tree(Xb,yb,fi,7,5))

yp_rf=[1 if sum(pred_tree(t,x) for t in trees)>len(trees)/2 else 0 for x in Xte_rf]
rf_m = metrics(yp_rf, yte)

# ── Step 5: Turnover Entropy ──────────────────────────────────────────────────
# Simulate 6 semesters of turnover rates per school, bucket into 5 bands
SEMESTERS = 6; BUCKETS = 5
def bucket(r):
    if r < 0.10: return 0
    elif r < 0.20: return 1
    elif r < 0.30: return 2
    elif r < 0.40: return 3
    return 4

def entropy(counts):
    total = sum(counts)
    if total == 0: return 0.0
    h = 0.0
    for c in counts:
        if c > 0: p = c/total; h -= p*math.log(p)
    return h

for r in rows:
    base_rate = r["teacher_turnover_rate"]
    counts = [0]*BUCKETS
    for _ in range(SEMESTERS):
        sem_rate = clamp(normal(base_rate, 0.08, 0, 1), 0, 1)
        counts[bucket(sem_rate)] += 1
    r["turnover_entropy"] = round(entropy(counts), 4)

# ── Save final dataset with entropy ──────────────────────────────────────────
final_fields = FIELDS + ["turnover_entropy"]
final_path = os.path.join(base, "schools_with_entropy.csv")
with open(final_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=final_fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)

# ── Print results ─────────────────────────────────────────────────────────────
n_high = sum(1 for r in rows if r["teacher_turnover_rate"] > HIGH_TURNOVER_THRESHOLD)
n_ga = sum(1 for r in rows if r["state"]=="Georgia")
n_ca = sum(1 for r in rows if r["state"]=="California")
ent_vals = [r["turnover_entropy"] for r in rows]

print("="*68)
print("  Teacher Labs — Lab 1: Predicting Teacher Turnover")
print("="*68)
print(f"  Schools: {len(rows)} ({n_ga} Georgia + {n_ca} California)")
print(f"  High turnover (>{HIGH_TURNOVER_THRESHOLD*100:.0f}%): "
      f"{n_high} ({n_high/len(rows)*100:.1f}%)")
print(f"  Missing imputed: salary={sal_missing}, experience={exp_missing}")
print(f"  Salary median: ${sal_median:,.0f}  |  Exp median: {exp_median:.1f} yrs")
print()
print(f"  {'Metric':<12} {'Logistic Reg':>14} {'Random Forest':>15}")
print("  "+"-"*44)
print(f"  {'Accuracy':<12} {lr_m['acc']:>14.1%} {rf_m['acc']:>15.1%}")
print(f"  {'Precision':<12} {lr_m['pre']:>14.1%} {rf_m['pre']:>15.1%}")
print(f"  {'Recall':<12} {lr_m['rec']:>14.1%} {rf_m['rec']:>15.1%}")
print()
print(f"  Turnover entropy: min={min(ent_vals):.4f} max={max(ent_vals):.4f} "
      f"mean={sum(ent_vals)/len(ent_vals):.4f}")
print()
print(f"  Outputs: {raw_path}")
print(f"           {clean_path}")
print(f"           {final_path}")
print("="*68)

# Save metrics for later steps
met_path = os.path.join(base, "lab1_metrics.csv")
with open(met_path, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["model","accuracy","precision","recall"])
    w.writerow(["logistic_regression",round(lr_m["acc"],4),round(lr_m["pre"],4),round(lr_m["rec"],4)])
    w.writerow(["random_forest",round(rf_m["acc"],4),round(rf_m["pre"],4),round(rf_m["rec"],4)])
