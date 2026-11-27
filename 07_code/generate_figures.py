"""Regenerates every data figure, results/results.json, results/numbers.tex (LaTeX macros used in the text),
tables/*.tex (generated table rows) and data/*.csv (the data behind every figure).
Run from anywhere:  python code/generate_figures.py      (about 3-6 minutes on a laptop CPU)
Outputs: figures/pdf/<name>.pdf (vector) and figures/previews/<name>.png (300 dpi).
Conceptual TikZ diagrams live in figures/source/ and are exported by code/build_tikz_figures.py."""
import csv, json, math, random, sys
from pathlib import Path
import numpy as np
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import network_analysis as na
import analyses as an

ROOT = HERE.parent
PDF, PNG, RES, TAB, DATA = ROOT / "figures" / "pdf", ROOT / "figures" / "previews", ROOT / "results", ROOT / "tables", ROOT / "data"
for d in (PDF, PNG, RES, TAB, DATA):
    d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- visual identity (colour-blind-safe; colour never used alone)
NAVY, TEAL, ORANGE, GREEN, RED, GREY, BLUE = "#1B2A41", "#1A8A7D", "#E08A1E", "#2E8B57", "#C0392B", "#8C96A3", "#2F6DB5"
LIGHT = "#E6EBF0"
FS = 1.15  # font scale: figures are printed at ~60-70% of their drawn width, so labels must be drawn larger
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8.5 * FS,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.7, "lines.linewidth": 1.4,
                     "savefig.bbox": "tight", "pdf.fonttype": 42, "axes.titlesize": 8.5, "legend.frameon": False})
macros, tables = {}, {}


def save(fig, name):
    fig.savefig(PDF / f"{name}.pdf"); fig.savefig(PNG / f"{name}.png", dpi=300); plt.close(fig)


def M(name, value, fmt="{:.3f}"):
    assert name.isalpha(), name
    macros[name] = value if isinstance(value, str) else fmt.format(value)
    return value


