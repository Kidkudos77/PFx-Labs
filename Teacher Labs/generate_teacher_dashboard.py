"""
Teacher Labs — Dashboard & Comparison Report Generator
Produces:
  1. teacher_dashboard.html — single-page visual dashboard
  2. teacher_comparison_report.md — GA vs CA comparison in markdown
"""
import csv, math, os
from collections import defaultdict
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))

def load_csv(path):
    return list(csv.DictReader(open(os.path.join(ROOT, path), newline="")))

def load_kv(path):
    d = {}
    for row in load_csv(path):
        if "key" in row and "value" in row: d[row["key"]] = row["value"]
    return d

# ── Load data ─────────────────────────────────────────────────────────────────
schools = load_csv("Lab 2/schools_lab2.csv")
clustered = load_csv("Lab 2/schools_clustered.csv")
l1_models = {r["model"]: r for r in load_csv("Lab 1/lab1_metrics.csv")}
l2m = load_kv("Lab 2/lab2_metrics.csv")
l3m = load_kv("Lab 3/lab3_metrics.csv")

# Compute per-state stats
ga = [r for r in schools if r["state"] == "Georgia"]
ca = [r for r in schools if r["state"] == "California"]

def state_stats(rows):
    n = len(rows)
    avg_sal = sum(float(r["average_teacher_salary"]) for r in rows) / n
    avg_turn = sum(float(r["teacher_turnover_rate"]) for r in rows) / n
    avg_math = sum(float(r["student_math_achievement"]) for r in rows) / n
    avg_col = sum(float(r["regional_cost_of_living"]) for r in rows) / n
    high_t = sum(1 for r in rows if float(r["teacher_turnover_rate"]) > 0.15)
    rural = sum(1 for r in rows if r["rural_or_urban"] == "rural")
    return {"n":n,"avg_sal":avg_sal,"avg_turn":avg_turn,"avg_math":avg_math,
            "avg_col":avg_col,"high_t":high_t,"rural":rural}

ga_s = state_stats(ga); ca_s = state_stats(ca)

# Purchasing power from Lab 3
ga_pp = 1.195; ca_pp = 0.803

# Cluster profiles
clusters = defaultdict(list)
for r in clustered: clusters[r["cluster"]].append(r)
cl_list = []
for k, mb in clusters.items():
    n = len(mb)
    avg_m = sum(float(r["student_math_achievement"]) for r in mb)/n
    avg_t = sum(float(r["teacher_turnover_rate"]) for r in mb)/n*100
    avg_s = sum(float(r["average_teacher_salary"]) for r in mb)/n
    cl_list.append((k, n, round(avg_m,1), round(avg_t,1), round(avg_s)))
cl_list.sort(key=lambda x: -x[2])

# District data per state
def dist_avgs(rows):
    dd = defaultdict(lambda: {"math":[],"turn":[],"sal":[]})
    for r in rows:
        dd[r["district"]]["math"].append(float(r["student_math_achievement"]))
        dd[r["district"]]["turn"].append(float(r["teacher_turnover_rate"]))
        dd[r["district"]]["sal"].append(float(r["average_teacher_salary"]))
    result = []
    for d, v in dd.items():
        result.append({"name":d,
                       "avg_math":round(sum(v["math"])/len(v["math"]),1),
                       "avg_turn":round(sum(v["turn"])/len(v["turn"])*100,1),
                       "avg_sal":round(sum(v["sal"])/len(v["sal"]))})
    return sorted(result, key=lambda x: x["avg_math"])

ga_dists = dist_avgs(ga); ca_dists = dist_avgs(ca)

# ── Build district bar charts ─────────────────────────────────────────────────
def dist_bars_html(dists, color):
    if not dists: return ""
    s_min = dists[0]["avg_math"]; s_max = dists[-1]["avg_math"]
    bars = ""
    for d in reversed(dists):
        t = (d["avg_math"]-s_min)/((s_max-s_min) or 1)
        w = int(t*280)+40
        bars += (f'<div class="bar-row"><span class="bar-label">{d["name"]}</span>'
                 f'<div class="bar" style="width:{w}px;background:{color};">'
                 f'<span class="bar-val">{d["avg_math"]}</span></div>'
                 f'<span style="font-size:.75em;color:#888;margin-left:8px;">'
                 f'Turnover:{d["avg_turn"]}% | ${d["avg_sal"]:,}</span></div>\n')
    return bars

ga_bars = dist_bars_html(ga_dists, "#e74c3c")
ca_bars = dist_bars_html(ca_dists, "#2980b9")

