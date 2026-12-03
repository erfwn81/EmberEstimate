# ruff: noqa: E501  (HTML template strings)
"""Build the work report / handoff PDF (HTML printed by headless Chrome).

    PYTHONPATH=src .venv/bin/python scripts/make_work_report.py

Numbers are read from the local result files (reports/active_fire/*.json and
outputs/explorer/*.parquet), so they match the pipeline outputs. The PDF contains text,
tables and metric plots only: no satellite imagery, crops or app screenshots (Maxar
CC BY-NC 4.0; DINS reuse terms unconfirmed). Output: output/pdf/<name>.pdf (tracked)
and outputs/report/<name>.html (local).
"""

import base64
import io
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from emberestimate import explorer as ex  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports/active_fire"
NAME = f"EmberEstimate_Work_Report_{date.today():%Y-%m-%d}"
PDF = ROOT / "output/pdf" / f"{NAME}.pdf"
HTML = ROOT / "outputs/report" / f"{NAME}.html"


def load(name):
    return json.loads((REPORTS / f"{name}.json").read_text())


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout.strip()


def pct(value, digits=0):
    return f"{value * 100:.{digits}f}%"


def ci(pair, digits=3):
    return f"[{pair[0]:+.{digits}f}, {pair[1]:+.{digits}f}]"


def chart(panels, title) -> str:
    """panels: list of (subtitle, report_models_dict). Returns <img> with a data URL."""
    colours = {"S_logistic": "#7f8c8d", "SD_logistic": "#2c7fb8", "SD_hgb": "#d7301f",
               "distance_rank": "#41ab5d"}
    names = {"S_logistic": "Static, logistic", "SD_logistic": "Static + dynamic, logistic",
             "SD_hgb": "Static + dynamic, boosted", "distance_rank": "Distance to fire"}
    figure, axes = plt.subplots(1, len(panels), figsize=(11, 3.1), dpi=150, sharey=True)
    for axis, (subtitle, models) in zip(axes, panels, strict=True):
        for key, colour in colours.items():
            rows = models[key]["per_issue"]
            times = pd.to_datetime([r["issue"] for r in rows]).tz_convert(ex.LOCAL_TIME)
            axis.plot(times, [r["roc_auc"] for r in rows], marker="o", ms=3, lw=1.6,
                      color=colour, label=names[key])
        axis.axhline(0.5, color="black", lw=0.8, ls="--")
        axis.set_title(subtitle, fontsize=10)
        axis.set_ylim(0.2, 1.0)
        axis.grid(alpha=0.3)
        axis.tick_params(labelsize=7)
        for label in axis.get_xticklabels():
            label.set_rotation(30)
            label.set_ha("right")
    axes[0].set_ylabel("ROC-AUC per issue time", fontsize=9)
    axes[-1].legend(fontsize=7, loc="lower right")
    figure.suptitle(title, fontsize=11)
    figure.tight_layout()
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png")
    plt.close(figure)
    return ('<img class="chart" src="data:image/png;base64,'
            + base64.b64encode(buffer.getvalue()).decode() + '">')


