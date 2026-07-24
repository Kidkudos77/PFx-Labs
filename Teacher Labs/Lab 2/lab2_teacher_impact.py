"""
Teacher Labs — Lab 2: Mapping the Student Impact
=================================================
Uses Lab 1's school dataset to show how teacher turnover destroys student outcomes.

Pipeline:
  1. Add district names + coordinates for mapping
  2. Feature ranking (MI) — which teacher metrics best predict student_math_achievement
  3. Neural network predicting student_math_achievement from teacher metrics
  4. K-Means clustering — find schools where low pay + high turnover + low scores overlap
  5. Permutation importance — which column the NN relies on most
  6. Interactive maps (GA + CA) showing the turnover-achievement relationship
"""

import csv, math, os, random
from collections import defaultdict
random.seed(42)

base = os.path.dirname(os.path.abspath(__file__))
lab1_csv = os.path.join(base, "..", "Lab 1", "schools_with_entropy.csv")

# ── District definitions ──────────────────────────────────────────────────────
GA_DISTRICTS = [
    {"name": "Metro Atlanta", "lat": 33.749, "lon": -84.388},
    {"name": "Coastal Savannah", "lat": 32.083, "lon": -81.099},
    {"name": "Central Georgia", "lat": 32.540, "lon": -82.910},
    {"name": "South Georgia", "lat": 31.200, "lon": -83.500},
    {"name": "North Georgia", "lat": 34.296, "lon": -83.824},
]
CA_DISTRICTS = [
    {"name": "LA Metro", "lat": 34.052, "lon": -118.243},
    {"name": "Bay Area", "lat": 37.774, "lon": -122.419},
    {"name": "Central Valley", "lat": 36.737, "lon": -119.787},
    {"name": "Sacramento Region", "lat": 38.581, "lon": -121.494},
    {"name": "San Diego County", "lat": 32.716, "lon": -117.161},
]

# ── Step 1: Load and add district info ────────────────────────────────────────
rows = []
with open(lab1_csv, newline="") as f:
    for r in csv.DictReader(f):
        state = r["state"]
        dists = GA_DISTRICTS if state == "Georgia" else CA_DISTRICTS
        d = random.choice(dists)
        r["district"] = d["name"]
        r["lat"] = d["lat"]
        r["lon"] = d["lon"]
        # Ensure numeric types
        r["average_teacher_salary"] = float(r["average_teacher_salary"])
        r["regional_cost_of_living"] = float(r["regional_cost_of_living"])
        r["years_experience_avg"] = float(r["years_experience_avg"])
        r["student_teacher_ratio"] = float(r["student_teacher_ratio"])
        r["teacher_turnover_rate"] = float(r["teacher_turnover_rate"])
        r["student_math_achievement"] = float(r["student_math_achievement"])
        r["turnover_entropy"] = float(r["turnover_entropy"])
        rows.append(r)

lab2_csv = os.path.join(base, "schools_lab2.csv")
l2_fields = ["school_id","state","district","regional_cost_of_living",
             "average_teacher_salary","rural_or_urban","years_experience_avg",
             "student_teacher_ratio","teacher_turnover_rate",
             "student_math_achievement","turnover_entropy","lat","lon"]
with open(lab2_csv, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=l2_fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)

# ── Step 2: Feature Ranking (MI → student_math_achievement) ───────────────────
# Discretize target into 10 bins for MI computation
y_raw = [r["student_math_achievement"] for r in rows]
y_lo, y_hi = min(y_raw), max(y_raw)
def bin_y(v): return min(int((v - y_lo) / ((y_hi - y_lo) or 1) * 10), 9)
y_binned = [bin_y(v) for v in y_raw]

FEATURES = [
    ("teacher_turnover_rate", lambda r: r["teacher_turnover_rate"], 10),
    ("average_teacher_salary", lambda r: r["average_teacher_salary"], 10),
    ("regional_cost_of_living", lambda r: r["regional_cost_of_living"], 10),
    ("years_experience_avg", lambda r: r["years_experience_avg"], 10),
    ("student_teacher_ratio", lambda r: r["student_teacher_ratio"], 10),
    ("turnover_entropy", lambda r: r["turnover_entropy"], 10),
]

def discretize(vals, nb):
    lo, hi = min(vals), max(vals); span = (hi - lo) or 1e-8
    return [min(int((v - lo) / span * nb), nb - 1) for v in vals]

