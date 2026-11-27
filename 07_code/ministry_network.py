"""Nepal's May 2026 federal ministry restructuring as a network (documented public sources, see data/*.csv).
Nodes: pre-2026 ministries and transferred departments (left) and the 18 post-2026 ministries (right).
Edge: functions of a predecessor went to a successor (solid = documented, dashed = inferred from the ministry name).
Outputs: figures/pdf|previews/ministry_restructuring.*, tables/tab_ministries.tex, results/numbers_ministries.tex."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
NAVY, TEAL, ORANGE, RED, GREY, LIGHT = "#1B2A41", "#1A8A7D", "#E08A1E", "#C0392B", "#8C96A3", "#E6EBF0"
FS = 1.45  # font scale: figures are printed at ~60-70% of their drawn width, so labels must be drawn larger
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8 * FS,
                     "savefig.bbox": "tight", "pdf.fonttype": 42})

rows = list(csv.DictReader(open(ROOT / "data" / "nepal_ministries_2026.csv", encoding="utf-8")))
short = lambda s: s.replace("Ministry of ", "").replace("Office of the Prime Minister and Council of Ministers", "Prime Minister's Office (PMO)")
G = nx.DiGraph()
for r in rows:
    succ = short(r["ministry"])
    G.add_node(succ, side="after")
    for p in r["predecessors (* = link inferred from the ministry name)"].split(";"):
        inferred = p.strip().endswith("*"); p = short(p.strip().rstrip("*"))
        G.add_node(p if p != succ else p + " ", side="before")
        G.add_edge(p if p != succ else p + " ", succ, inferred=inferred)

after = [n for n, d in G.nodes(data=True) if d["side"] == "after"]
before = [n for n, d in G.nodes(data=True) if d["side"] == "before"]
ministries_before = [n for n in before if not n.startswith(("IT functions", "intelligence"))]
indeg = {n: G.in_degree(n) for n in after}
outdeg = {n: G.out_degree(n) for n in before}
hubs = sorted([n for n in after if indeg[n] >= 2], key=lambda n: (-indeg[n], n))
split = sorted([n for n in ministries_before if outdeg[n] >= 2])
assert len(after) == 18, len(after)                                         # the official post-2026 count
assert len(ministries_before) == 22, len(ministries_before)                 # reconstructed pre-2026 list (incl. PMO)

# ---- figure: two-column restructuring network
order_a = sorted(after, key=lambda n: (-indeg[n], n)); pos = {}
for i, n in enumerate(order_a): pos[n] = (1.0, -i)
y_of = {n: pos[n][1] for n in order_a}
order_b = sorted(before, key=lambda n: (min(y_of[s] for s in G.successors(n)) * -1, n))
order_b = sorted(before, key=lambda n: -sum(y_of[s] for s in G.successors(n)) / G.out_degree(n))
k = (len(order_a) - 1) / (len(order_b) - 1)
for i, n in enumerate(order_b): pos[n] = (0.0, -i * k)
fig, ax = plt.subplots(figsize=(6.5, 6.2))
for u, v, d in G.edges(data=True):
    hub = indeg[v] >= 2 or u.startswith(("IT functions", "intelligence"))
    ax.plot([pos[u][0] + 0.02, pos[v][0] - 0.02], [pos[u][1], pos[v][1]], ls="--" if d["inferred"] else "-",
            color=ORANGE if hub else GREY, lw=1.3 if hub else 0.7, zorder=1)
for n in before:
    c = RED if n.startswith(("IT functions", "intelligence")) else (TEAL if outdeg[n] >= 2 else NAVY)
    ax.scatter(*pos[n], s=18, color=c, zorder=2); ax.text(pos[n][0] - 0.07, pos[n][1], n.strip(), ha="right", va="center", fontsize=6.3 * FS, color=c)
for n in after:
    s = 18 + 26 * (indeg[n] - 1)
    ax.scatter(*pos[n], s=s, color=ORANGE if indeg[n] >= 2 else NAVY, zorder=2)
    ax.text(pos[n][0] + 0.07, pos[n][1], f"{n}  ({indeg[n]})", ha="left", va="center", fontsize=6.3 * FS)
ax.text(-0.07, 1.0, "Before May 2026 (22 ministries,\nplus 2 transferred departments)", ha="right", fontsize=7.5 * FS, weight="bold")
ax.text(1.07, 1.0, "After May 2026 (18 ministries;\npredecessor units in brackets)", ha="left", fontsize=7.5 * FS, weight="bold")
ax.set_xlim(-1.15, 2.15); ax.axis("off")
for p_ in (ROOT / "figures" / "pdf", ROOT / "figures" / "previews"): p_.mkdir(parents=True, exist_ok=True)
fig.savefig(ROOT / "figures" / "pdf" / "ministry_restructuring.pdf"); fig.savefig(ROOT / "figures" / "previews" / "ministry_restructuring.png", dpi=300); plt.close(fig)

# ---- table and macros
esc = lambda s: s.replace("&", r"\&")
tab = [rf"{esc(n)} & {indeg[n]} & {esc('; '.join(sorted(p.strip() for p in G.predecessors(n))))} \\" for n in hubs]
(ROOT / "tables" / "tab_ministries.tex").write_text("\n".join(tab) + "\n", encoding="utf-8")
ev = list(csv.DictReader(open(ROOT / "data" / "nepal_ministry_events_2018.csv", encoding="utf-8")))
mac = {"minBefore": len(ministries_before), "minAfter": len(after), "minHubs": len(hubs), "minSplit": len(split),
       "minUnchanged": sum(1 for r in rows if r["status"].startswith("unchanged")),
       "minInferred": sum(1 for _, _, d in G.edges(data=True) if d["inferred"]), "minEdges": G.number_of_edges(),
       "minMaxIn": max(indeg.values())}
(ROOT / "results" / "numbers_ministries.tex").write_text("% generated by code/ministry_network.py\n" +
    "\n".join(rf"\newcommand{{\{k}}}{{{v}}}" for k, v in mac.items()) + "\n", encoding="utf-8")
print(mac); print("hubs:", hubs); print("split:", split); print("events:", [(e["event"], e["months_until_reversal"]) for e in ev])