# Cluster table HTML
cl_html = ""
for k, n, avg_m, avg_t, avg_s in cl_list:
    color = "#e74c3c" if avg_t > 18 else ("#f39c12" if avg_t > 12 else "#27ae60")
    cl_html += (f'<tr><td>Cluster {k}</td><td>{n}</td><td><strong>{avg_m}</strong></td>'
                f'<td style="color:{color};">{avg_t}%</td><td>${avg_s:,}</td></tr>\n')

# ── Generate HTML Dashboard ───────────────────────────────────────────────────
def pct(v): return f"{float(v)*100:.1f}%"

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Teacher Labs — Dashboard</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{font-family:'Segoe UI',Arial,sans-serif;background:#f0f2f5;color:#2c3e50;line-height:1.6;padding:20px;}}
.container{{max-width:1200px;margin:0 auto;}}
h1{{text-align:center;font-size:2em;margin:20px 0;}}
h2{{color:#2c3e50;border-bottom:3px solid #e74c3c;padding-bottom:8px;margin:30px 0 16px;}}
h3{{color:#34495e;margin:20px 0 10px;}}
.subtitle{{text-align:center;color:#7f8c8d;margin-bottom:30px;}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;}}
@media(max-width:800px){{.grid{{grid-template-columns:1fr;}}}}
.card{{background:white;border-radius:12px;padding:24px;box-shadow:0 2px 12px rgba(0,0,0,.08);}}
.card-title{{font-weight:bold;font-size:1.05em;margin-bottom:12px;}}
.stat-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:12px 0;}}
.stat{{text-align:center;padding:12px;background:#f8f9fa;border-radius:8px;}}
.stat-val{{font-size:1.5em;font-weight:bold;}}
.stat-label{{font-size:.78em;color:#7f8c8d;margin-top:4px;}}
table{{border-collapse:collapse;width:100%;margin:12px 0;}}
th,td{{border:1px solid #e0e0e0;padding:10px 14px;text-align:left;}}
th{{background:#2c3e50;color:white;}}
tr:nth-child(even){{background:#f8f9fa;}}
.bar-row{{display:flex;align-items:center;margin:6px 0;}}
.bar-label{{width:160px;font-size:.83em;text-align:right;padding-right:10px;color:#555;}}
.bar{{height:26px;border-radius:4px;display:flex;align-items:center;min-width:10px;}}
.bar-val{{color:white;font-weight:bold;font-size:.76em;padding-left:8px;}}
.badge{{display:inline-block;padding:2px 10px;border-radius:12px;font-size:.8em;font-weight:600;}}
.badge-ga{{background:#fce4ec;color:#c62828;}}
.badge-ca{{background:#e3f2fd;color:#1565c0;}}
.section-sep{{border:none;border-top:2px dashed #dfe6e9;margin:40px 0;}}
.map-frame{{width:100%;height:420px;border:none;border-radius:8px;margin:12px 0;}}
.footer{{text-align:center;font-size:.8em;color:#aaa;margin-top:40px;padding:20px;}}
.insight{{background:#fff3cd;border-left:4px solid #ffc107;padding:12px 16px;margin:16px 0;border-radius:0 8px 8px 0;font-size:.92em;}}
</style></head><body><div class="container">
<h1>Teacher Labs — Results Dashboard</h1>
<p class="subtitle">K-12 Teacher Shortages & Compensation Inequity<br>
Georgia vs. California &mdash; {date.today().strftime("%B %d, %Y")}</p>

<h2>State Comparison Overview</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span></div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{ga_s['n']}</div><div class="stat-label">Schools</div></div>
      <div class="stat"><div class="stat-val">${ga_s['avg_sal']:,.0f}</div><div class="stat-label">Avg Salary</div></div>
      <div class="stat"><div class="stat-val">{ga_s['avg_turn']*100:.1f}%</div><div class="stat-label">Avg Turnover</div></div>
      <div class="stat"><div class="stat-val">{ga_s['avg_math']:.1f}</div><div class="stat-label">Avg Math Score</div></div>
      <div class="stat"><div class="stat-val">{ga_pp}</div><div class="stat-label">Purchasing Power</div></div>
      <div class="stat"><div class="stat-val">{ga_s['rural']}</div><div class="stat-label">Rural Schools</div></div>
    </div>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span></div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{ca_s['n']}</div><div class="stat-label">Schools</div></div>
      <div class="stat"><div class="stat-val">${ca_s['avg_sal']:,.0f}</div><div class="stat-label">Avg Salary</div></div>
      <div class="stat"><div class="stat-val">{ca_s['avg_turn']*100:.1f}%</div><div class="stat-label">Avg Turnover</div></div>
      <div class="stat"><div class="stat-val">{ca_s['avg_math']:.1f}</div><div class="stat-label">Avg Math Score</div></div>
      <div class="stat"><div class="stat-val">{ca_pp}</div><div class="stat-label">Purchasing Power</div></div>
      <div class="stat"><div class="stat-val">{ca_s['rural']}</div><div class="stat-label">Rural Schools</div></div>
    </div>
  </div>
</div>

<div class="insight">
  <strong>Key Insight:</strong> California pays $15K more on paper, but Georgia teachers
  have <strong>49% more purchasing power</strong> (1.195 vs 0.803) after cost-of-living adjustment.
  This explains why California struggles more with teacher retention despite higher nominal salaries.
</div>

<hr class="section-sep">
<h2>Lab 1 — Predicting High Turnover (&gt;15%)</h2>
<div class="card">
  <table>
    <tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th></tr>
    <tr><td>Logistic Regression</td><td>{pct(l1_models['logistic_regression']['accuracy'])}</td>
        <td>{pct(l1_models['logistic_regression']['precision'])}</td>
        <td>{pct(l1_models['logistic_regression']['recall'])}</td></tr>
    <tr><td>Random Forest (100 trees)</td><td>{pct(l1_models['random_forest']['accuracy'])}</td>
        <td>{pct(l1_models['random_forest']['precision'])}</td>
        <td>{pct(l1_models['random_forest']['recall'])}</td></tr>
    <tr><td><em>Redesigned (True Purchasing Power)</em></td>
        <td>{pct(l3m.get('rd_acc','0'))}</td>
        <td>{pct(l3m.get('rd_pre','0'))}</td>
        <td>{pct(l3m.get('rd_rec','0'))}</td></tr>
  </table>
</div>

<hr class="section-sep">
<h2>Lab 2 — How Turnover Destroys Student Achievement</h2>
<div class="grid">
  <div class="card">
    <div class="card-title">Neural Network Performance</div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{l2m.get('rmse','?')}</div><div class="stat-label">RMSE (points)</div></div>
      <div class="stat"><div class="stat-val">{l2m.get('top_mi_feature','?').replace('_',' ').title()}</div><div class="stat-label">Top MI Feature</div></div>
      <div class="stat"><div class="stat-val">{l2m.get('top_perm_feature','?').replace('_',' ').title()}</div><div class="stat-label">Top Perm Feature</div></div>
    </div>
  </div>
  <div class="card">
    <div class="card-title">K-Means Clusters (K=4)</div>
    <table>
      <tr><th>Cluster</th><th>Schools</th><th>Avg Math</th><th>Turnover</th><th>Salary</th></tr>
      {cl_html}
    </table>
  </div>
</div>

<hr class="section-sep">
<h2>Lab 2 — District Maps</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span> Districts</div>
    {ga_bars}
    <iframe class="map-frame" src="Lab 2/ga_turnover_map.html"></iframe>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span> Districts</div>
    {ca_bars}
    <iframe class="map-frame" src="Lab 2/ca_turnover_map.html"></iframe>
  </div>
</div>

<hr class="section-sep">
<h2>Lab 3 — Fixing Compensation Data</h2>
<div class="card">
  <table>
    <tr><th>Fix</th><th>Before</th><th>After</th></tr>
    <tr><td>Equity warnings</td><td>{l3m.get('warnings_before','?')}</td><td>{l3m.get('warnings_after','?')}</td></tr>
    <tr><td>Salary metric</td><td>Raw $ (can't compare across states)</td><td>True Purchasing Power (CoL-adjusted)</td></tr>
    <tr><td>Locale variable</td><td>rural/suburban/urban (3 boxes)</td><td>locale_index (continuous 0-1)</td></tr>
    <tr><td>Model accuracy</td><td>68.3%</td><td>73.3%</td></tr>
  </table>
  <div class="insight">
    <strong>The pivot:</strong> After adjusting for cost-of-living, the model better identifies
    which schools are truly at risk of teacher exodus — not just which ones have low
    nominal salaries.
  </div>
</div>

<hr class="section-sep">
<h2>The Story in One Sentence</h2>
<div class="card" style="text-align:center;font-size:1.1em;padding:32px;">
  <strong>High teacher turnover → low student achievement</strong>, and the root cause is<br>
  <strong>inadequate purchasing power</strong> — not just low paychecks.<br><br>
  <span style="color:#7f8c8d;font-size:.85em;">
  Georgia pays less but affords more. California pays more but affords less.<br>
  Both states lose teachers when real purchasing power drops below 1.0.</span>
</div>

<div class="footer">
  Teacher Labs — Modeling Equity Series &mdash; All data is synthetic.<br>
  Generated {date.today().strftime("%B %d, %Y")}
</div>
</div></body></html>"""

dash_path = os.path.join(ROOT, "teacher_dashboard.html")
with open(dash_path, "w") as f: f.write(html)
print(f"Dashboard saved: {dash_path}")

# ── Generate Comparison Report (Markdown) ─────────────────────────────────────
report_md = f"""# Georgia vs. California — Teacher Turnover Comparison Report
**Generated:** {date.today().strftime("%B %d, %Y")}
**Focus:** K-12 Teacher Shortages & Compensation Inequity
**Data:** 600 schools (synthetic) — no real records used.

---

## State-Level Overview

| Metric | Georgia | California |
|---|---|---|
| Schools | {ga_s['n']} | {ca_s['n']} |
| Avg Salary | ${ga_s['avg_sal']:,.0f} | ${ca_s['avg_sal']:,.0f} |
| Avg Turnover Rate | {ga_s['avg_turn']*100:.1f}% | {ca_s['avg_turn']*100:.1f}% |
| Avg Student Math Score | {ga_s['avg_math']:.1f} | {ca_s['avg_math']:.1f} |
| Cost of Living Index | {ga_s['avg_col']:.2f} | {ca_s['avg_col']:.2f} |
| **True Purchasing Power** | **{ga_pp}** | **{ca_pp}** |
| Rural Schools | {ga_s['rural']} ({ga_s['rural']/ga_s['n']*100:.0f}%) | {ca_s['rural']} ({ca_s['rural']/ca_s['n']*100:.0f}%) |
| High Turnover Schools (>15%) | {ga_s['high_t']} ({ga_s['high_t']/ga_s['n']*100:.1f}%) | {ca_s['high_t']} ({ca_s['high_t']/ca_s['n']*100:.1f}%) |

---

## Lab 1 — Prediction Model Comparison

| Model | Accuracy | Precision | Recall |
|---|---|---|---|
| Logistic Regression | {pct(l1_models['logistic_regression']['accuracy'])} | {pct(l1_models['logistic_regression']['precision'])} | {pct(l1_models['logistic_regression']['recall'])} |
| Random Forest | {pct(l1_models['random_forest']['accuracy'])} | {pct(l1_models['random_forest']['precision'])} | {pct(l1_models['random_forest']['recall'])} |
| Redesigned (True PP) | {pct(l3m.get('rd_acc','0'))} | {pct(l3m.get('rd_pre','0'))} | {pct(l3m.get('rd_rec','0'))} |

---

## Lab 2 — The Turnover-Achievement Connection

- **Top feature predicting student math scores:** `{l2m.get('top_mi_feature','?')}`
  (MI = {l2m.get('top_mi_score','?')})
- **Top permutation importance feature:** `{l2m.get('top_perm_feature','?')}`
  (+{l2m.get('top_perm_imp','?')} MSE when scrambled)
- **Neural Network RMSE:** {l2m.get('rmse','?')} points

### K-Means Clusters

| Cluster | Schools | Avg Math | Turnover | Avg Salary |
|---|---|---|---|---|
"""

for k, n, avg_m, avg_t, avg_s in cl_list:
    report_md += f"| {k} | {n} | {avg_m} | {avg_t}% | ${avg_s:,} |\n"

report_md += f"""
### District Achievement Gaps

**Georgia:**

| District | Avg Math | Turnover | Salary |
|---|---|---|---|
"""
for d in ga_dists:
    report_md += f"| {d['name']} | {d['avg_math']} | {d['avg_turn']}% | ${d['avg_sal']:,} |\n"

report_md += f"""
**California:**

| District | Avg Math | Turnover | Salary |
|---|---|---|---|
"""
for d in ca_dists:
    report_md += f"| {d['name']} | {d['avg_math']} | {d['avg_turn']}% | ${d['avg_sal']:,} |\n"

report_md += f"""
---

## Lab 3 — Fixing Compensation Data

| | Before | After |
|---|---|---|
| Equity Warnings | {l3m.get('warnings_before','?')} | {l3m.get('warnings_after','?')} |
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
"""

report_path = os.path.join(ROOT, "teacher_comparison_report.md")
with open(report_path, "w") as f: f.write(report_md)
print(f"Comparison report saved: {report_path}")