def mutual_info(xb, yb):
    n = len(yb); jt = defaultdict(int); cx = defaultdict(int); cy = defaultdict(int)
    for xi, yi in zip(xb, yb):
        jt[(xi, yi)] += 1; cx[xi] += 1; cy[yi] += 1
    mi = 0.0
    for (xi, yi), c in jt.items():
        pxy = c / n; px = cx[xi] / n; py = cy[yi] / n
        if pxy > 0 and px > 0 and py > 0:
            mi += pxy * math.log(pxy / (px * py))
    return max(0.0, mi)

rankings = []
for name, ext, nb in FEATURES:
    raw = [ext(r) for r in rows]
    rankings.append((name, mutual_info(discretize(raw, nb), y_binned)))
rankings.sort(key=lambda x: -x[1])

# ── Step 3: Neural Network (predict student_math_achievement) ─────────────────
FEAT_KEYS = ["teacher_turnover_rate","average_teacher_salary",
             "regional_cost_of_living","years_experience_avg",
             "student_teacher_ratio","turnover_entropy"]

def col_mu_sd(data, key):
    vals = [r[key] for r in data]; mu = sum(vals)/len(vals)
    sd = math.sqrt(sum((v-mu)**2 for v in vals)/len(vals)) or 1e-8
    return mu, sd

stats = {k: col_mu_sd(rows, k) for k in FEAT_KEYS}
tgt_mu, tgt_sd = col_mu_sd(rows, "student_math_achievement")

def std_x(r): return [(r[k] - stats[k][0]) / stats[k][1] for k in FEAT_KEYS]
def std_y(v): return (v - tgt_mu) / tgt_sd
def inv_y(v): return v * tgt_sd + tgt_mu
def relu(x): return max(0.0, x)
def relu_d(x): return 1.0 if x > 0 else 0.0

def xavier(fi, fo):
    lim = math.sqrt(6/(fi+fo))
    return [[random.uniform(-lim, lim) for _ in range(fi)] for _ in range(fo)]

random.shuffle(rows)
sp = int(0.8 * len(rows))
train_rows, test_rows = rows[:sp], rows[sp:]

Xtr = [std_x(r) for r in train_rows]
ytr = [std_y(r["student_math_achievement"]) for r in train_rows]
Xte = [std_x(r) for r in test_rows]
yte = [r["student_math_achievement"] for r in test_rows]

W1 = xavier(6, 16); b1 = [0.0]*16
W2 = xavier(16, 8); b2 = [0.0]*8
W3 = xavier(8, 1);  b3 = [0.0]
CLIP = 1.0

def forward(x):
    z1 = [sum(W1[j][i]*x[i] for i in range(6))+b1[j] for j in range(16)]
    a1 = [relu(v) for v in z1]
    z2 = [sum(W2[j][i]*a1[i] for i in range(16))+b2[j] for j in range(8)]
    a2 = [relu(v) for v in z2]
    out = sum(W3[0][i]*a2[i] for i in range(8))+b3[0]
    return a1, z1, a2, z2, out

def backprop(x, yt, lr=0.001):
    a1, z1, a2, z2, out = forward(x)
    d_out = max(-CLIP, min(CLIP, out - yt))
    for i in range(8): W3[0][i] -= lr*d_out*a2[i]
    b3[0] -= lr*d_out
    d2 = [max(-CLIP, min(CLIP, relu_d(z2[j])*W3[0][j]*d_out)) for j in range(8)]
    for j in range(8):
        for i in range(16): W2[j][i] -= lr*d2[j]*a1[i]
        b2[j] -= lr*d2[j]
    d1 = [max(-CLIP, min(CLIP, relu_d(z1[j])*sum(W2[k][j]*d2[k] for k in range(8)))) for j in range(16)]
    for j in range(16):
        for i in range(6): W1[j][i] -= lr*d1[j]*x[i]
        b1[j] -= lr*d1[j]

print("  Training neural network (400 epochs on 600 schools)...")
for _ in range(400):
    idx = list(range(len(Xtr))); random.shuffle(idx)
    for i in idx: backprop(Xtr[i], ytr[i])

preds = [inv_y(forward(x)[4]) for x in Xte]
mse = sum((p-a)**2 for p, a in zip(preds, yte)) / len(yte)
rmse = math.sqrt(mse)

# ── Step 4: K-Means Clustering ────────────────────────────────────────────────
KM_KEYS = ["teacher_turnover_rate","average_teacher_salary",
           "student_math_achievement","years_experience_avg"]
km_stats = {k: col_mu_sd(rows, k) for k in KM_KEYS}
def std_km(r): return [(r[k]-km_stats[k][0])/km_stats[k][1] for k in KM_KEYS]

X_km = [std_km(r) for r in rows]
K, d_km = 4, len(KM_KEYS)

