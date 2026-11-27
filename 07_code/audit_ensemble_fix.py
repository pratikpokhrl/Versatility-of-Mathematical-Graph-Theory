"""Compares the original supply-ensemble generator with a corrected one.
Bug: `G.in_degree(v)` for a node v that is not yet in the graph does not raise; NetworkX treats the string as an iterable
of node names and returns an (empty) degree view, so `== 0` is False and unreached nodes were never connected.
Corrected rule: a node that is absent or has in-degree 0 receives one link from a random node of the previous tier."""
import math, random, json
import numpy as np
import networkx as nx
from scipy.stats import spearmanr

TIERS = [[f"S{i}" for i in range(5)], [f"P{i}" for i in range(3)], [f"D{i}" for i in range(3)], [f"M{i}" for i in range(4)]]


def run(fixed, n=300, seed=2026):
    rng = random.Random(seed); rhos, same, sizes, missing_nets, f0s, zero_btw = [], 0, [], 0, [], []
    for _ in range(n):
        G = nx.DiGraph()
        for a, b in zip(TIERS, TIERS[1:]):
            for u in a:
                for v in rng.sample(b, 2):
                    G.add_edge(u, v, capacity=rng.randint(20, 70))
            for v in b:
                absent = v not in G
                if (absent if fixed else False) or (not absent and G.in_degree(v) == 0):
                    G.add_edge(rng.choice(a), v, capacity=rng.randint(20, 70))
        core = G.copy(); sizes.append(core.number_of_nodes()); missing_nets += core.number_of_nodes() < 15
        for s in TIERS[0]: G.add_edge("SRC", s, capacity=math.inf)
        for m in TIERS[3]: G.add_edge(m, "SNK", capacity=rng.randint(40, 70))
        f0 = nx.maximum_flow_value(G, "SRC", "SNK"); f0s.append(f0)
        loss = {}
        for v in core:
            H = G.copy(); H.remove_node(v); loss[v] = 1 - nx.maximum_flow_value(H, "SRC", "SNK") / f0
        b = nx.betweenness_centrality(core); vs = list(core)
        rhos.append(spearmanr([b[v] for v in vs], [loss[v] for v in vs])[0]); zero_btw.append(sum(b[v] == 0 for v in vs))
        top_b = max(vs, key=lambda v: (b[v], v)); same += loss[top_b] >= max(loss.values()) - 1e-12
    return {"median_rho": round(float(np.median(rhos)), 4), "p10": round(float(np.percentile(rhos, 10)), 3),
            "p90": round(float(np.percentile(rhos, 90)), 3), "top_same_pct": round(100 * same / n, 1),
            "nets_with_missing_nodes": missing_nets, "node_count_range": [min(sizes), max(sizes)],
            "min_maxflow": min(f0s), "zero_btw_range": [min(zero_btw), max(zero_btw)], "rhos": rhos}


if __name__ == "__main__":
    orig, fix = run(False), run(True)
    for k in ("rhos",): orig.pop(k); fix.pop(k)
    print(json.dumps({"original_generator": orig, "corrected_generator": fix}, indent=1))