def write_csv(name, header, rows):
    with (DATA / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


# ==================================================================== spectral families (established closed forms)
fam = na.spectral_families(10)
tables["tab_spectral_families"] = "\n".join(rf"{k.capitalize()} & {v['n']} & {v['m']} & {v['a']:.4f} & {v['kf']:.1f} \\" for k, v in fam.items())

# ==================================================================== social: kite (illustrative), karate club (real data)
soc = na.social_case(p=0.1, k=2, runs=5000)
s = soc["summary"]; G = soc["graph"]
for k_, v_, f_ in [("karN", s["n"], "{:d}"), ("karM", s["m"], "{:d}"), ("karDensity", s["density"], "{:.3f}"), ("karASPL", s["avg_shortest_path"], "{:.2f}"),
                   ("karDiam", s["diameter"], "{:d}"), ("karClust", s["clustering"], "{:.2f}"), ("karA", s["a"], "{:.3f}"), ("karKf", s["kf"], "{:.1f}"),
                   ("karNcomm", s["n_communities"], "{:d}"), ("karQ", s["modularity"], "{:.3f}"), ("karFiedlerMis", s["fiedler_misclassified"], "{:d}"),
                   ("karRhoDegEig", s["spearman"]["degree-eigenvector"], "{:.2f}"), ("karRhoBtwEig", s["spearman"]["betweenness-eigenvector"], "{:.2f}"),
                   ("karRhoDegBtw", s["spearman"]["degree-betweenness"], "{:.2f}")]:
    M(k_, v_, f_)
for name, (mean, se) in s["spread"].items():
    key = {"degree": "Deg", "betweenness": "Btw", "closeness": "Clo", "eigenvector": "Eig", "random": "Rand", "greedy": "Greedy"}[name]
    M(f"spread{key}", mean, "{:.2f}"); M(f"spread{key}SE", se, "{:.2f}")
M("karTopClo", ", ".join(str(v) for v in s["top5"]["closeness"][:2]))
tables["tab_social_top"] = "\n".join(
    rf"{nm.capitalize()} & {', '.join(str(v) for v in s['top5'][nm])} & {s['spread'][nm][0]:.2f} $\pm$ {s['spread'][nm][1]:.2f} \\" for nm in ("degree", "betweenness", "closeness", "eigenvector"))

# --- kite: four centralities, four different "most important" people
K = nx.krackhardt_kite_graph()
names = ["Andre", "Beverly", "Carol", "Diane", "Ed", "Fernando", "Garth", "Heather", "Ike", "Jane"]
kpos = {0: (0, 2), 1: (2, 2), 2: (-0.6, 1), 3: (1, 1), 4: (2.6, 1), 5: (0, 0), 6: (2, 0), 7: (1, -1), 8: (1, -2), 9: (1, -3)}
kc = [("Degree", "most direct ties", nx.degree_centrality(K)), ("Closeness", "fewest steps to everyone", nx.closeness_centrality(K)),
      ("Betweenness", "on most shortest routes", nx.betweenness_centrality(K)), ("Eigenvector", "tied to well-connected people", nx.eigenvector_centrality_numpy(K))]
fig, ax = plt.subplots(1, 4, figsize=(7.4, 2.35), gridspec_kw={"wspace": 0.35})
for a, (nm, meaning, c) in zip(ax, kc):
    top = max(c.values()); win = [v for v in K if abs(c[v] - top) < 1e-9]
    nx.draw_networkx_edges(K, kpos, ax=a, edge_color=GREY, width=0.8)
    nx.draw_networkx_nodes(K, kpos, ax=a, node_size=[80 + 380 * c[v] / top for v in K], node_color=[c[v] / top for v in K], cmap="Blues", vmin=0, vmax=1.05,
                           edgecolors=[ORANGE if v in win else NAVY for v in K], linewidths=[2.2 if v in win else 0.5 for v in K])
    nx.draw_networkx_labels(K, kpos, labels={v: names[v][0] for v in K}, font_size=6.5 * FS, ax=a)
    a.set_title(f"{nm}\n{meaning}\ntop: {', '.join(names[v] for v in win)}", fontsize=7.2 * FS); a.axis("off")
save(fig, "social_kite_centrality")
M("kiteDegTop", "Diane"); M("kiteCloTop", "Fernando and Garth"); M("kiteBtwTop", "Heather")
assert [names[v] for v in K if nx.degree_centrality(K)[v] == max(nx.degree_centrality(K).values())] == ["Diane"]
write_csv("social_kite_centrality.csv", ["person"] + [x[0] for x in kc], [[names[v]] + [x[2][v] for x in kc] for v in K])

# --- karate club structure and seeding
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.35), gridspec_kw={"width_ratios": [1.45, 1], "wspace": 0.45})
pos = nx.spring_layout(G, seed=7)
comm_of = {v: i for i, c in enumerate(soc["communities"]) for v in c}
CC = [BLUE, TEAL, ORANGE, "#7B5EA7"]
btw = soc["centrality"]["betweenness"]
nx.draw_networkx_edges(G, pos, ax=ax[0], edge_color=GREY, alpha=0.6, width=0.6)
for shape, side in (("o", "Mr. Hi"), ("s", "Officer")):
    nd = [v for v in G if soc["club"][v] == side]
    nx.draw_networkx_nodes(G, pos, nodelist=nd, node_shape=shape, ax=ax[0], node_size=[45 + 800 * btw[v] for v in nd],
                           node_color=[CC[comm_of[v] % 4] for v in nd], edgecolors="white", linewidths=0.6)
nx.draw_networkx_labels(G, pos, labels={v: str(v) for v in G if btw[v] > 0.05}, font_size=6.5 * FS, ax=ax[0])
ax[0].set_title("(a) Louvain communities (colour), betweenness (size),\nfaction joined after the split (circle / square)"); ax[0].axis("off")
order = ["random", "closeness", "betweenness", "degree", "eigenvector", "greedy"]
vals = [s["spread"][k][0] for k in order]; errs = [1.96 * s["spread"][k][1] for k in order]
ax[1].barh(order, vals, xerr=errs, color=[GREY, ORANGE, BLUE, BLUE, BLUE, NAVY], capsize=2, hatch=["//", "", "", "", "", ""])
for i, v in enumerate(vals):
    ax[1].text(v + 0.15, i, f"{v:.2f}", va="center", fontsize=7 * FS)
ax[1].set_xlabel("expected members informed (two seeds)"); ax[1].set_title("(b) Independent cascade, p = 0.1, 5,000 runs")
save(fig, "social_karate")
write_csv("social_seed_rules.csv", ["rule", "mean_spread", "standard_error"], [[k, *s["spread"][k]] for k in order])