def dist2(a, b): return sum((ai-bi)**2 for ai, bi in zip(a, b))

centers = [random.choice(X_km)]
for _ in range(K-1):
    ds = [min(dist2(x, c) for c in centers) for x in X_km]
    total = sum(ds); rv = random.uniform(0, total); run = 0
    for x, dd in zip(X_km, ds):
        run += dd
        if run >= rv: centers.append(x); break
    else: centers.append(X_km[-1])
centers = [list(c) for c in centers]

for _ in range(100):
    labels = [min(range(K), key=lambda k: dist2(x, centers[k])) for x in X_km]
    new_c = []
    for ki in range(K):
        mb = [X_km[i] for i in range(len(X_km)) if labels[i] == ki]
        new_c.append([sum(m[j] for m in mb)/len(mb) for j in range(d_km)] if mb else centers[ki])
    if new_c == centers: break
    centers = new_c

for r, lbl in zip(rows, labels): r["cluster"] = lbl

cluster_data = defaultdict(list)
for r in rows: cluster_data[r["cluster"]].append(r)

# ── Step 5: Permutation Importance ────────────────────────────────────────────
random.seed(99)
X_te_std = [std_x(r) for r in test_rows]
y_te_raw = [r["student_math_achievement"] for r in test_rows]

def mse_fn(preds, actuals):
    return sum((p-a)**2 for p, a in zip(preds, actuals)) / len(actuals)

bl_preds = [inv_y(forward(x)[4]) for x in X_te_std]
bl_mse = mse_fn(bl_preds, y_te_raw)

importances = {}
for fi, feat in enumerate(FEAT_KEYS):
    deltas = []
    for _ in range(10):
        col = [x[fi] for x in X_te_std]; random.shuffle(col)
        Xp = [x[:fi]+[col[i]]+x[fi+1:] for i, x in enumerate(X_te_std)]
        deltas.append(mse_fn([inv_y(forward(x)[4]) for x in Xp], y_te_raw) - bl_mse)
    importances[feat] = sum(deltas) / len(deltas)

sorted_imp = sorted(importances.items(), key=lambda x: -x[1])

# ── Step 6: Build HTML Maps (GA + CA) ─────────────────────────────────────────
def build_map(state_rows, state_name, center_lat, center_lon, zoom):
    dist_data = defaultdict(lambda: {"scores":[],"turnover":[],"salary":[],
                                      "lat":None,"lon":None,"n":0})
    for r in state_rows:
        d = r["district"]
        dist_data[d]["scores"].append(r["student_math_achievement"])
        dist_data[d]["turnover"].append(r["teacher_turnover_rate"])
        dist_data[d]["salary"].append(r["average_teacher_salary"])
        dist_data[d]["lat"] = r["lat"]; dist_data[d]["lon"] = r["lon"]
        dist_data[d]["n"] += 1

    markers = ""
    legend_rows = ""
    all_avgs = []
    for name, info in sorted(dist_data.items(), key=lambda x: sum(x[1]["scores"])/len(x[1]["scores"])):
        avg_s = sum(info["scores"])/len(info["scores"])
        avg_t = sum(info["turnover"])/len(info["turnover"])
        avg_sal = sum(info["salary"])/len(info["salary"])
        all_avgs.append(avg_s)
        # Color: red=low score, green=high score
        t = (avg_s - 40) / 40 if avg_s > 40 else 0
        t = min(1, max(0, t))
        rr = int(220*(1-t)); gg = int(180*t)
        color = f"#{rr:02x}{gg:02x}00"
        popup = (f"{name}<br><b>Avg Math: {avg_s:.1f}</b><br>"
                 f"Avg Turnover: {avg_t*100:.1f}%<br>"
                 f"Avg Salary: ${avg_sal:,.0f}<br>"
                 f"Schools: {info['n']}")
        radius = 15000 + int(t * 15000)
        markers += (f"L.circle([{info['lat']},{info['lon']}],"
                    f"{{color:'{color}',fillColor:'{color}',fillOpacity:0.7,"
                    f"radius:{radius},weight:2}}).bindPopup(\"{popup}\").addTo(map);\n"
                    f"L.marker([{info['lat']},{info['lon']}]).bindPopup(\"{popup}\").addTo(map);\n")
        legend_rows += (f"<tr><td><span style='background:{color};display:inline-block;"
                        f"width:14px;height:14px;border-radius:50%;'></span> {name}</td>"
                        f"<td>{avg_s:.1f}</td><td>{avg_t*100:.1f}%</td>"
                        f"<td>${avg_sal:,.0f}</td><td>{info['n']}</td></tr>")

    return f"""<!DOCTYPE html><html><head><meta charset="UTF-8">
<title>{state_name} — Teacher Turnover Map</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>body{{font-family:Arial,sans-serif;margin:0;background:#f4f6f8;}}
h2{{text-align:center;color:#2c3e50;padding:16px 0 4px;}}
.sub{{text-align:center;color:#666;font-size:.9em;margin-bottom:12px;}}
#map{{height:450px;width:90%;margin:0 auto;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.2);}}
.panel{{max-width:800px;margin:20px auto;background:white;border-radius:8px;padding:20px;}}
table{{border-collapse:collapse;width:100%;}}th,td{{border:1px solid #ddd;padding:8px;}}
th{{background:#2c3e50;color:white;}}tr:nth-child(even){{background:#f9f9f9;}}</style></head>
<body><h2>{state_name} — Teacher Turnover & Student Achievement</h2>
<p class="sub">Green = higher student scores. Red = lower scores. Click for details.</p>
<div id="map"></div>
<div class="panel"><table><tr><th>District</th><th>Avg Math</th><th>Avg Turnover</th><th>Avg Salary</th><th>Schools</th></tr>
{legend_rows}</table></div>
<script>var map=L.map('map').setView([{center_lat},{center_lon}],{zoom});
L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',
{{attribution:'© OpenStreetMap'}}).addTo(map);
{markers}</script></body></html>"""

