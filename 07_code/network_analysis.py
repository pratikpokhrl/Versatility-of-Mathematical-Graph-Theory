"""Social, management and spectral analyses for the manuscript.

  social_case()   Zachary's karate club (Zachary, 1977; bundled with NetworkX): REAL published network data.
  supply_case()   a HYPOTHETICAL 4-tier supply network (capacities in units/week, distances in km).
  project_case()  a HYPOTHETICAL activity network for installing a remote-monitoring (telemetry) network (durations in weeks).
  spectral_families()  closed forms of a(G) and Kf(G) for textbook families, checked numerically.
All random procedures use fixed seeds."""
import math
import random
import networkx as nx
import numpy as np

SEED = 2026


# ------------------------------------------------------------------ spectral helpers
def laplacian_spectrum(G):
    return np.sort(np.linalg.eigvalsh(nx.laplacian_matrix(G, weight=None).toarray().astype(float)))


def algebraic_connectivity(G):
    return float(laplacian_spectrum(G)[1])


def kirchhoff(G):
    """Kf(G) = n * sum_{k=2}^n 1/lambda_k for a connected, unweighted graph (Gutman & Mohar, 1996)."""
    lam = laplacian_spectrum(G)
    assert lam[1] > 1e-9, "Kirchhoff index is defined here for connected graphs only"
    return float(len(lam) * np.sum(1.0 / lam[1:]))


def kirchhoff_by_resistance(G):
    """Same quantity from pairwise effective resistances R_ij = (e_i - e_j)^T L^+ (e_i - e_j) (Klein & Randic, 1993)."""
    Lp = np.linalg.pinv(nx.laplacian_matrix(G, weight=None).toarray().astype(float))
    d = np.diag(Lp)
    R = d[:, None] + d[None, :] - 2 * Lp
    return float(np.triu(R, 1).sum())


def spectral_families(n=10):
    """Established closed forms; asserts that numerics agree."""
    fam = {
        "path": (nx.path_graph(n), 2 * (1 - math.cos(math.pi / n)), (n ** 3 - n) / 6),
        "cycle": (nx.cycle_graph(n), 2 * (1 - math.cos(2 * math.pi / n)), (n ** 3 - n) / 12),
        "star": (nx.star_graph(n - 1), 1.0, (n - 1) ** 2),
        "complete": (nx.complete_graph(n), float(n), float(n - 1)),
    }
    out = {}
    for name, (G, a_closed, kf_closed) in fam.items():
        a, kf, kf_r = algebraic_connectivity(G), kirchhoff(G), kirchhoff_by_resistance(G)
        assert abs(a - a_closed) < 1e-9 and abs(kf - kf_closed) < 1e-7 and abs(kf_r - kf_closed) < 1e-7, name
        out[name] = {"n": n, "m": G.number_of_edges(), "a": a, "kf": kf}
    return out


# ------------------------------------------------------------------ social case: real data
def independent_cascade(G, seeds, p, rng):
    active, frontier = set(seeds), list(seeds)
    while frontier:
        new = []
        for u in frontier:
            for v in G.neighbors(u):
                if v not in active and rng.random() < p:
                    active.add(v); new.append(v)
        frontier = new
    return len(active)


def expected_spread(G, seeds, p, runs, seed):
    rng = random.Random(seed)
    xs = [independent_cascade(G, seeds, p, rng) for _ in range(runs)]
    return float(np.mean(xs)), float(np.std(xs, ddof=1) / math.sqrt(runs))