# --- one spreading run and reach probability
def cascade_steps(Gr, seeds, p, rng):
    active, frontier, steps = set(seeds), list(seeds), [set(seeds)]
    while frontier:
        new = list(dict.fromkeys(v for u in frontier for v in Gr.neighbors(u) if v not in active and rng.random() < p))
        active |= set(new); frontier = new
        if new: steps.append(set(active))
    return steps
seeds_eg = s["greedy_seeds"]; target = round(s["spread"]["greedy"][0])
for rs in range(1000):
    st = cascade_steps(G, seeds_eg, 0.1, random.Random(rs))
    if len(st[-1]) == target and len(st) >= 3: break
hits = np.zeros(G.number_of_nodes()); rh = random.Random(na.SEED)
for _ in range(5000):
    for v in cascade_steps(G, seeds_eg, 0.1, rh)[-1]: hits[v] += 1
reach = hits / 5000
M("exampleRunSize", len(st[-1]), "{:d}"); M("exampleRunSteps", len(st) - 1, "{:d}")
others = [v for v in G if v not in seeds_eg]
M("reachMax", max(reach[v] for v in others), "{:.2f}"); M("reachMin", min(reach[v] for v in others), "{:.2f}")
fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.3))
for a, (k_, title) in zip(ax[:3], [(0, "Start: two seeds"), (1, "After step 1"), (len(st) - 1, f"End of example run ({len(st[-1])} informed)")]):
    on = st[k_]
    nx.draw_networkx_edges(G, pos, ax=a, edge_color=GREY, alpha=0.5, width=0.5)
    nx.draw_networkx_nodes(G, pos, ax=a, node_size=26, node_shape="o", node_color=[NAVY if v in seeds_eg else (GREEN if v in on else LIGHT) for v in G], edgecolors=NAVY, linewidths=0.3)
    a.set_title(title, fontsize=7.5 * FS); a.axis("off")
nx.draw_networkx_edges(G, pos, ax=ax[3], edge_color=GREY, alpha=0.5, width=0.5)
sc = nx.draw_networkx_nodes(G, pos, ax=ax[3], node_size=26, node_color=[reach[v] for v in G], cmap="cividis", vmin=0, vmax=1, edgecolors=NAVY, linewidths=0.3)
ax[3].set_title("Share of 5,000 runs in which\neach member is reached", fontsize=7.5 * FS); ax[3].axis("off")
fig.colorbar(sc, ax=ax[3], fraction=0.05)
save(fig, "social_diffusion_steps")
write_csv("social_reach_probability.csv", ["member", "reach_probability"], [[v, reach[v]] for v in G])

# --- outcome validity: does centrality predict the spread a single person starts?
so = an.social_outcome()
for k_, short in [("degree", "Deg"), ("betweenness", "Btw"), ("closeness", "Clo"), ("eigenvector", "Eig"), ("pagerank", "PR")]:
    M(f"rhoSingle{short}", so["rho"][k_], "{:.2f}")
spread1 = so["spread"]; eig = soc["centrality"]["eigenvector"]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.1), gridspec_kw={"width_ratios": [1.2, 1], "wspace": 0.4})
ax[0].scatter([eig[v] for v in G], [spread1[v] for v in G], s=18, color=BLUE, edgecolors=NAVY, linewidths=0.4)
for v in (0, 33, 31):
    ax[0].annotate(str(v), (eig[v], spread1[v]), fontsize=7 * FS, xytext=(3, 2), textcoords="offset points")
ax[0].set_xlabel("eigenvector centrality"); ax[0].set_ylabel("expected spread from this member alone")
ax[0].set_title(f"(a) One seed: centrality predicts reach (Spearman {so['rho']['eigenvector']:.2f})")
ms = ["degree", "betweenness", "closeness", "eigenvector", "pagerank"]
ax[1].bar(range(5), [so["rho"][m] for m in ms], color=BLUE); ax[1].set_xticks(range(5), ms, rotation=25, fontsize=7 * FS)
ax[1].set_ylim(0, 1); ax[1].set_ylabel("Spearman correlation with single-seed spread")
ax[1].set_title("(b) All five indices, 34 members, 2,000 runs each")
save(fig, "social_outcome_validity")

