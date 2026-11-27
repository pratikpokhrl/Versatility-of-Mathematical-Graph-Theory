"""Additional analyses called by generate_figures.py; write CSV files to ../data/.
  social_outcome()      does each centrality predict the spread a single person actually starts? (real data)
  supply_ensemble()     does betweenness rank nodes like flow loss across 300 random layered networks? (synthetic)
Seeds are fixed."""
import csv, math, random
from pathlib import Path
import numpy as np
import networkx as nx
from scipy.stats import spearmanr
import network_analysis as na

DATA = Path(__file__).resolve().parent.parent / "data"
DATA.mkdir(exist_ok=True)


def _csv(name, header, rows):
    with (DATA / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


def social_outcome(p=0.1, runs=2000):
    """Spearman correlation between each node's centrality and the expected spread it starts alone (real data)."""
    G = nx.Graph(nx.karate_club_graph().edges())
    spread = {v: na.expected_spread(G, [v], p, runs, na.SEED + v)[0] for v in G}
    cent = {"degree": nx.degree_centrality(G), "betweenness": nx.betweenness_centrality(G),
            "closeness": nx.closeness_centrality(G), "eigenvector": nx.eigenvector_centrality_numpy(G),
            "pagerank": nx.pagerank(G, alpha=0.85)}
    rho = {k: float(spearmanr([c[v] for v in G], [spread[v] for v in G])[0]) for k, c in cent.items()}
    _csv("social_single_seed_spread.csv", ["member", "expected_spread"] + list(cent), [[v, spread[v]] + [cent[k][v] for k in cent] for v in G])
    return {"rho": rho, "spread": spread}


def supply_ensemble(n=300, seed=2026):
    """Random layered supply networks (synthetic): is the node with top betweenness also the most flow-critical?"""
    rng = random.Random(seed); rhos, rhos_mid, same_top, overlap3 = [], [], 0, []
    tiers = [[f"S{i}" for i in range(5)], [f"P{i}" for i in range(3)], [f"D{i}" for i in range(3)], [f"M{i}" for i in range(4)]]
    for _ in range(n):
        G = nx.DiGraph()
        for a, b in zip(tiers, tiers[1:]):
            for u in a:
                for v in rng.sample(b, 2):
                    G.add_edge(u, v, capacity=rng.randint(20, 70))
            for v in b:  # every node reachable. Fixed 2026-11-27: `G.in_degree(v)` on an absent node returns a view, not 0,
                if v not in G or G.in_degree(v) == 0:  # so unreached nodes were silently dropped (144/300 networks); see audit_ensemble_fix.py
                    G.add_edge(rng.choice(a), v, capacity=rng.randint(20, 70))
        core = G.copy()
        for s in tiers[0]: G.add_edge("SRC", s, capacity=math.inf)
        for m in tiers[3]: G.add_edge(m, "SNK", capacity=rng.randint(40, 70))
        f0 = nx.maximum_flow_value(G, "SRC", "SNK")
        loss = {}
        for v in core:
            H = G.copy(); H.remove_node(v); loss[v] = 1 - nx.maximum_flow_value(H, "SRC", "SNK") / f0
        btw = nx.betweenness_centrality(core)
        vs = list(core)
        assert len(vs) == 15 and f0 > 0  # all 15 facilities present; Delta_v defined
        rhos.append(spearmanr([btw[v] for v in vs], [loss[v] for v in vs])[0])
        mid = [v for v in vs if v[0] in "PD"]  # plants and DCs: the only nodes betweenness can rank (no ties at zero by construction)
        rhos_mid.append(spearmanr([btw[v] for v in mid], [loss[v] for v in mid])[0])
        top_b = max(vs, key=lambda v: (btw[v], v)); top_l = max(loss.values())
        same_top += loss[top_b] >= top_l - 1e-12
        overlap3.append(len(set(sorted(vs, key=lambda v: -btw[v])[:3]) & set(sorted(vs, key=lambda v: -loss[v])[:3])) / 3)
    _csv("supply_ensemble.csv", ["network", "spearman_betweenness_flowloss", "top3_overlap"], [[i, r, o] for i, (r, o) in enumerate(zip(rhos, overlap3))])
    return {"n": n, "rho_median": float(np.median(rhos)), "rho_p10": float(np.percentile(rhos, 10)), "rho_p90": float(np.percentile(rhos, 90)),
            "share_top_betweenness_is_most_critical": same_top / n, "top3_overlap_mean": float(np.mean(overlap3)), "rhos": rhos,
            "rho_median_plants_dcs": float(np.nanmedian(rhos_mid)), "rho_undefined_plants_dcs": int(sum(math.isnan(x) for x in rhos_mid))}