ga_rows = [r for r in rows if r["state"] == "Georgia"]
ca_rows = [r for r in rows if r["state"] == "California"]

ga_map = build_map(ga_rows, "Georgia", 32.8, -83.6, 7)
ca_map = build_map(ca_rows, "California", 36.5, -119.5, 6)

ga_map_path = os.path.join(base, "ga_turnover_map.html")
ca_map_path = os.path.join(base, "ca_turnover_map.html")
with open(ga_map_path, "w") as f: f.write(ga_map)
with open(ca_map_path, "w") as f: f.write(ca_map)

# ── Save clustered data + print results ───────────────────────────────────────
clustered_path = os.path.join(base, "schools_clustered.csv")
cl_fields = l2_fields + ["cluster"]
with open(clustered_path, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cl_fields, extrasaction="ignore")
    w.writeheader(); w.writerows(rows)

# Save metrics
metrics_path = os.path.join(base, "lab2_metrics.csv")
with open(metrics_path, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["key","value"])
    w.writerow(["mse", round(mse, 2)]); w.writerow(["rmse", round(rmse, 2)])
    w.writerow(["top_mi_feature", rankings[0][0]])
    w.writerow(["top_mi_score", round(rankings[0][1], 4)])
    w.writerow(["top_perm_feature", sorted_imp[0][0]])
    w.writerow(["top_perm_imp", round(sorted_imp[0][1], 2)])

print("="*68)
print("  Teacher Labs — Lab 2: Mapping the Student Impact")
print("="*68)
print(f"\n  Feature Rankings (→ student_math_achievement):")
max_mi = rankings[0][1] or 1
for rank, (name, mi) in enumerate(rankings, 1):
    bar = "█" * int(mi / max_mi * 25)
    print(f"    {rank}. {name:<28} {mi:.4f}  {bar}")

print(f"\n  Neural Network: MSE={mse:.2f}  RMSE={rmse:.2f} pts")

print(f"\n  K-Means Clusters (K=4):")
print(f"  {'Cluster':>8} {'Size':>6} {'Avg Math':>9} {'Turnover%':>10} {'Salary':>10}")
for k in sorted(cluster_data.keys(),
                key=lambda k: -sum(r["student_math_achievement"]
                                   for r in cluster_data[k])/len(cluster_data[k])):
    mb = cluster_data[k]; n = len(mb)
    avg_m = sum(r["student_math_achievement"] for r in mb) / n
    avg_t = sum(r["teacher_turnover_rate"] for r in mb) / n * 100
    avg_s = sum(r["average_teacher_salary"] for r in mb) / n
    print(f"  {k:>8} {n:>6} {avg_m:>9.1f} {avg_t:>9.1f}% ${avg_s:>9,.0f}")

print(f"\n  Permutation Importance:")
max_imp = sorted_imp[0][1] or 1
for feat, imp in sorted_imp:
    bar = "█" * int(imp / max_imp * 25)
    print(f"    {feat:<28} {imp:>8.2f}  {bar}")

print(f"\n  Maps saved:")
print(f"    {ga_map_path}")
print(f"    {ca_map_path}")
print(f"  Clustered data: {clustered_path}")
print("="*68)