# ==================================================================== management: supply network (hypothetical) and ensemble (synthetic)
sup = na.supply_case(); ss = sup["summary"]
M("supFlow", ss["max_flow"], "{:.0f}"); M("supDemand", ss["total_demand"], "{:.0f}"); M("supShortfall", 1 - ss["max_flow"] / ss["total_demand"])
M("supCut", ", ".join(f"{u}--{v}" if v != "SNK" else f"{u} demand" for u, v in ss["cut_edges"]))
M("supTopBtw", ss["top_betweenness"][0]); M("supTopLoss", ss["top_flow_loss"][0])
M("supLossTop", ss["node_flow_loss"][ss["top_flow_loss"][0]]); M("supLossP", ss["node_flow_loss"]["P2"]); M("supLossDone", ss["node_flow_loss"]["D1"])
M("supMST", ss["mst_length"], "{:.0f}"); M("supNet", ss["network_length"], "{:.0f}"); M("supMSTedges", ss["mst_edges"], "{:d}"); M("supNetEdges", ss["network_edges"], "{:d}")
M("supNetBridges", ss["network_bridges"], "{:d}"); M("supAnet", ss["a_network"]); M("supAmst", ss["a_mst"]); M("supKfNet", ss["kf_network"], "{:.1f}"); M("supKfMst", ss["kf_mst"], "{:.1f}")
M("supDijkstra", r"\textrightarrow{}".join(ss["dijkstra_S3_M3"])); M("supDijkstraKm", ss["dijkstra_S3_M3_km"], "{:.0f}")
core = sup["core"]; tier = {"S": 0, "P": 1, "D": 2, "M": 3}; layer = {}
for n in core: layer.setdefault(tier[n[0]], []).append(n)
spos = {n: (tier[n[0]], -i + (len(v) - 1) / 2) for t, v in layer.items() for i, n in enumerate(sorted(v))}
cut = {(u, v) for u, v in ss["cut_edges"] if v != "SNK"}
loss = ss["node_flow_loss"]; btw_core = ss["betweenness"]; bmax = max(btw_core.values())
M("rhoSupplyExample", spearmanr([btw_core[n] for n in core], [loss[n] for n in core])[0], "{:.2f}")
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.4), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.3})
for u, v, cap, _ in na.SUPPLY_EDGES:
    (x0, y0), (x1, y1) = spos[u], spos[v]
    ax[0].annotate("", xy=(x1 - 0.08, y1), xytext=(x0 + 0.08, y0), arrowprops=dict(arrowstyle="-|>", lw=0.4 + cap / 25, color=RED if (u, v) in cut else GREY, ls="--" if (u, v) in cut else "-", shrinkA=4, shrinkB=4))
for n, (x, y) in spos.items():
    ax[0].scatter(x, y, s=330, c=[plt.cm.cividis(1 - 1.6 * loss[n])], edgecolors=NAVY, linewidths=0.6, zorder=3)
    ax[0].text(x, y, n, ha="center", va="center", fontsize=7 * FS, zorder=4, color="white" if loss[n] > 0.2 else NAVY)
for t, lab in enumerate(["Suppliers", "Plants", "Distribution", "Markets"]):
    ax[0].text(t, 3.0, lab, ha="center", fontsize=8 * FS)
ax[0].set_xlim(-0.4, 3.4); ax[0].set_ylim(-2.7, 3.3); ax[0].axis("off")
ax[0].set_title("(a) Arrow width = capacity; red dashed = minimum cut;\ndarker node = more delivery lost if it is removed")
nds = sorted(core, key=lambda n: -loss[n])[:8]; x = np.arange(len(nds))
ax[1].bar(x - 0.2, [loss[n] for n in nds], 0.4, color=NAVY, label="share of maximum flow lost")
ax[1].bar(x + 0.2, [btw_core[n] / bmax for n in nds], 0.4, color=ORANGE, hatch="//", label="betweenness (max = 1)")
ax[1].set_xticks(x, nds); ax[1].legend(fontsize=7 * FS, loc="upper right", frameon=False); ax[1].set_ylim(0, 1.45); ax[1].set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax[1].set_title("(b) Operational vs structural ranking")
save(fig, "supply_network")
write_csv("supply_node_criticality.csv", ["node", "flow_loss_share", "betweenness"], [[n, loss[n], btw_core[n]] for n in core])