def table(header, rows, cls="") -> str:
    head = "".join(f"<th>{h}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def model_rows(models, boot_auc, keys):
    names = {"S_logistic": "Static, logistic (S)", "D_logistic": "Dynamic only, logistic (D)",
             "SD_logistic": "Static + dynamic, logistic (SD)", "S_hgb": "Static, boosted",
             "SD_hgb": "Static + dynamic, boosted", "distance_rank": "Distance to fire (unfitted)"}
    rows = []
    for key in keys:
        m = models[key]
        interval = boot_auc.get(key, {}).get("ci95")
        rows.append([names[key], f"{m['macro_roc_auc']:.3f}"
                     + (f" <span class='muted'>[{interval[0]:.2f}, {interval[1]:.2f}]</span>"
                        if interval else ""),
                     f"{m['macro_average_precision']:.3f}", f"{m['macro_recall_at_10pct']:.3f}"])
    return rows


def build() -> str:
    s1, s2 = load("stage1_static"), load("stage2_timing_audit")
    s3d, s3r = load("stage3_palisades"), load("stage3_palisades_regional")
    test, explo = load("eaton_test"), load("eaton_exploratory_vs_distance")
    td, tr = test["populations"]["dins"], test["populations"]["regional"]
    keys = ["S_logistic", "D_logistic", "SD_logistic", "S_hgb", "SD_hgb", "distance_rank"]
    cards = {name: ex.report_card(pd.read_parquet(ROOT / ex.OUT
                                                  / f"{spec['key']}_houses.parquet"))
             for name, spec in ex.FIRES.items()}
    head = git("rev-parse", "--short", "HEAD")
    commits = git("log", "--format=%h|%ad|%s", "--date=short", "2afaeb9..HEAD").splitlines()
    pal0 = s2["fires"]["palisades"]["issues"][0]
    eat0 = s2["fires"]["eaton"]["issues"][0]
    m1 = s1["models"]
    primary = test["primary_result"]

    def diff(boot, key):
        return boot[key]["ci95"]

    css = """
@page { size: Letter; margin: 18mm 16mm 18mm 16mm;
  @bottom-center { content: "EmberEstimate work report · page " counter(page) " of " counter(pages);
                   font: 8pt 'DejaVu Sans'; color: #777; } }
@page :first { @bottom-center { content: none; } }
body { font-family: 'DejaVu Sans', 'Liberation Sans', sans-serif; font-size: 9.6pt;
       line-height: 1.42; color: #1d1d1f; }
h1 { font-size: 22pt; margin: 0 0 6pt; color: #b3261e; }
h2 { font-size: 14pt; color: #b3261e; border-bottom: 2px solid #b3261e; padding-bottom: 3pt;
     margin-top: 18pt; break-after: avoid; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; break-after: avoid; }
p, li { text-align: left; } ul { margin: 4pt 0 6pt 16pt; padding: 0; } li { margin: 2pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 8.6pt;
        break-inside: avoid; }
th { background: #f3e5e3; text-align: left; padding: 4pt 5pt; border: 1px solid #d9c3c0; }
td { padding: 3.5pt 5pt; border: 1px solid #e0e0e0; vertical-align: top; }
code, .mono { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.2pt;
        background: #f5f5f7; padding: 0 2pt; border-radius: 2pt; }
pre { font-family: 'DejaVu Sans Mono', monospace; font-size: 7.8pt; background: #f5f5f7;
      padding: 6pt 8pt; border-radius: 4pt; white-space: pre-wrap; break-inside: avoid; }
.muted { color: #777; } .chart { width: 100%; margin: 4pt 0 8pt; break-inside: avoid; }
.box { border: 1px solid #e3c9c5; background: #fdf6f5; border-radius: 6pt; padding: 8pt 10pt;
       margin: 8pt 0; break-inside: avoid; }
.good { border-color: #b7dfc2; background: #f3fbf5; }
.warn { border-color: #f0d9a7; background: #fffaf0; }
.cover { height: 220mm; display: flex; flex-direction: column; justify-content: center; }
.cover .sub { font-size: 13pt; color: #444; margin-bottom: 18pt; }
.meta td:first-child { width: 32%; font-weight: bold; background: #fafafa; }
.pagebreak { break-before: page; }
"""
    html = [f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>"]
    html.append(f"""
<div class="cover">
<h1>EmberEstimate — work report and handoff</h1>
<div class="sub">Literature review, Phase 4 active-fire building-risk forecasting
(Palisades development, Eaton single test), forecast replay, and the plain-language
Explorer app</div>
{table(["Item", "Value"], [
    ["Report date", f"{date.today():%-d %B %Y}"],
    ["Repository", "github.com/erfwn81/EmberEstimate"],
    ["Working branch", f"<code>codex/active-fire-forecasting-app</code> (head <code>{head}</code>"
                       " at generation time, pushed)"],
    ["Pull requests", "#2 draft, Phase 4 &rarr; <code>phase3-palisades-dataset</code>; #1 open, "
                      "Phase 3 &rarr; <code>main</code>. Nothing merged."],
    ["Fires", "January 2025 Los Angeles fires: Palisades (development) and Eaton (test)"],
    ["Primary Phase 4 result", f"Not supported: SD &minus; S logistic {primary['difference']:+.3f}, "
                               f"95% block interval {ci(primary['ci95'])}"],
    ["Purpose of this document", "Complete record so work can continue in a new session on "
                                 "another computer"],
], "meta")}
<p class="muted">Contains text, tables and metric plots only. No satellite imagery, crops,
addresses or app screenshots: Maxar imagery is CC BY-NC 4.0 and the CAL FIRE DINS reuse
terms are unconfirmed.</p>
</div>""")

    html.append(f"""
<h2 class="pagebreak">1. Executive summary</h2>
<div class="box"><b>The question.</b> The advisor asked whether we can predict which houses
are at risk <i>while a fire is burning</i>. Phase 4 asks: at an hourly issue time <i>t</i>,
among residential buildings not yet inside the fire area known at <i>t</i>, do
forecast-time fire and wind data rank <b>eventual DINS destruction</b> better than pre-fire
building and terrain features? Does the result hold on a fire the model never saw?</div>
<ul>
<li><b>What was done.</b>
 <ul>
 <li>Read the 15 papers and inspected 6 linked repositories.</li>
 <li>Created the branch and imported the reading guide without merging the stale branch.</li>
 <li>Registered protocol revision 3 before fitting anything.</li>
 <li>Built an account-free, time-stamped pipeline (GOES-18, VIIRS, HRRR).</li>
 <li>Replicated the published Palisades model; ran the timing audit, development models and a
     single Eaton test.</li>
 <li>Built two local apps: a technical forecast replay and a plain-language
     <b>Explorer</b>.</li>
 </ul></li>
<li><b>Stage 1 replication.</b> Farajpoor M3 logistic fold AUC
    <b>{m1['farajpoor_M3_logistic']['fold_auc_mean']:.3f}</b> (published 0.756), with
    {pct(s1['match_rate'])} of {s1['buildings']:,} records matched.</li>
<li><b>Stage 2 timing.</b> 30 minutes after ignition, {pal0['at_risk']:,} Palisades residences
    were still outside the known fire area, and {pal0['at_risk_destroyed']:,} of them were later
    destroyed. The forecasting question is answerable with these data.</li>
<li><b>Eaton test, primary (inspected buildings).</b> All models were near chance (mean AUC
    {min(td['models'][k]['macro_roc_auc'] for k in keys):.2f}&ndash;{max(td['models'][k]['macro_roc_auc'] for k in keys):.2f}).
    Adding fire and wind gave {primary['difference']:+.3f} {ci(primary['ci95'])}:
    <b>not supported</b>.</li>
<li><b>Eaton test, regional secondary (all residential footprints).</b> Boosted
    static + dynamic <b>{tr['models']['SD_hgb']['macro_roc_auc']:.3f}</b>, distance to the
    detected fire {tr['models']['distance_rank']['macro_roc_auc']:.3f}, static-only
    {tr['models']['S_logistic']['macro_roc_auc']:.2f}&ndash;{tr['models']['S_hgb']['macro_roc_auc']:.2f}.
    Static models learn fire-specific geography, and it reverses between the fires.</li>
<li><b>Meaning.</b> Satellite fire position plus wind tells you <i>which part of a region</i>
    will burn. It does not tell you which inspected house inside the burn area survives.</li>
<li><b>Explorer app.</b> The Phase 3 damage detector on fair-test houses: Palisades
    {pct(cards['Palisades']['accuracy'], 1)} accurate, {pct(cards['Palisades']['destroyed_caught'], 1)}
    of destroyed found; Eaton {pct(cards['Eaton']['accuracy'], 1)} and
    {pct(cards['Eaton']['destroyed_caught'], 1)}. Both match the official Phase 3 evaluation.</li>
</ul>""")

    html.append("""
<h2>2. Project background and standing rules</h2>
<p><b>EmberEstimate</b> studies wildfire damage to buildings in the January 2025 Palisades and
Eaton fires.</p>
<ul>
<li><b>Phases 0&ndash;2:</b> scaffold, audits, pilot data and QC.</li>
<li><b>Phase 3</b> (branch <code>phase3-palisades-dataset</code>, PR #1, not merged): image
    classifiers that reproduce CAL FIRE DINS inspections from overhead imagery.
 <ul>
 <li>Data: all 12,081 Palisades records (block-split train, validation and test) and all
     18,428 Eaton records (zero-shot test).</li>
 <li>Frozen post-only ResNet-18. Binary macro-F1 0.984 on the Palisades test, 0.983&ndash;0.987
     on Eaton; 3-class macro-F1 about 0.74.</li>
 <li>Post-fire images are dated 2025-01-10 to 01-16, after most destruction, so these models
     label outcomes and cannot forecast.</li>
 </ul></li>
</ul>
<div class="box warn"><b>Standing rules from the user (keep following them):</b>
<ul>
<li>No AI attribution in commits or PRs: no Co-Authored-By, no "Generated with".</li>
<li>Data, imagery, predictions, model weights and reports JSON stay git-ignored. Never store
    addresses or owner information.</li>
<li>Maxar imagery is non-commercial (CC BY-NC 4.0). DINS reuse terms are unconfirmed, so derived
    maps, predictions and screenshots stay local. Apps that show real data run on
    <code>127.0.0.1</code> only.</li>
<li>Downloads beyond 10 GB need approval. No accounts, agreements, purchases or paid cloud. Do not
    modify NVIDIA drivers, global CUDA or the separate WRF-SFIRE repository.</li>
<li>Heavy jobs run under
    <code>systemd-run --user --scope -p MemoryMax=12G -p MemorySwapMax=4G</code>, one at a time
    (an earlier OOM crash).</li>
<li>Push only feature branches, open PRs as drafts, never merge. Report null results honestly.
    Register protocols before testing and score held-out data once.</li>
<li>The user prefers staged work completed in one pass, with decisions logged in
    <code>docs/DECISIONS.md</code> instead of stopping to ask.</li>
</ul></div>""")

    commit_rows = [[f"<code>{h}</code>", d, s] for h, d, s in
                   (c.split("|", 2) for c in commits)]
    html.append(f"""
<h2>3. Repository and Git state</h2>
{table(["Branch", "State"], [
    ["<code>codex/active-fire-forecasting-app</code>",
     f"All Phase 4, app and report work. Head <code>{head}</code>, pushed. Draft PR #2 into "
     "<code>phase3-palisades-dataset</code>."],
    ["<code>phase3-palisades-dataset</code>", "<code>2afaeb9</code>, pushed. PR #1 into "
     "<code>main</code>, open, not merged. Contains the 7 earlier local-only <code>main</code> "
     "commits."],
    ["<code>codex/research-reading-guide-2026-11-29</code>",
     "Older reading-guide branch based on stale <code>main</code>. <b>Never merge it</b>: it "
     "would delete Phase 2/3 code. Its 8 documentation files were copied in file by file."],
    ["<code>main</code>", "Remote <code>76062b9</code>. The local main checkout has uncommitted "
     "reading notes (decisions D021&ndash;D026), already copied into the branch as "
     "D027&ndash;D032, left untouched."],
])}
<h3>Commits on the Phase 4 branch (oldest last)</h3>
{table(["Commit", "Date", "Change"], commit_rows)}
<h3>Where things live (Linux workstation)</h3>
{table(["What", "Path or location", "In Git?"], [
    ["Worktree with the branch checked out",
     "<code>~/Documents/Projects/EmberEstimate/.claude/worktrees/palisades-fire-dataset-3de8a5</code>",
     "—"],
    ["Python environment", "<code>~/Documents/Projects/EmberEstimate/.venv</code> (Python 3.14)",
     "no"],
    ["Phase 3 inputs and imagery tiles", "<code>data/phase3/</code> (DINS snapshots, footprints, "
     "NAIP and Maxar block tiles, about 12 GB)", "no"],
    ["Phase 4 inputs and derived tables", "<code>data/active_fire/</code> (raw GOES, VIIRS, HRRR, "
     "DEM, fuels, footprints; detections; forecast rows; predictions)", "no"],
    ["Models and app data", "<code>outputs/</code> (Phase 3 releases and predictions, Phase 4 "
     "models, <code>outputs/explorer/</code>)", "no"],
    ["Result JSON", "<code>reports/active_fire/*.json</code> (repo rule ignores reports)", "no"],
    ["Documents", "<code>docs/ACTIVE_FIRE_*.md</code>, <code>docs/EXPLORER.md</code>, protocol, "
     "decisions, this PDF in <code>output/pdf/</code>", "yes"],
])}
<div class="box warn"><b>On a new computer.</b> A clone of the branch has all the code and
documentation but <b>none of the data</b>. To rerun anything, use the Linux workstation, or
re-acquire Phase 3 (<code>scripts/phase3_sources.py</code>, about 3.7 GB, then
<code>build_phase3.py</code>) and Phase 4 (<code>scripts/active_fire/fetch_inputs.py</code>,
about 1 GB). The Eaton test is locked by <code>reports/active_fire/eaton_test.json</code> on
the workstation and must not be rescored.</div>""")

    html.append("""
<h2>4. Literature and repository review</h2>
<p>All 15 downloaded papers were read or skimmed, with close reading of the five-paper shortlist.
The full table is in <code>docs/ACTIVE_FIRE_REVIEW.md</code>.</p>"""
                + table(["Paper", "What it contributes", "What not to copy"], [
                    ["<b>Farajpoor &amp; Narimani 2026</b>, Palisades GeoAI",
                     "Same fire, same 12,081 DINS universe; 37 pre-fire ring features; random-CV "
                     "AUC 0.921 vs spatial-block 0.753 (logistic 0.756); building count within "
                     "100 m strongest (OR 3.74/SD in the paper, 4.12 in the repo README). MIT repo "
                     "ships the feature table.", "Single event; DINS construction fields "
                     "(excluded for leakage)."],
                    ["<b>Zamanialaei et al. 2025</b>, five California fires",
                     "Structure separation distance; ember exposure concept; five-fire DINS data "
                     "(Berkeley repo, no license).",
                     "Random 80/20 split; post-fire DINS hardening fields; post-fire ELMFIRE "
                     "reconstruction."],
                    ["<b>Wang et al. 2026</b>, WUI-CAST (preprint)",
                     "Dynamic Bayesian network with particle filtering of building reports; "
                     "scores only buildings reported <i>after</i> the forecast "
                     "(Recall@10% 29&rarr;84%, 0&rarr;44%).",
                     "47 scored buildings, one fire, assumed observation model, uncalibrated, no "
                     "public code."],
                    ["<b>Young et al. 2025</b>, neighborhoods as fuel",
                     "Susceptibility vs exposure; features measurable remotely (Table 5).",
                     "Post-fire indices leak."],
                    ["<b>Roberts et al. 2017</b>, cross-validation",
                     "Block CV for structured data; blocks at least the residual autocorrelation "
                     "range.", "—"],
                    ["Others", "Cohen 2000 (10&ndash;40 m ignition zone), Syphard &amp; Keeley "
                     "2019, Syphard 2012, Maranghides 2021 (NIST Camp Fire timeline), FARSITE, "
                     "WRF-SFIRE, Fire-EnSF (MIT), xBD, Guo calibration, Jain review.", ""],
                ])
                + table(["Repository", "License", "Use"], [
                    ["Palisades_Urban_Wildfire_GeoAI (<code>c7515c0f53</code>)", "MIT",
                     "Feature table downloaded for the Stage 1 replication"],
                    ["berkeley-firelab/DINS_data_analysis", "none stated",
                     "Possible third-fire source; licence needed first"],
                    ["Song-Platelet/Fire-EnSF", "MIT", "Perimeter assimilation reference"],
                    ["lautenberger/elmfire", "Commons Clause", "Not used"],
                    ["MariosGalanis/DamageMap", "CC BY-NC-SA", "Phase 3 context"],
                    ["DIUx-xView/xView2_baseline", "BSD-3", "Phase 3 context"],
                    ["WUI-CAST", "—", "No public code found"],
                ]))

    html.append(f"""
<h2>5. Phase 4 method (protocol revision 3 and amendment 1)</h2>
<p>Revision 3 was committed (<code>29738d6</code>) before any Phase 4 model was fitted.
Amendment 1 (<code>d5ac273</code>) was committed after Palisades development and before any
Eaton score.</p>
{table(["Element", "Specification"], [
    ["Fire roles", "Palisades = development (all fitting and choices). Eaton = test, scored once. "
                   "Phase 3 had already read Eaton labels for imagery, so Eaton is "
                   "&ldquo;scored once&rdquo;, not &ldquo;never seen&rdquo;."],
    ["Population (primary)", "DINS residential records (single and multi-family, mixed, mobile "
                             "home), Inaccessible excluded: 9,864 Palisades, 12,180 Eaton. Label: "
                             "Destroyed (&gt;50%) = 1."],
    ["Population (secondary, amendment 1)", "Plus uninspected USA Structures residential "
                                            "footprints &ge; 60 m&sup2;, &gt;15 m from any DINS "
                                            "point, in the fixed region (DINS extent + 600 m), "
                                            "labelled not destroyed: 21,152 Palisades, 41,008 "
                                            "Eaton."],
    ["Issue times", "Hourly for 36 h from the first full hour after discovery (Palisades "
                    "2025-01-07 18:30 UTC; Eaton 2025-01-08 02:18:47 UTC)."],
    ["Information rule", "At <i>t</i>: only detections whose NOAA archive creation time is "
                         "&le; <i>t</i>; the latest HRRR run initialised &le; <i>t</i> &minus; 2 h. "
                         "No perimeters, post-fire imagery, DINS construction fields, assessor "
                         "data or outcomes of other buildings."],
    ["At-risk set", "Outside every known GOES fire-pixel footprint and more than one pixel radius "
                    "from known VIIRS detections. Only these buildings are scored at <i>t</i>."],
    ["Static features", "Footprint area, nearest-building distance, building counts in "
                        "30/100/300 m (USA Structures); elevation, slope, 100 m slope, 300 m TPI, "
                        "northness, eastness (3DEP 10 m); wildland-fuel distance and ring shares "
                        "(LANDFIRE LF2024 FBFM40)."],
    ["Dynamic features", "log distance to the known fire area and to fire in the last 2 h; "
                         "approach rate over 3 h; downwind cosine from the nearest recent "
                         "detection; ember proxy &Sigma; exp(&minus;d/1.5 km)(0.25 + 0.75 cos+); "
                         "front wind speed; building gust; hours since discovery; VIIRS-seen "
                         "flag."],
    ["Models (fixed, no tuning)", "Logistic (median impute, log1p, standardise, C = 1); "
                                  "HistGradientBoosting (depth 4, learning rate 0.05, 300 "
                                  "iterations, L2 1). Sets: S, D, SD. Baselines: prevalence; "
                                  "unfitted &minus;distance."],
    ["Evaluation", "Palisades out-of-fold, GroupKFold(5) over 937.5 m blocks. Per eligible issue "
                   "time (&ge; 50 destroyed and &ge; 50 not): ROC-AUC, average precision, "
                   "Recall@10%, Brier, calibration slope. <b>Primary:</b> mean AUC over eligible "
                   "issues, SD &minus; S logistic, Eaton, 95% interval from 1,000 paired "
                   "block resamples."],
])}
<h3>Data (about 1.0 GB in total, all free and account-free)</h3>
{table(["Source", "Use", "Notes"], [
    ["GOES-18 ABI L2 FDC CONUS (AWS noaa-goes18)", "Fire pixels every 5 min", "576 files, 131 MB; "
     "median creation latency 1.6 min"],
    ["VIIRS I-band enterprise active fires (S-NPP, NOAA-20, NOAA-21)", "375 m fire pixels",
     "30 granules found by range-reading 2,463 headers; median latency 43 min"],
    ["HRRR 10 m wind and gust (AWS)", "Forecast wind", "45 runs &times; leads 3/5/7 h; byte-range "
     "fetch of 820 MB cropped to 3 MB; grid-relative winds rotated"],
    ["ORNL/FEMA USA Structures", "Density; regional population", "23,333 / 50,053 footprints"],
    ["USGS 3DEP; LANDFIRE LF2024", "Terrain; fuels", "Windowed COG reads; ImageServer export"],
    ["WFIGS", "Discovery times, Eaton origin", "Final perimeters for context only"],
    ["Farajpoor feature table", "Stage 1 replication", "5 MB, MIT"],
])}
<p>Detections are assigned to each fire by <b>causal clustering</b>: within 6 km of a seed, or
within 3.5 km of an already-attributed detection available no later. The Palisades seed is
the Pacific Palisades locality, because WFIGS has no Palisades origin. The NIFC incident
infrared-perimeter server returned 404, so fire position comes only from satellites.</p>""")

    html.append(f"""
<h2 class="pagebreak">6. Results</h2>
<h3>Stage 1: static baseline on Palisades (gate passed)</h3>
{table(["Model", "Fold AUC (mean &plusmn; SD)", "Published"], [
    ["Farajpoor M3 predictors, logistic",
     f"{m1['farajpoor_M3_logistic']['fold_auc_mean']:.3f} &plusmn; {m1['farajpoor_M3_logistic']['fold_auc_sd']:.3f}",
     "0.756 &plusmn; 0.092"],
    ["Farajpoor M3 predictors, boosted",
     f"{m1['farajpoor_M3_hgb']['fold_auc_mean']:.3f} &plusmn; {m1['farajpoor_M3_hgb']['fold_auc_sd']:.3f}",
     "XGBoost 0.753 &plusmn; 0.060"],
    ["Farajpoor M3 without assessor fields",
     f"{m1['farajpoor_M3_no_assessor_logistic']['fold_auc_mean']:.3f}", "—"],
    ["Portable static set, logistic / boosted",
     f"{m1['portable_static_logistic_all']['fold_auc_mean']:.3f} / "
     f"{m1['portable_static_hgb_all']['fold_auc_mean']:.3f}", "—"],
])}
<h3>Stage 2: timing audit (gate passed)</h3>
<ul>
<li><b>Palisades:</b> {pal0['at_risk']:,} of {pal0['buildings']:,} residences at risk at
    {ex.local_time(pal0['issue_utc'])}; {pal0['at_risk_destroyed']:,} later destroyed.
    {s2['stage2_gate']['issue_times_meeting_rule']} issue times had &ge; 50 later-destroyed
    at-risk buildings (gate: 2).</li>
<li><b>Eaton:</b> {eat0['at_risk']:,} of {eat0['buildings']:,} at risk at
    {ex.local_time(eat0['issue_utc'])}; every residence was reached by 14:00 UTC.</li>
<li><b>Caveat:</b> GOES footprints are coarse (about 2&ndash;3 km), so &ldquo;reached&rdquo; is
    conservative.</li>
</ul>
<h3>Stage 3: Palisades development (out-of-fold, {len(s3d['eligible_issues'])} eligible issue times)</h3>
{table(["Model (inspected population)", "Mean AUC", "Avg precision", "Recall@10%"],
       model_rows(s3d['models'], s3d['bootstrap']['roc_auc_vs_S_logistic'], keys))}
{table(["Model (regional population)", "Mean AUC", "Avg precision", "Recall@10%"],
       model_rows(s3r['models'], s3r['bootstrap']['roc_auc_vs_S_logistic'], keys))}
<p>Paired differences:</p>
<ul>
<li><b>SD &minus; S, logistic:</b> inspected
    {ci(diff(s3d['bootstrap']['roc_auc_vs_S_logistic'], 'SD_logistic_minus_S_logistic'))};
    regional <b>{ci(diff(s3r['bootstrap']['roc_auc_vs_S_logistic'], 'SD_logistic_minus_S_logistic'))}</b>.</li>
<li><b>Inside the inspected population,</b> the distance ranking is below chance. DINS covers
    only the eventual burn area, which motivated amendment 1.</li>
</ul>
{chart([("Palisades, inspected (out-of-fold)", s3d['models']),
        ("Palisades, regional (out-of-fold)", s3r['models'])],
       "Development: AUC at each hourly issue time (local time)")}""")

    html.append(f"""
<h3>Stage 4: Eaton test, scored once ({len(td['eligible_issues'])} eligible issue times)</h3>
{table(["Model (inspected population)", "Mean AUC [95% CI]", "Avg precision", "Recall@10%"],
       model_rows(td['models'], td['bootstrap']['roc_auc_vs_S_logistic'], keys))}
{table(["Model (regional population)", "Mean AUC [95% CI]", "Avg precision", "Recall@10%"],
       model_rows(tr['models'], tr['bootstrap']['roc_auc_vs_S_logistic'], keys))}
<div class="box"><b>Primary result (inspected, SD &minus; S logistic):</b>
{primary['difference']:+.3f}, 95% interval {ci(primary['ci95'])} &rarr; <b>not supported</b>.
<br><b>Regional secondary:</b>
<ul>
<li>SD &minus; S logistic
    {ci(diff(tr['bootstrap']['roc_auc_vs_S_logistic'], 'SD_logistic_minus_S_logistic'))}.</li>
<li>Boosted SD &minus; S
    {ci(diff(tr['bootstrap']['roc_auc_vs_S_hgb'], 'SD_hgb_minus_S_hgb'))}.</li>
</ul>
<b>Exploratory (not pre-registered), boosted SD &minus; distance only:</b>
<ul>
<li>Regional {ci(explo['regional']['SD_hgb_minus_distance_rank']['ci95'])}.</li>
<li>Inspected {ci(explo['dins']['SD_hgb_minus_distance_rank']['ci95'])}.</li>
<li>The best model is not reliably better than plain distance to the detected fire.</li>
</ul></div>
{chart([("Eaton, inspected (test)", td['models']), ("Eaton, regional (test)", tr['models'])],
       "Test: AUC at each hourly issue time (local time)")}
<h3>Why static models reverse between fires (diagnostics after the test)</h3>
<p>Pooled univariate AUCs, regional population, Palisades &rarr; Eaton:</p>
<ul>
<li>Elevation 0.32 &rarr; 0.97.</li>
<li>Distance to wildland 0.55 &rarr; 0.29.</li>
<li>Downwind cosine 0.80 &rarr; 0.45.</li>
<li>Building gust 0.63 &rarr; 0.81.</li>
</ul>
<p>Destroyed Palisades homes were lower than unburned ones; destroyed Eaton homes were higher
(Altadena foothills above unburned Pasadena). Calibration does not transfer between fires
(slope 0.2&ndash;0.4 for inspected buildings), so the apps show rankings, not
probabilities.</p>
<h3>Interpretation and limitations</h3>
<ul>
<li><b>Interpretation.</b> Fire position and wind locate the burning region. Survival inside it
    depends on unobserved factors: construction, defensible space, firefighting and ember
    micro-exposure.</li>
<li><b>Thin evidence.</b> Two fires, with one test fire and 10 test hours.</li>
<li><b>Coarse data.</b> GOES pixels are coarse, and no aerial or perimeter data were used.</li>
<li><b>Assumptions.</b> The regional analysis assumes uninspected = not destroyed, and the DINS
    labels carry noise.</li>
<li><b>Rights.</b> DINS terms are unconfirmed, so outputs stay local.</li>
</ul>""")

    pc, ec = cards["Palisades"], cards["Eaton"]
    html.append(f"""
<h2>7. Software delivered</h2>
<h3>Phase 4 pipeline</h3>
{table(["Path", "Purpose"], [
    ["<code>src/emberestimate/active_fire/sources.py</code>", "S3 listing; file-name time stamps "
     "(scan start, end, creation); VIIRS header range reads; HRRR <code>.idx</code> byte ranges"],
    ["<code>.../detections.py</code>", "GOES pixel footprints in UTM; VIIRS pixels with "
     "geolocation interpolated from the 64-pixel sampled grid"],
    ["<code>.../dataset.py</code>", "Buildings, static features, causal attribution, HRRR "
     "winds (latency rule, earth-relative rotation), distance to known fire, dynamic features, "
     "ember sum, arrival diagnostics, regional population"],
    ["<code>.../modeling.py</code>", "Fixed models, Recall@k, calibration slope, per-issue "
     "metrics, block bootstrap"],
    ["<code>scripts/active_fire/fetch_inputs.py</code>, <code>build_dataset.py</code>, "
     "<code>stage1_static.py</code>, <code>stage3_dynamic.py</code>, <code>eaton_test.py</code>",
     "Stages (the Eaton test refuses to run twice)"],
    ["<code>scripts/active_fire/run_all.py</code>", "Every stage in order under the memory cap; "
     "<code>--serve</code> or <code>--app-only</code> opens the replay; busy-port fallback. A "
     "full rerun reproduced all results exactly."],
])}
<h3>Apps (local only, loopback)</h3>
{table(["App", "What it does", "Start"], [
    ["Forecast replay (technical)", "Page in <code>app.py</code> behind "
     "<code>EMBER_FORECAST=1</code>: hourly fire overlay, reached vs at-risk homes, model "
     "choice, static-map fallback",
     "<code>.venv/bin/python scripts/active_fire/run_all.py --app-only</code>"],
    ["<b>EmberEstimate Explorer</b> (plain language)",
     "Start page; satellite damage map coloured by model, inspectors or right/wrong "
     "(click-to-open); house page with a drag-to-compare before/after photo, neighbourhood view "
     "and fire timeline; fire replay with play and reveal; &ldquo;Beat the model&rdquo; quiz; "
     "report cards; help. Altair maps over the project's own NAIP and Maxar mosaics (no WebGL, "
     "offline).",
     "<code>.venv/bin/python scripts/run_explorer.py</code> &rarr; http://127.0.0.1:8510"],
])}
{table(["Explorer report card (fair-test houses)", "Palisades", "Eaton"], [
    ["Houses scored", f"{pc['houses']:,}", f"{ec['houses']:,}"],
    ["Accuracy (destroyed vs not)", pct(pc['accuracy'], 1), pct(ec['accuracy'], 1)],
    ["Destroyed houses found", pct(pc['destroyed_caught'], 1), pct(ec['destroyed_caught'], 1)],
    ["Correct when it says destroyed", pct(pc['said_destroyed_correct'], 1),
     pct(ec['said_destroyed_correct'], 1)],
    ["Partly damaged houses called destroyed", pct(pc['damaged_called_destroyed'], 1),
     pct(ec['damaged_called_destroyed'], 1)],
])}
<h3>Quality checks</h3>
<ul>
<li><b>Tests.</b> <code>tests/test_active_fire.py</code> (14) and <code>tests/test_explorer.py</code>
    (10) use synthetic data and skip without their extras (<code>active-fire</code> group in
    <code>pyproject.toml</code>).</li>
<li><b>Suite.</b> 100 passed, 1 skipped; <code>ruff</code> clean; release audit has no findings.</li>
<li><b>CI.</b> Green on PR #2, after a fix for test collection in the minimal CI jobs.</li>
</ul>
<h3>Documentation</h3>
<p><code>docs/ACTIVE_FIRE_REVIEW.md</code>, <code>ACTIVE_FIRE_START.md</code>,
<code>ACTIVE_FIRE_RESULTS.md</code>, <code>EXPLORER.md</code>,
<code>PREREGISTERED_EVALUATION_PROTOCOL.md</code> (revision 3 + amendment 1),
<code>DECISIONS.md</code> (D027&ndash;D036), <code>PROJECT_STATUS.md</code>,
<code>DATA_LICENSES.md</code>, <code>README.md</code>,
<code>SESSION_SUMMARY_2026-11-30.md</code>.</p>""")

    html.append("""
<h2>8. How to run and reproduce</h2>
<pre># On the Linux workstation (data present)
cd ~/Documents/Projects/EmberEstimate/.claude/worktrees/palisades-fire-dataset-3de8a5
~/Documents/Projects/EmberEstimate/.venv/bin/python scripts/run_explorer.py           # Explorer
~/Documents/Projects/EmberEstimate/.venv/bin/python scripts/active_fire/run_all.py --app-only
~/Documents/Projects/EmberEstimate/.venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
#   (rebuilds every stage in about 10 min; the Eaton test is skipped because it is locked)

# On a fresh machine (code only)
git clone https://github.com/erfwn81/EmberEstimate.git && cd EmberEstimate
git checkout codex/active-fire-forecasting-app
python3 -m venv .venv && .venv/bin/pip install -e '.[dev,phase3,active-fire,research]'
.venv/bin/python -m pytest -q        # synthetic tests run without data
# Rerunning the research needs the data: Phase 3 acquisition and build (docs/REPRODUCIBILITY.md)
# then: PYTHONPATH=src .venv/bin/python scripts/active_fire/fetch_inputs.py goes viirs hrrr \\
#        footprints perimeter terrain landfire</pre>""")

    html.append("""
<h2>9. Decision log (added on this branch)</h2>"""
                + table(["ID", "Decision"], [
                    ["D027&ndash;D032", "The user's reading-work decisions (roadmap, reading "
                     "collection, reading-branch publication, five-paper shortlist, study guide, "
                     "publication), renumbered because Phase 3 holds D021&ndash;D026"],
                    ["D033", "Start the branch from Phase 3; gated plan; target = eventual DINS "
                     "destruction given information at <i>t</i>, scored on not-yet-reached "
                     "buildings"],
                    ["D034", "Account-free time-stamped inputs; portable static features; assessor "
                     "fields excluded; protocol revision 3 before fitting; Stage 1 replicated"],
                    ["D035", "Amendment 1: regional secondary population, added before the Eaton "
                     "test"],
                    ["D036", "Eaton scored once; primary not supported; regional result; "
                     "probabilities do not transfer, so rankings only"],
                ]))

    html.append("""
<h2 class="pagebreak">10. Open issues and recommended next steps</h2>
<ol>
<li><b>Decide on the PRs.</b> This is the user's call; never auto-merge. PR #1 (Phase 3 &rarr;
    main) first, then PR #2 (stacked).</li>
<li><b>Fix the geography reversal.</b> Replace absolute static features with
    <i>fire-relative</i> ones: elevation and slope relative to the nearest detection or front,
    position above or below the front, and fuel continuity between fire and house. Develop on
    Palisades. Eaton has now been used, so <b>any new claim needs a new test fire</b>, registered
    in a protocol revision before testing.</li>
<li><b>Add a third fire with timed observations.</b> Camp Fire 2018 (the NIST timeline of
    &gt;2,200 observations) would allow a WUI-CAST-style time-to-impact evaluation; Marshall 2021
    or Tubbs 2017 are alternatives. Check data licences first; the Berkeley DINS CSVs have none.</li>
<li><b>Better fire position.</b> NIROPS or FIRIS infrared perimeters if obtainable; GOES-18
    mesoscale 1-minute sectors; a finer at-risk rule than 2&ndash;3 km GOES pixels.</li>
<li><b>Better static features for both fires.</b> Sentinel-2 vegetation from a public STAC (no
    account) and OSM roads, approaching the Farajpoor set (0.754 vs our portable 0.724).</li>
<li><b>Write it up.</b> Phase 4 and the Explorer are not yet in the paper or thesis sources
    (<code>docs/paper</code>, <code>docs/thesis</code>) or the presentation outline. The
    results doc and this report are ready to adapt.</li>
<li><b>Possible Explorer additions:</b> 3-class (damaged) view, CSV export of disagreements for
    expert label review, neighbourhood summaries, a print-friendly house sheet. Keep it
    local-only.</li>
</ol>
<div class="box good"><b>Suggested first message for the next session:</b><br>
&ldquo;I'm continuing the EmberEstimate project (repo erfwn81/EmberEstimate, branch
codex/active-fire-forecasting-app, draft PR #2). The attached report describes everything done
so far, including the standing rules. Please read it, then help me with: [next step, e.g.
fire-relative static features and choosing a third test fire]. Follow the rules: no AI
attribution in commits, data stays local, register protocols before testing, never
merge.&rdquo;</div>
<h2>Glossary</h2>
<ul>
<li><b>DINS:</b> CAL FIRE Damage Inspection records (No damage / Affected / Minor / Major /
    Destroyed &gt;50%).</li>
<li><b>Issue time:</b> the hour a forecast is made, using only data available then.</li>
<li><b>At-risk:</b> not yet inside the detected fire area.</li>
<li><b>AUC:</b> the probability that a random destroyed home is ranked above a random
    surviving one (0.5 = chance).</li>
<li><b>Recall@10%:</b> the share of later-destroyed at-risk homes in the top-10% warning
    list.</li>
<li><b>Block bootstrap:</b> confidence intervals from resampling 937.5 m blocks.</li>
<li><b>Fair test:</b> houses the damage detector never saw in training (Palisades test blocks,
    all of Eaton).</li>
</ul>
</body></html>""")
    return "\n".join(html)


def main():
    HTML.parent.mkdir(parents=True, exist_ok=True)
    PDF.parent.mkdir(parents=True, exist_ok=True)
    HTML.write_text(build())
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True,
                   capture_output=True)
    print(PDF, PDF.stat().st_size)


if __name__ == "__main__":
    main()