def social_case(p=0.1, k=2, runs=5000):
    G = nx.karate_club_graph()
    G = nx.Graph(G.edges())  # unweighted, as in Zachary's binary adjacency
    club = {v: d["club"] for v, d in nx.karate_club_graph().nodes(data=True)}
    cent = {
        "degree": nx.degree_centrality(G),
        "betweenness": nx.betweenness_centrality(G),
        "closeness": nx.closeness_centrality(G),
        "eigenvector": nx.eigenvector_centrality_numpy(G),
    }
    top = {name: sorted(c, key=c.get, reverse=True)[:5] for name, c in cent.items()}
    from scipy.stats import spearmanr
    nodes = sorted(G)
    rho = {f"{a}-{b}": float(spearmanr([cent[a][v] for v in nodes], [cent[b][v] for v in nodes])[0])
           for i, a in enumerate(cent) for b in list(cent)[i + 1:]}
    comms = nx.community.louvain_communities(G, seed=SEED)
    Q = nx.community.modularity(G, comms)
    # Fiedler bisection versus the observed split of the club
    L = nx.laplacian_matrix(G, nodelist=nodes).toarray().astype(float)
    vals, vecs = np.linalg.eigh(L)
    fied = vecs[:, 1]
    side = {v: fied[i] >= 0 for i, v in enumerate(nodes)}
    agree = sum((side[v] == (club[v] == "Mr. Hi")) for v in nodes)
    mis = min(agree, len(nodes) - agree)
    # diffusion: expected spread of independent cascade from k seeds chosen by each rule
    spread = {}
    for name, c in cent.items():
        spread[name] = expected_spread(G, top[name][:k], p, runs, SEED)
    rng = random.Random(SEED)
    rand_sets = [rng.sample(nodes, k) for _ in range(200)]
    rs = [expected_spread(G, s, p, runs // 10, SEED + i)[0] for i, s in enumerate(rand_sets)]
    spread["random"] = (float(np.mean(rs)), float(np.std(rs, ddof=1) / math.sqrt(len(rs))))
    # greedy influence maximisation (Kempe et al., 2003), Monte Carlo objective
    greedy = []
    for _ in range(k):
        best = max((v for v in nodes if v not in greedy), key=lambda v: expected_spread(G, greedy + [v], p, 1000, SEED)[0])
        greedy.append(best)
    spread["greedy"] = expected_spread(G, greedy, p, runs, SEED)
    return {
        "graph": G, "club": club, "centrality": cent, "communities": [sorted(c) for c in comms],
        "summary": {
            "n": G.number_of_nodes(), "m": G.number_of_edges(), "density": nx.density(G),
            "avg_shortest_path": nx.average_shortest_path_length(G), "diameter": nx.diameter(G),
            "clustering": nx.average_clustering(G), "a": algebraic_connectivity(G), "kf": kirchhoff(G),
            "top5": top, "spearman": rho, "n_communities": len(comms), "modularity": Q,
            "fiedler_misclassified": int(mis), "spread": spread, "greedy_seeds": greedy, "p": p, "k": k, "runs": runs,
        },
    }


# ------------------------------------------------------------------ management case: hypothetical supply network
SUPPLY_EDGES = [  # (from, to, capacity units/week, distance km)  -- HYPOTHETICAL
    ("S1", "P1", 40, 120), ("S2", "P1", 30, 90), ("S2", "P2", 35, 150), ("S3", "P2", 50, 60),
    ("S4", "P2", 25, 200), ("S4", "P3", 30, 80), ("S5", "P3", 45, 110),
    ("P1", "D1", 60, 70), ("P2", "D1", 40, 140), ("P2", "D2", 70, 50), ("P3", "D2", 30, 160), ("P3", "D3", 45, 90),
    ("D1", "M1", 45, 40), ("D1", "M2", 40, 65), ("D2", "M2", 35, 55), ("D2", "M3", 60, 45), ("D3", "M3", 20, 85), ("D3", "M4", 40, 50),
]
DEMAND = {"M1": 50, "M2": 60, "M3": 70, "M4": 45}  # total 225 exceeds what the network can move


def supply_graph():
    G = nx.DiGraph()
    for u, v, cap, dist in SUPPLY_EDGES:
        G.add_edge(u, v, capacity=cap, length=dist)
    for s in [n for n in G if n.startswith("S")]:
        G.add_edge("SRC", s, capacity=math.inf)
    for m, d in DEMAND.items():
        G.add_edge(m, "SNK", capacity=d)
    return G


def supply_case():
    G = supply_graph()
    flow, _ = nx.maximum_flow(G, "SRC", "SNK")
    cut_value, (S, T) = nx.minimum_cut(G, "SRC", "SNK")
    cut_edges = sorted((u, v) for u in S for v in G.successors(u) if v in T)
    assert abs(flow - cut_value) < 1e-9  # max-flow min-cut theorem (Ford & Fulkerson, 1956)
    core = G.subgraph([n for n in G if n not in ("SRC", "SNK")])
    btw = nx.betweenness_centrality(core)
    loss = {}
    for n in core:
        H = G.copy(); H.remove_node(n)
        loss[n] = 1 - nx.maximum_flow_value(H, "SRC", "SNK") / flow
    edge_loss = {}
    for u, v, *_ in SUPPLY_EDGES:
        H = G.copy(); H.remove_edge(u, v)
        edge_loss[(u, v)] = 1 - nx.maximum_flow_value(H, "SRC", "SNK") / flow
    U = nx.Graph(); U.add_weighted_edges_from([(u, v, d) for u, v, _, d in SUPPLY_EDGES], weight="length")
    T_mst = nx.minimum_spanning_tree(U, weight="length")
    sp = nx.dijkstra_path(U, "S3", "M3", weight="length")
    return {
        "graph": G, "core": core,
        "summary": {
            "max_flow": flow, "total_demand": sum(DEMAND.values()), "cut_value": cut_value, "cut_edges": cut_edges,
            "betweenness": btw, "node_flow_loss": loss, "edge_flow_loss": {f"{u}-{v}": x for (u, v), x in edge_loss.items()},
            "top_betweenness": sorted(btw, key=btw.get, reverse=True)[:4], "top_flow_loss": sorted(loss, key=loss.get, reverse=True)[:4],
            "mst_length": T_mst.size(weight="length"), "network_length": U.size(weight="length"),
            "mst_edges": T_mst.number_of_edges(), "network_edges": U.number_of_edges(),
            "mst_bridges": len(list(nx.bridges(T_mst))), "network_bridges": len(list(nx.bridges(U))),
            "a_network": algebraic_connectivity(U), "a_mst": algebraic_connectivity(T_mst),
            "kf_network": kirchhoff(U), "kf_mst": kirchhoff(T_mst),
            "dijkstra_S3_M3": sp, "dijkstra_S3_M3_km": nx.path_weight(U, sp, "length"),
        },
    }


# ------------------------------------------------------------------ management case: CPM for a telemetry-network installation project
PROJECT = {  # task: (duration in weeks, predecessors) -- HYPOTHETICAL
    "A Site survey": (3, []), "B Permits and spectrum approval": (9, []), "C Procure field units": (6, ["A Site survey"]),
    "D Build communication masts": (5, ["A Site survey"]), "E Link field test": (2, ["D Build communication masts", "B Permits and spectrum approval"]),
    "F Install field units": (3, ["C Procure field units", "E Link field test"]), "G Control-centre software": (4, ["B Permits and spectrum approval"]),
    "H Operator training": (2, ["F Install field units", "G Control-centre software"]),
}


def project_case():
    """Critical path method (Kelley & Walker, 1959) as a longest path in an activity-on-node DAG."""
    D = nx.DiGraph()
    for t, (dur, pre) in PROJECT.items():
        D.add_node(t, dur=dur)
        for p in pre:
            D.add_edge(p, t)
    assert nx.is_directed_acyclic_graph(D)
    es = {}
    for t in nx.topological_sort(D):
        es[t] = max((es[p] + D.nodes[p]["dur"] for p in D.predecessors(t)), default=0)
    finish = max(es[t] + D.nodes[t]["dur"] for t in D)
    lf = {}
    for t in reversed(list(nx.topological_sort(D))):
        lf[t] = min((lf[s] - D.nodes[s]["dur"] for s in D.successors(t)), default=finish)
    slack = {t: lf[t] - D.nodes[t]["dur"] - es[t] for t in D}
    critical = [t for t in nx.topological_sort(D) if slack[t] == 0]
    return {"duration": finish, "critical_path": critical, "slack": slack}


if __name__ == "__main__":
    print(spectral_families())
    s = social_case(runs=2000)["summary"]
    print({k: v for k, v in s.items() if k not in ("top5",)})
    print(supply_case()["summary"])
    print(project_case())
