"""
Generate a single-page HTML dashboard consolidating all lab results.
Pulls data from CSVs and builds inline charts, tables, and embedded maps.
"""
import csv, math, os, random
from collections import defaultdict
from datetime import date

random.seed(42)
ROOT = os.path.dirname(os.path.abspath(__file__))

def load_csv(path):
    return list(csv.DictReader(open(os.path.join(ROOT, path), newline="")))

def load_kv(path):
    d = {}
    for row in load_csv(path):
        if "key" in row and "value" in row:
            d[row["key"]] = row["value"]
    return d

# ── Georgia data ──────────────────────────────────────────────────────────────
ga_l1 = load_csv("Lab 1/students_with_entropy.csv")
ga_n = len(ga_l1)
ga_ar = sum(1 for r in ga_l1 if r["at_risk"] == "yes")
ga_meals = sum(1 for r in ga_l1 if r["meals_program"] == "yes")
ga_ent = [float(r["attendance_entropy"]) for r in ga_l1]

ga_l2 = load_csv("Lab 2/lab2_students.csv")
ga_dist = defaultdict(list)
for r in ga_l2:
    ga_dist[r["district"]].append(float(r["achievement_score"]))
ga_dist_sorted = sorted(ga_dist.items(), key=lambda x: sum(x[1])/len(x[1]))

ga_cl = load_csv("Lab 2/lab2_students_clustered.csv")
ga_clusters = defaultdict(list)
for r in ga_cl:
    ga_clusters[r["cluster"]].append(r)

ga_rankings = load_csv("Lab 2/feature_rankings.csv")

# ── California data ───────────────────────────────────────────────────────────
ca_l1 = load_csv("CA Labs/Lab 1/ca_students_with_entropy.csv")
ca_n = len(ca_l1)
ca_ar = sum(1 for r in ca_l1 if r["at_risk"] == "yes")
ca_meals = sum(1 for r in ca_l1 if r["meals_program"] == "yes")
ca_ent = [float(r["attendance_entropy"]) for r in ca_l1]

ca_l2 = load_csv("CA Labs/Lab 2/ca_lab2_students.csv")
ca_dist = defaultdict(list)
for r in ca_l2:
    ca_dist[r["district"]].append(float(r["achievement_score"]))
ca_dist_sorted = sorted(ca_dist.items(), key=lambda x: sum(x[1])/len(x[1]))

ca_cl = load_csv("CA Labs/Lab 2/ca_lab2_clustered.csv")
ca_clusters = defaultdict(list)
for r in ca_cl:
    ca_clusters[r["cluster"]].append(r)

ca_l2m = load_kv("CA Labs/Lab 2/ca_lab2_metrics.csv")
ca_l3m = load_kv("CA Labs/Lab 3/ca_lab3_metrics.csv")
ca_l1_models = {}
for row in load_csv("CA Labs/Lab 1/ca_lab1_metrics.csv"):
    ca_l1_models[row["model"]] = row

# ── Compute helper values ─────────────────────────────────────────────────────
# Georgia LR/RF metrics (fixed from Lab 1 run)
GA_LR = {"acc": 0.881, "pre": 0.818, "rec": 0.643}
GA_RF = {"acc": 0.814, "pre": 1.000, "rec": 0.214}
GA_MSE, GA_RMSE = 95.73, 9.78

CA_LR = {"acc": float(ca_l1_models["logistic_regression"]["accuracy"]),
          "pre": float(ca_l1_models["logistic_regression"]["precision"]),
          "rec": float(ca_l1_models["logistic_regression"]["recall"])}
CA_RF = {"acc": float(ca_l1_models["random_forest"]["accuracy"]),
          "pre": float(ca_l1_models["random_forest"]["precision"]),
          "rec": float(ca_l1_models["random_forest"]["recall"])}
CA_MSE = float(ca_l2m.get("mse", 0))
CA_RMSE = float(ca_l2m.get("rmse", 0))

ga_gap = ga_dist_sorted[-1][1]
ga_gap_pts = round(sum(ga_dist_sorted[-1][1])/len(ga_dist_sorted[-1][1]) -
                   sum(ga_dist_sorted[0][1])/len(ga_dist_sorted[0][1]), 1)
ca_gap_pts = float(ca_l3m.get("district_gap", 0))

def pct(v): return f"{v*100:.1f}%"