ens = an.supply_ensemble()
M("ensN", ens["n"], "{:d}"); M("ensRhoMed", ens["rho_median"], "{:.2f}"); M("ensRhoLo", ens["rho_p10"], "{:.2f}"); M("ensRhoHi", ens["rho_p90"], "{:.2f}")
M("ensTopSame", 100 * ens["share_top_betweenness_is_most_critical"], "{:.0f}"); M("ensTopThree", ens["top3_overlap_mean"], "{:.2f}")
M("ensRhoMid", ens["rho_median_plants_dcs"], "{:.2f}"); M("ensRhoMidUndef", ens["rho_undefined_plants_dcs"], "{:d}")
fig, ax = plt.subplots(figsize=(7.2, 1.65))
ax.hist(ens["rhos"], bins=24, color=BLUE, edgecolor="white")
ax.axvline(ens["rho_median"], color=ORANGE, ls="--", lw=1.4); ax.text(ens["rho_median"] + 0.02, ax.get_ylim()[1] * 0.9, f"median {ens['rho_median']:.2f}", color=NAVY, fontsize=7.5 * FS)
ax.set_xlabel("Spearman correlation: betweenness vs delivery lost"); ax.set_ylabel("number of networks")
ax.set_title(f"{ens['n']} random layered supply networks (synthetic)")
save(fig, "supply_ensemble")

# --- routes vs minimum spanning tree
U = nx.Graph(); U.add_weighted_edges_from([(u, v, d) for u, v, _, d in na.SUPPLY_EDGES], weight="length")
T_mst = nx.minimum_spanning_tree(U, weight="length")
route = ss["dijkstra_S3_M3"]; route_edges = {frozenset(e) for e in zip(route, route[1:])}
fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
for a, mode in zip(ax, ("route", "mst")):
    for u, v, d in U.edges(data="length"):
        (x0, y0), (x1, y1) = spos[u], spos[v]
        on = frozenset((u, v)) in route_edges if mode == "route" else T_mst.has_edge(u, v)
        a.plot([x0, x1], [y0, y1], color=(ORANGE if mode == "route" else TEAL) if on else LIGHT, lw=2.4 if on else 1.0, ls="-" if on or mode == "route" else "--", zorder=1)
        a.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, f"{d:.0f}", fontsize=5.5 * FS, ha="center", color=GREY)
    for nd, (x_, y_) in spos.items():
        a.scatter(x_, y_, s=170, color="white", edgecolors=NAVY, zorder=2); a.text(x_, y_, nd, ha="center", va="center", fontsize=6.5 * FS, zorder=3)
    a.set_xlim(-0.4, 3.4); a.set_ylim(-2.7, 2.7); a.axis("off")
ax[0].set_title(f"(a) Shortest route S3 to M3 (Dijkstra): {ss['dijkstra_S3_M3_km']:.0f} km")
ax[1].set_title(f"(b) Minimum spanning tree: {ss['mst_length']:.0f} km instead of {ss['network_length']:.0f} km;\nevery remaining link is a single point of failure")
save(fig, "supply_routes_mst")

# --- critical path (Gantt)
proj = na.project_case()
M("cpmDuration", proj["duration"], "{:d}"); M("cpmPath", r" \textrightarrow{} ".join(t.split(" ", 1)[1] for t in proj["critical_path"]))
tables["tab_cpm"] = "\n".join(rf"{t.split(' ',1)[0]} & {t.split(' ',1)[1]} & {na.PROJECT[t][0]} & {', '.join(p.split(' ')[0] for p in na.PROJECT[t][1]) or '--'} & {proj['slack'][t]} \\" for t in na.PROJECT)
Dg = nx.DiGraph()
for t_, (dur, pre) in na.PROJECT.items():
    Dg.add_node(t_, dur=dur); Dg.add_edges_from((p_, t_) for p_ in pre)
es = {}
for t_ in nx.topological_sort(Dg):
    es[t_] = max((es[p_] + Dg.nodes[p_]["dur"] for p_ in Dg.predecessors(t_)), default=0)
fig, ax = plt.subplots(figsize=(7.2, 2.8))
for i, t_ in enumerate(na.PROJECT):
    dur, slack = na.PROJECT[t_][0], proj["slack"][t_]
    ax.barh(i, dur, left=es[t_], color=RED if slack == 0 else BLUE, height=0.55)
    if slack: ax.barh(i, slack, left=es[t_] + dur, color="none", edgecolor=GREY, hatch="///", height=0.55, lw=0.5)
    ax.text(es[t_] + dur / 2, i, f"{dur} wk", ha="center", va="center", color="white", fontsize=6.5 * FS)
