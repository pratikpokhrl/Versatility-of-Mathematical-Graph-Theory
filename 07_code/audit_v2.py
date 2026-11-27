"""Audit for the v2 revision: re-derives the numbers questioned in the review (no new results are reported in the paper
unless they appear here). Run: python code/audit_v2.py  -> prints a report and writes data/audit_v2.json."""
import json, math, random
from pathlib import Path
import numpy as np
import networkx as nx
from scipy.stats import spearmanr
import network_analysis as na

out = {}
# ---- Issue 1: karate pair spreads
s = na.social_case(runs=5000)["summary"]
out["karate_top2"] = {k: v[:2] for k, v in s["top5"].items()}
out["karate_spread"] = {k: [round(m, 3), round(se, 3)] for k, (m, se) in s["spread"].items()}
out["karate_greedy_seeds"] = s["greedy_seeds"]
G = nx.Graph(nx.karate_club_graph().edges())
for order in ([0, 33], [33, 0]):  # same pair, two orders, same seed: shows the 6.43/6.44 gap is Monte Carlo noise
    out[f"karate_pair_{order[0]}_{order[1]}"] = [round(x, 3) for x in na.expected_spread(G, order, 0.1, 5000, na.SEED)]
out["karate_nm"] = [G.number_of_nodes(), G.number_of_edges()]
clo = nx.closeness_centrality(G)
out["karate_top2_closeness"] = sorted(clo, key=clo.get, reverse=True)[:2]

# ---- Issue 3: supply case and ensemble
sc = na.supply_case()["summary"]
out["supply"] = {"max_flow": sc["max_flow"], "demand": sc["total_demand"], "unmet": sc["total_demand"] - sc["max_flow"],
                 "satisfaction_pct": round(100 * sc["max_flow"] / sc["total_demand"], 2), "cut_value": sc["cut_value"],
                 "cut_edges": sc["cut_edges"], "top_loss": sc["top_flow_loss"][:2],
                 "loss_D2": round(sc["node_flow_loss"]["D2"], 4), "top_btw": sc["top_betweenness"][:2]}
core = na.supply_case()["core"]
btw = nx.betweenness_centrality(core)
out["supply_zero_btw_nodes"] = sorted(v for v in core if btw[v] == 0)
out["supply_n_core"] = [core.number_of_nodes(), core.number_of_edges()]

rng = random.Random(2026)
tiers = [[f"S{i}" for i in range(5)], [f"P{i}" for i in range(3)], [f"D{i}" for i in range(3)], [f"M{i}" for i in range(4)]]
f0s, nan, zero_btw, ties_loss, edges, rhos, rhos_mid = [], 0, [], [], [], [], []
for _ in range(300):  # identical generator to analyses.supply_ensemble (same seed and call order)
    H0 = nx.DiGraph()
    for a, b in zip(tiers, tiers[1:]):
        for u in a:
            for v in rng.sample(b, 2):
                H0.add_edge(u, v, capacity=rng.randint(20, 70))
        for v in b:
            if H0.in_degree(v) == 0:
                H0.add_edge(rng.choice(a), v, capacity=rng.randint(20, 70))
    c = H0.copy()
    for s_ in tiers[0]: H0.add_edge("SRC", s_, capacity=math.inf)
    for m in tiers[3]: H0.add_edge(m, "SNK", capacity=rng.randint(40, 70))
    f0 = nx.maximum_flow_value(H0, "SRC", "SNK"); f0s.append(f0)
    loss = {}
    for v in c:
        H = H0.copy(); H.remove_node(v); loss[v] = 1 - nx.maximum_flow_value(H, "SRC", "SNK") / f0
    b = nx.betweenness_centrality(c); vs = list(c)
    r = spearmanr([b[v] for v in vs], [loss[v] for v in vs])[0]
    nan += math.isnan(r); rhos.append(r)
    mid = [v for v in vs if v[0] in "PD"]  # plants and distribution centres only (the nodes betweenness can rank)
    rhos_mid.append(spearmanr([b[v] for v in mid], [loss[v] for v in mid])[0])
    zero_btw.append(sum(b[v] == 0 for v in vs)); ties_loss.append(len(vs) - len(set(round(loss[v], 12) for v in vs)))
    edges.append(c.number_of_edges())
out["ensemble"] = {"min_maxflow": min(f0s), "nan_rho": nan, "median_rho": round(float(np.nanmedian(rhos)), 4),
                   "zero_btw_nodes_per_net": [min(zero_btw), max(zero_btw)], "tied_loss_values_mean": round(float(np.mean(ties_loss)), 2),
                   "edges_per_net": [min(edges), max(edges)],
                   "median_rho_plants_dcs_only": round(float(np.nanmedian(rhos_mid)), 4), "nan_mid": int(sum(math.isnan(x) for x in rhos_mid))}

# ---- Issue 2: ministry links
import csv
rows = list(csv.DictReader(open(Path(__file__).resolve().parents[1] / "data" / "nepal_ministries_2026.csv", encoding="utf-8")))
indeg = {r["ministry"]: len(r["predecessors (* = link inferred from the ministry name)"].split(";")) for r in rows}
out["ministry"] = {"after": len(rows), "links_total": sum(indeg.values()), "hub_links": sum(v for v in indeg.values() if v >= 2),
                   "non_hub_links": sum(v for v in indeg.values() if v == 1), "hubs": sum(v >= 2 for v in indeg.values()),
                   "pmo_self_link": True}

# ---- Issue 5 inputs (only what the files contain)
src = Path(__file__).resolve().parents[2] / "11_phase10_publication"
pairs = list(csv.DictReader(open(src / "timing_induced_cuts_pairs.csv", encoding="utf-8")))
out["tcut_rows"] = len(pairs); out["tcut_columns"] = list(pairs[0].keys())
print(json.dumps(out, indent=1, default=str))
(Path(__file__).resolve().parents[1] / "data" / "audit_v2.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