# ── Build district bar data ────────────────────────────────────────────────────
def dist_bars(dist_sorted, color_low, color_high):
    """Return HTML for horizontal bar chart of districts."""
    avgs = [(d, sum(v)/len(v)) for d, v in dist_sorted]
    s_min = avgs[0][1]
    s_max = avgs[-1][1]
    bars = ""
    for d, avg in reversed(avgs):  # highest first
        t = (avg - s_min) / (s_max - s_min) if s_max > s_min else 0.5
        w = int(t * 300) + 40
        color = color_high if t > 0.6 else (color_low if t < 0.4 else "#f39c12")
        bars += (f'<div class="bar-row"><span class="bar-label">{d}</span>'
                 f'<div class="bar" style="width:{w}px;background:{color};">'
                 f'<span class="bar-val">{avg:.1f}</span></div></div>\n')
    return bars

ga_bars = dist_bars(ga_dist_sorted, "#e74c3c", "#27ae60")
ca_bars = dist_bars(ca_dist_sorted, "#e74c3c", "#2980b9")

# ── Build cluster tables ───────────────────────────────────────────────────────
def cluster_html(clusters):
    rows_html = ""
    cl_list = []
    for k, members in sorted(clusters.items()):
        n = len(members)
        avg_ach = sum(float(r["achievement_score"]) for r in members) / n
        pct_risk = sum(1 for r in members if r.get("at_risk","no") == "yes") / n * 100
        pct_meal = sum(1 for r in members
                       if r.get("meals_program","no") == "yes") / n * 100
        cl_list.append((k, n, avg_ach, pct_risk, pct_meal))
    cl_list.sort(key=lambda x: -x[2])
    for k, n, avg, risk, meal in cl_list:
        color = "#e74c3c" if risk > 40 else ("#f39c12" if risk > 20 else "#27ae60")
        rows_html += (f'<tr><td>Cluster {k}</td><td>{n}</td>'
                      f'<td><strong>{avg:.1f}</strong></td>'
                      f'<td style="color:{color};">{risk:.1f}%</td>'
                      f'<td>{meal:.1f}%</td></tr>\n')
    return rows_html

ga_cl_html = cluster_html(ga_clusters)
ca_cl_html = cluster_html(ca_clusters)

# ── Feature ranking bars ──────────────────────────────────────────────────────
def ranking_bars(rankings):
    bars = ""
    max_mi = float(rankings[0]["mi_score"]) if rankings else 1
    for r in rankings:
        mi = float(r["mi_score"])
        w = int(mi / max_mi * 250) + 10
        bars += (f'<div class="bar-row"><span class="bar-label">{r["feature"]}</span>'
                 f'<div class="bar" style="width:{w}px;background:#3498db;">'
                 f'<span class="bar-val">{mi:.4f}</span></div></div>\n')
    return bars

ga_rank_bars = ranking_bars(ga_rankings)

# ── Generate the HTML dashboard ───────────────────────────────────────────────
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Modeling Equity — Full Dashboard</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f0f2f5;
        color: #2c3e50; line-height: 1.6; padding: 20px; }}
.container {{ max-width: 1200px; margin: 0 auto; }}
h1 {{ text-align: center; font-size: 2em; margin: 20px 0; color: #1a252f; }}
h2 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 8px;
      margin: 30px 0 16px; font-size: 1.4em; }}
