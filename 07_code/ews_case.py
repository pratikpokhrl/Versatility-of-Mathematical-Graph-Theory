"""Engineering case: selected results of the Melamchi EWS study (Pokhrel, manuscript in preparation; v0.3 of 21-23 Nov 2026).
Reads the study's own result files in ../11_phase10_publication (no new simulation), checks each value against the
numbers printed in the study's manuscript (latex_v03/main.tex), draws two NEW figures for this paper and writes
results/numbers_ews.tex and data/ews_usage_register.csv (which results of the EWS study this paper uses)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "11_phase10_publication"
MS = SRC / "latex_v03" / "main.tex"
NAVY, TEAL, ORANGE, RED, GREY, BLUE = "#1B2A41", "#1A8A7D", "#E08A1E", "#C0392B", "#8C96A3", "#2F6DB5"
FS = 1.3  # font scale: figures are printed at ~60-70% of their drawn width, so labels must be drawn larger
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5 * FS,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.bbox": "tight", "pdf.fonttype": 42})

base = {r["design"]: r for r in csv.DictReader(open(SRC / "ensemble_baselines.csv"))}
lam = {r["design"]: r for r in csv.DictReader(open(SRC / "lambda2_vs_coverage.csv")) if r["set"] == "A"}
tcuts = list(csv.DictReader(open(SRC / "timing_induced_cuts_pairs.csv")))
ms = MS.read_text(encoding="utf-8")

# designs shown here, with the labels used in the EWS manuscript (its Table "designs") and in this paper
RULES = [("River betweenness", "M8a_river_betweenness", "centrality"), ("Radio closeness / degree", "M8b_comm_closeness", "centrality"),
         ("Algebraic connectivity rule", "M8c_lambda2", "centrality"), ("Algebraic connectivity rule (bank units)", "M8c_lambda2_BKonly", "centrality"),
         ("Uniform spacing (bank units)", "M1_uniform_BK", "heuristic"), ("Coverage-only optimum", "OPT_nominal", "blind"),
         ("Worst-single-failure optimum", "OPT_robust_k1 (this work)", "aware"), ("Expected-coverage optimum, variant 1", "OPT_expected (this work)", "aware"),
         ("Expected-coverage optimum, variant 2", "q01_B8 (Phase 7 ref)", "aware")]  # EWS labels D0, D5, D2, D1
f3 = lambda x: f"{float(x):.3f}"
for lab, key, _ in RULES:                                  # every value must appear in the EWS manuscript's printed tables/text
    for col in ("nominal13", "expected13"):
        assert f3(base[key][col]) in ms, (lab, col, f3(base[key][col]))
assert len(tcuts) == 144 and "\\textbf{144}" in ms and "287 two-sensor designs" in ms
assert f3(lam["OPT_expected (this work)"]["lambda2"]) == "0.466" and f3(lam["recommended_B8"]["lambda2"]) == "0.466"
assert f3(lam["OPT_expected (this work)"]["A_expected"]) == "0.804" and f3(lam["recommended_B8"]["A_expected"]) == "0.854"
assert f3(lam["q01_B8 (Phase 7 ref)"]["lambda2"]) == "1.000" and f3(lam["q01_B8 (Phase 7 ref)"]["A_expected"]) == "0.810"
blind = [k for k, r in lam.items() if r["temporal_cut"] != "none" and not k.startswith("OPT_expected_seed")]
assert all(float(lam[k]["lambda2"]) == 0 for k in blind)
lo, hi = min(float(lam[k]["A_expected"]) for k in blind), max(float(lam[k]["A_expected"]) for k in blind)
assert (f3(lo), f3(hi)) == ("0.073", "0.693") and "0.073 to 0.693" in ms
for s in ("8.4\\,\\%", "97.8\\,\\%", "0.996", "Relay R00 is a temporal cut"):
    assert s in ms, s

# ---- figure 1: placement rules, without and with random failures (13 design floods)
fig, ax = plt.subplots(figsize=(6.4, 2.45))
col = {"centrality": ORANGE, "heuristic": GREY, "blind": RED, "aware": TEAL}
for i, (lab, key, kind) in enumerate(RULES):
    y = -i; n, e = float(base[key]["nominal13"]), float(base[key]["expected13"])
    ax.plot([e, n], [y, y], color=GREY, lw=1)
    ax.scatter(n, y, s=36, facecolor="white", edgecolor=col[kind], lw=1.5, zorder=3)
    ax.scatter(e, y, s=36, color=col[kind], zorder=3)
    ax.text(-0.02, y, lab, ha="right", va="center", fontsize=8 * FS)
    ax.text(e - 0.02 if e < n else e + 0.02, y, f"{e:.3f}", ha="right" if e < n else "left", va="center", fontsize=7 * FS, color=col[kind])
ax.set_xlim(0, 1.02); ax.set_yticks([]); ax.spines["left"].set_visible(False)
ax.set_xlabel("population-weighted share warned at least 15 min ahead (13 design floods)")
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], ls="", marker="o", mfc="white", mec=NAVY, label="no failures"),
                   Line2D([], [], ls="", marker="o", color=NAVY, label="with random device and link failures"),
                   Line2D([], [], ls="", marker="s", color=ORANGE, label="centrality-based rule"),
                   Line2D([], [], ls="", marker="s", color=TEAL, label="failure-aware design"),
                   Line2D([], [], ls="", marker="s", color=GREY, label="spacing heuristic"),
                   Line2D([], [], ls="", marker="s", color=RED, label="coverage-only (failure-blind) design")],
          loc="lower left", bbox_to_anchor=(0.0, -0.62), ncol=2, frameon=False, fontsize=7.5 * FS)
for p in (ROOT / "figures" / "pdf", ROOT / "figures" / "previews"): p.mkdir(parents=True, exist_ok=True)
fig.savefig(ROOT / "figures" / "pdf" / "ews_rules.pdf"); fig.savefig(ROOT / "figures" / "previews" / "ews_rules.png", dpi=300); plt.close(fig)

# ---- figure 2: algebraic connectivity cannot rank designs (60 ensemble floods, batch A)
fig, ax = plt.subplots(figsize=(7.2, 2.0))
seen = set()
for k, r in lam.items():
    if k.startswith("OPT_expected_seed"): continue
    x, y = float(r["lambda2"]), float(r["A_expected"]); aware = r["temporal_cut"] == "none"
    sig = (round(x, 3), round(y, 3))
    if sig in seen: continue
    seen.add(sig)
    ax.scatter(x, y, s=34, color=TEAL if aware else ORANGE, marker="o" if aware else "s", zorder=3, edgecolor="white", lw=0.5)
ax.annotate("same algebraic connectivity,\ndifferent coverage", xy=(0.466, 0.83), xytext=(0.55, 0.6), fontsize=7.5 * FS,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.8))
ax.annotate("all designs with a\nsingle point of failure", xy=(0.0, 0.40), xytext=(0.12, 0.17), fontsize=7.5 * FS,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.8))
ax.set_xlabel("algebraic connectivity of the design's radio graph"); ax.set_ylabel("expected coverage (60 ensemble floods)")
ax.set_xlim(-0.05, 1.08); ax.set_ylim(0, 0.95)
fig.savefig(ROOT / "figures" / "pdf" / "ews_lambda2.pdf"); fig.savefig(ROOT / "figures" / "previews" / "ews_lambda2.png", dpi=300); plt.close(fig)

# ---- macros and usage register
v = lambda key, c: f3(base[key][c])
mac = {"ewsBlindNom": v("OPT_nominal", "nominal13"), "ewsBlindExp": v("OPT_nominal", "expected13"),
       "ewsAwareMin": min(v(k, "expected13") for _, k, t in RULES if t == "aware"), "ewsAwareMax": max(v(k, "expected13") for _, k, t in RULES if t == "aware"),
       "ewsRiverBtw": v("M8a_river_betweenness", "expected13"), "ewsCloseness": v("M8b_comm_closeness", "expected13"),
       "ewsLamRule": v("M8c_lambda2", "expected13"), "ewsLamRuleBk": v("M8c_lambda2_BKonly", "expected13"),
       "ewsUniform": v("M1_uniform_BK", "expected13"), "ewsTcut": len(tcuts), "ewsPairs": 287,
       "ewsLamEq": "0.466", "ewsLamEqLow": f3(lam["OPT_expected (this work)"]["A_expected"]), "ewsLamEqHigh": f3(lam["recommended_B8"]["A_expected"]),
       "ewsLamOneCov": f3(lam["q01_B8 (Phase 7 ref)"]["A_expected"]), "ewsBlindLo": f3(lo), "ewsBlindHi": f3(hi),
       "ewsBankLost": "8.4", "ewsChanLost": "97.8"}
(ROOT / "results" / "numbers_ews.tex").write_text("% generated by code/ews_case.py from the EWS study's result files\n" +
    "\n".join(rf"\newcommand{{\{k}}}{{{x}}}" for k, x in mac.items()) + "\n", encoding="utf-8")
reg = [("expected/nominal coverage of 9 designs on 13 design floods", "ensemble_baselines.csv; EWS manuscript Table 'Eighteen designs at budget 8'", "Fig. ews_rules; text"),
       ("algebraic connectivity vs batch-A coverage", "lambda2_vs_coverage.csv; EWS manuscript Section 'Why algebraic connectivity cannot rank designs'", "Fig. ews_lambda2; text"),
       ("144 of 287 statically 2-connected two-sensor designs have a timing-induced cut", "timing_induced_cuts_pairs.csv; EWS manuscript Section 'Temporal cuts'", "text"),
       ("8.4% of bank and 97.8% of in-channel detections destroyed within confirmation", "EWS manuscript Section 'Temporal warning feasibility in one flood'", "text"),
       ("failure-blind optimum loses all coverage after one relay failure (R00 is a temporal cut)", "EWS manuscript Section RQ1", "text")]
with open(ROOT / "data" / "ews_usage_register.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["result used", "source in the EWS study", "where used in this paper"]); w.writerows(reg)
print(mac)