ax.set_yticks(range(len(na.PROJECT)), list(na.PROJECT), fontsize=7 * FS); ax.invert_yaxis()
ax.set_xlabel("week"); ax.set_xlim(0, proj["duration"] + 0.5); ax.axvline(proj["duration"], color=NAVY, ls=":", lw=1)
ax.legend(handles=[Patch(color=RED, label="critical (no slack)"), Patch(color=BLUE, label="has slack"), Patch(facecolor="none", edgecolor=GREY, hatch="///", label="slack")],
          fontsize=7 * FS, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
ax.set_title(f"Hypothetical installation project: {proj['duration']} weeks, set by the critical path")
save(fig, "supply_cpm_gantt")

# ==================================================================== metric-transferability matrix (author's assessment)
MATRIX = [  # metric, social, management, engineering infrastructure  (D = direct, A = adapt, X = misleading if used as-is)
    ("Degree", "D", "A", "A"), ("Betweenness", "A", "X", "A"), ("Closeness", "A", "A", "A"), ("Eigenvector", "D", "A", "X"),
    ("PageRank", "A", "A", "X"), ("Shortest path", "A", "D", "D"), ("Density", "D", "A", "A"), ("Clustering coefficient", "D", "A", "X"),
    ("Algebraic connectivity", "A", "A", "A"), ("Kirchhoff index", "X", "A", "A"), ("Minimum spanning tree", "X", "D", "A"),
    ("Minimum cut / max flow", "X", "D", "D"), ("Network efficiency", "A", "A", "A"), ("Dominating set", "A", "D", "A"), ("Set cover", "A", "D", "D")]
fig, ax = plt.subplots(figsize=(4.4, 4.6))
sty = {"D": dict(marker="o", color=GREEN, mec=NAVY, ms=10), "A": dict(marker="o", color="white", mec=ORANGE, mew=1.8, ms=10), "X": dict(marker="X", color=RED, mec=NAVY, ms=10)}
for i, (m_, *cells) in enumerate(MATRIX):
    for j, c in enumerate(cells):
        ax.plot(j, -i, ls="", **sty[c])
ax.set_xticks(range(3), ["Social\nscience", "Management\n/ OR", "Engineering\ninfrastructure"]); ax.xaxis.tick_top()
ax.set_yticks([-i for i in range(len(MATRIX))], [m_[0] for m_ in MATRIX]); ax.set_xlim(-0.6, 2.6)
for sp_ in ax.spines.values(): sp_.set_visible(False)
ax.tick_params(length=0); ax.grid(axis="y", color=LIGHT, lw=0.6)
ax.legend(handles=[Line2D([], [], ls="", **sty["D"], label="use directly"), Line2D([], [], ls="", **sty["A"], label="adapt or qualify"),
                   Line2D([], [], ls="", **sty["X"], label="misleading as-is")], fontsize=6.8 * FS, loc="upper center", bbox_to_anchor=(0.45, -0.01), ncol=3)
save(fig, "framework_metric_matrix")
write_csv("framework_metric_matrix.csv", ["metric", "social", "management", "engineering"], MATRIX)

# ==================================================================== literature-search log (from code/literature_search.py)
ls_file = DATA / "literature_search.csv"
if ls_file.exists():
    rows_ls = list(csv.DictReader(ls_file.open(encoding="utf-8")))
    esc = lambda t: t.replace("&", r"\&").replace('"', "''").replace("_", r"\_")
    tables["tab_literature_search"] = "\n".join(rf"{r_['query_id'][:3]} & {esc(r_['query_id'][4:])} & {esc(r_['openalex_search'])} & {int(r_['n_records']):,} \\" for r_ in rows_ls)
    M("searchDate", rows_ls[0]["date"])

# ==================================================================== outputs
def clean(o):
    if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items() if not isinstance(v, nx.Graph)}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)): return o.item()
    if isinstance(o, float) and math.isinf(o): return "inf"
    return o
out = {"social": clean(s), "social_outcome": clean(so["rho"]), "supply": clean(ss), "supply_ensemble": clean({k: v for k, v in ens.items() if k != "rhos"}),
       "project": clean(proj), "spectral_families": fam}
(RES / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
(RES / "numbers.tex").write_text("% Generated by code/generate_figures.py -- do not edit\n" + "\n".join(rf"\newcommand{{\{k}}}{{{v}}}" for k, v in macros.items()) + "\n", encoding="utf-8")
for nm, body in tables.items():
    (TAB / f"{nm}.tex").write_text(body + "\n", encoding="utf-8")
print(f"wrote {len(macros)} macros, {len(tables)} tables, {len(list(PDF.glob('*.pdf')))} PDFs")