h3 {{ color: #34495e; margin: 20px 0 10px; font-size: 1.1em; }}
.subtitle {{ text-align: center; color: #7f8c8d; margin-bottom: 30px; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
@media (max-width: 800px) {{ .grid {{ grid-template-columns: 1fr; }} }}
.card {{ background: white; border-radius: 12px; padding: 24px;
         box-shadow: 0 2px 12px rgba(0,0,0,0.08); }}
.card-title {{ font-weight: bold; font-size: 1.05em; color: #2c3e50;
              margin-bottom: 12px; }}
.stat-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px;
              margin: 12px 0; }}
.stat {{ text-align: center; padding: 12px; background: #f8f9fa;
         border-radius: 8px; }}
.stat-val {{ font-size: 1.6em; font-weight: bold; color: #2c3e50; }}
.stat-label {{ font-size: 0.8em; color: #7f8c8d; margin-top: 4px; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
th, td {{ border: 1px solid #e0e0e0; padding: 10px 14px; text-align: left; }}
th {{ background: #2c3e50; color: white; font-weight: 600; }}
tr:nth-child(even) {{ background: #f8f9fa; }}
.bar-row {{ display: flex; align-items: center; margin: 6px 0; }}
.bar-label {{ width: 180px; font-size: 0.85em; text-align: right;
              padding-right: 10px; color: #555; white-space: nowrap; }}
.bar {{ height: 28px; border-radius: 4px; display: flex;
        align-items: center; min-width: 10px; }}
.bar-val {{ color: white; font-weight: bold; font-size: 0.78em;
            padding-left: 8px; white-space: nowrap; }}
.badge {{ display: inline-block; padding: 2px 10px; border-radius: 12px;
          font-size: 0.8em; font-weight: 600; }}
.badge-ga {{ background: #f8d7da; color: #721c24; }}
.badge-ca {{ background: #d1ecf1; color: #0c5460; }}
.section-sep {{ border: none; border-top: 2px dashed #dfe6e9; margin: 40px 0; }}
.map-frame {{ width: 100%; height: 450px; border: none; border-radius: 8px;
              margin: 12px 0; }}
.footer {{ text-align: center; font-size: 0.8em; color: #aaa; margin-top: 40px;
           padding: 20px; }}
.comparison-row {{ display: grid; grid-template-columns: 1fr auto 1fr;
                   gap: 16px; align-items: center; margin: 12px 0; }}
.vs {{ font-size: 1.4em; font-weight: bold; color: #95a5a6; text-align: center; }}
</style>
</head>
<body>
<div class="container">
<h1>Modeling Equity — Results Dashboard</h1>
<p class="subtitle">Georgia vs. California &mdash; Full Lab Series
&mdash; Generated {date.today().strftime("%B %d, %Y")}</p>
"""

# ── Section 1: Overview cards ─────────────────────────────────────────────────
html += f"""
<h2>Dataset Overview</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span> Lab 1 Dataset</div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{ga_n}</div><div class="stat-label">Students</div></div>
      <div class="stat"><div class="stat-val">{ga_ar}</div><div class="stat-label">At-Risk ({ga_ar/ga_n*100:.0f}%)</div></div>
      <div class="stat"><div class="stat-val">{ga_meals}</div><div class="stat-label">Meals Prog ({ga_meals/ga_n*100:.0f}%)</div></div>
    </div>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span> Lab 1 Dataset</div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{ca_n}</div><div class="stat-label">Students</div></div>
      <div class="stat"><div class="stat-val">{ca_ar}</div><div class="stat-label">At-Risk ({ca_ar/ca_n*100:.0f}%)</div></div>
      <div class="stat"><div class="stat-val">{ca_meals}</div><div class="stat-label">Meals Prog ({ca_meals/ca_n*100:.0f}%)</div></div>
    </div>
  </div>
</div>

<hr class="section-sep">
<h2>Lab 1 — Model Performance</h2>
<div class="card">
  <table>
    <tr><th>Model</th><th>Metric</th><th>Georgia</th><th>California</th></tr>
    <tr><td rowspan="3">Logistic Regression</td>
        <td>Accuracy</td><td>{pct(GA_LR['acc'])}</td><td>{pct(CA_LR['acc'])}</td></tr>
    <tr><td>Precision</td><td>{pct(GA_LR['pre'])}</td><td>{pct(CA_LR['pre'])}</td></tr>
    <tr><td>Recall</td><td>{pct(GA_LR['rec'])}</td><td>{pct(CA_LR['rec'])}</td></tr>
    <tr><td rowspan="3">Random Forest</td>
        <td>Accuracy</td><td>{pct(GA_RF['acc'])}</td><td>{pct(CA_RF['acc'])}</td></tr>
    <tr><td>Precision</td><td>{pct(GA_RF['pre'])}</td><td>{pct(CA_RF['pre'])}</td></tr>
    <tr><td>Recall</td><td>{pct(GA_RF['rec'])}</td><td>{pct(CA_RF['rec'])}</td></tr>
  </table>
</div>
"""

# ── Section 2: Feature Rankings ───────────────────────────────────────────────
html += f"""
<hr class="section-sep">
<h2>Lab 2 — Feature Rankings (Georgia)</h2>
<div class="card">
  <p style="color:#7f8c8d;font-size:0.9em;">Mutual information with <code>at_risk</code> — higher = more useful</p>
  {ga_rank_bars}
</div>

<h2>Lab 2 — Neural Network Performance</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span></div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{GA_MSE:.1f}</div><div class="stat-label">MSE</div></div>
      <div class="stat"><div class="stat-val">{GA_RMSE:.1f}</div><div class="stat-label">RMSE (pts)</div></div>
      <div class="stat"><div class="stat-val">4→16→8→1</div><div class="stat-label">Architecture</div></div>
    </div>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span></div>
    <div class="stat-grid">
      <div class="stat"><div class="stat-val">{CA_MSE:.1f}</div><div class="stat-label">MSE</div></div>
      <div class="stat"><div class="stat-val">{CA_RMSE:.1f}</div><div class="stat-label">RMSE (pts)</div></div>
      <div class="stat"><div class="stat-val">4→16→8→1</div><div class="stat-label">Architecture</div></div>
    </div>
  </div>
</div>
"""

# ── Section 3: District Achievement Gaps ──────────────────────────────────────
html += f"""
<hr class="section-sep">
<h2>Lab 2 — District Achievement Gap</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span> Districts
      &mdash; Gap: <strong>{ga_gap_pts} pts</strong></div>
    {ga_bars}
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span> Districts
      &mdash; Gap: <strong>{ca_gap_pts} pts</strong></div>
    {ca_bars}
  </div>
</div>
"""

# ── Section 4: K-Means Clusters ───────────────────────────────────────────────
html += f"""
<hr class="section-sep">
<h2>Lab 2 — K-Means Clusters (K=4)</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span></div>
    <table>
      <tr><th>Cluster</th><th>Size</th><th>Avg Score</th><th>At-Risk %</th><th>Meals %</th></tr>
      {ga_cl_html}
    </table>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span></div>
    <table>
      <tr><th>Cluster</th><th>Size</th><th>Avg Score</th><th>At-Risk %</th><th>Meals %</th></tr>
      {ca_cl_html}
    </table>
  </div>
</div>
"""

# ── Section 5: Interactive Maps (iframes) ─────────────────────────────────────
html += f"""
<hr class="section-sep">
<h2>Lab 2 — Interactive District Maps</h2>
<div class="grid">
  <div class="card">
    <div class="card-title"><span class="badge badge-ga">Georgia</span></div>
    <iframe class="map-frame" src="Lab 2/district_map.html"></iframe>
  </div>
  <div class="card">
    <div class="card-title"><span class="badge badge-ca">California</span></div>
    <iframe class="map-frame" src="CA Labs/Lab 2/ca_district_map.html"></iframe>
  </div>
</div>
"""

# ── Section 6: Lab 3 Equity Check ─────────────────────────────────────────────
html += f"""
<hr class="section-sep">
<h2>Lab 3 — Schema Equity Check (Before vs. After)</h2>
<div class="card">
  <table>
    <tr><th></th><th>Georgia</th><th>California</th></tr>
    <tr><td>Warnings (original data)</td><td>2</td><td>2</td></tr>
    <tr><td>Warnings (redesigned data)</td><td>1</td><td>1</td></tr>
    <tr><td><strong>Warnings removed</strong></td><td><strong>1</strong></td><td><strong>1</strong></td></tr>
    <tr><td>Key fix</td>
        <td colspan="2"><code>meals_program</code> (yes/no) &rarr;
            <code>economic_need_level</code> (low / moderate / high / critical)</td></tr>
    <tr><td>Remaining flag</td>
        <td colspan="2"><code>at_risk</code> is still binary &mdash;
            a future improvement would be a risk spectrum</td></tr>
  </table>
</div>

<hr class="section-sep">
<h2>Key Takeaways</h2>
<div class="card">
  <ol style="padding-left:20px;line-height:2;">
    <li><strong>Both states&rsquo; models used income as a shortcut.</strong>
        <code>meals_program</code> was the top permutation-importance feature
        in both neural networks.</li>
    <li><strong>District gaps exist in both states.</strong>
        Georgia: {ga_gap_pts} pts &bull; California: {ca_gap_pts} pts</li>
    <li><strong>Schema redesign helped.</strong> Replacing binary
        <code>meals_program</code> with 4 levels reduced equity warnings
        in both datasets.</li>
    <li><strong>Models should inform, not decide.</strong> No prediction tool
        should replace human judgment in high-stakes decisions about students.</li>
  </ol>
</div>

<div class="footer">
  Modeling Equity Lab Series &mdash; All data is synthetic.
  No real student records were used.<br>
  Generated {date.today().strftime("%B %d, %Y")}
</div>
</div>
</body>
</html>"""

# ── Write the file ────────────────────────────────────────────────────────────
out_path = os.path.join(ROOT, "dashboard.html")
with open(out_path, "w") as f:
    f.write(html)

print(f"Dashboard saved to: {out_path}")
print("Open it in your browser to see all results in one page.")
