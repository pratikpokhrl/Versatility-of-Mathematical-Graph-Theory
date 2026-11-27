"""Independent validation of the manuscript's computations. Writes ../results/validation_report.json and
../tables/tab_validation.tex. Each check re-derives a result by a different route from the main code.
Run:  python code/validation.py"""
import json, math, sys, platform, random
from pathlib import Path
import numpy as np, scipy, networkx as nx
from scipy.optimize import linprog
from scipy.sparse.linalg import eigsh
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import network_analysis as na

report = {"software": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "networkx": nx.__version__}}


def check(name, ok, detail):
    report[name] = {"passed": bool(ok), "detail": detail}
    print(("PASS " if ok else "FAIL ") + name + ": " + str(detail))


# ---------------------------------------------------------------- 1. spectral quantities by two methods
Gk = nx.Graph(nx.karate_club_graph().edges())
U = nx.Graph(); U.add_edges_from((u, v) for u, v, *_ in na.SUPPLY_EDGES)
diffs = []
for H in (Gk, U, nx.minimum_spanning_tree(U)):
    L = nx.laplacian_matrix(H).astype(float)
    a_sparse = float(np.sort(eigsh(L, k=2, which="SM", return_eigenvectors=False))[1])
    diffs += [abs(a_sparse - na.algebraic_connectivity(H)), abs(na.kirchhoff_by_resistance(H) - na.kirchhoff(H))]
check("spectral_two_methods", max(diffs) < 1e-8, f"max diff (eigsh vs eigvalsh; resistance vs spectrum) = {max(diffs):.1e}")
na.spectral_families(10); check("closed_forms_families", True, "path, cycle, star, complete: closed forms asserted in network_analysis.spectral_families")
T = nx.minimum_spanning_tree(U)
check("tree_kf_equals_wiener", abs(na.kirchhoff(T) - nx.wiener_index(T)) < 1e-8, f"MST of supply network: Kf = Wiener index = {nx.wiener_index(T):.0f}")

# ---------------------------------------------------------------- 2. Spearman by explicit ranks
def ranks(x):
    x = np.asarray(x, float); order = x.argsort(); r = np.empty(len(x)); r[order] = np.arange(len(x))
    for v in np.unique(x):  # average ranks for ties
        idx = x == v; r[idx] = r[idx].mean()
    return r
deg = nx.degree_centrality(Gk); btw = nx.betweenness_centrality(Gk); nodes = sorted(Gk)
x, y = [deg[v] for v in nodes], [btw[v] for v in nodes]
rho_manual = np.corrcoef(ranks(x), ranks(y))[0, 1]
check("spearman_manual", abs(rho_manual - spearmanr(x, y)[0]) < 1e-10, f"karate club rho(degree, betweenness) = {rho_manual:.4f}")

# ---------------------------------------------------------------- 3. supply network: max flow by linear programming
Gs = na.supply_graph()
E = [(u, v, d["capacity"]) for u, v, d in Gs.edges(data=True)]
idx = {e[:2]: i for i, e in enumerate(E)}
c = np.zeros(len(E)); [c.__setitem__(idx[(u, v)], -1) for u, v, _ in E if v == "SNK"]
A, b = [], []
for n in Gs:
    if n in ("SRC", "SNK"): continue
    row = np.zeros(len(E))
    for u, v, _ in E:
        if v == n: row[idx[(u, v)]] += 1
        if u == n: row[idx[(u, v)]] -= 1
    A.append(row); b.append(0)
bounds = [(0, None if math.isinf(cap) else cap) for *_, cap in E]
lp = linprog(c, A_eq=np.array(A), b_eq=b, bounds=bounds, method="highs")
nx_flow = nx.maximum_flow_value(Gs, "SRC", "SNK")
check("supply_maxflow_lp", abs(-lp.fun - nx_flow) < 1e-6, f"LP {-lp.fun:.1f} vs NetworkX {nx_flow:.1f}")

# ---------------------------------------------------------------- 4. CPM: longest weighted path
Dg = nx.DiGraph()
for t, (dur, pre) in na.PROJECT.items():
    Dg.add_node(t)
    for p in pre: Dg.add_edge(p, t, w=na.PROJECT[p][0])
Dg.add_node("END")
for t in na.PROJECT:
    if Dg.out_degree(t) == 0: Dg.add_edge(t, "END", w=na.PROJECT[t][0])
check("cpm_longest_path", nx.dag_longest_path_length(Dg, weight="w") == na.project_case()["duration"], f"{nx.dag_longest_path_length(Dg, weight='w')} weeks")

# ---------------------------------------------------------------- 5. diffusion edge cases
check("ic_p1_reaches_component", na.independent_cascade(Gk, [0], 1.0, random.Random(1)) == 34, "p = 1 informs all 34 members")
check("ic_p0_stays_at_seed", na.independent_cascade(Gk, [0, 33], 0.0, random.Random(1)) == 2, "p = 0 informs only the 2 seeds")

(HERE.parent / "results").mkdir(exist_ok=True)
(HERE.parent / "results" / "validation_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
esc = lambda t: str(t).replace("_", " ").replace("%", r"\%").replace("|", "/")
rows = [rf"{esc(k)} & {'pass' if v['passed'] else 'FAIL'} & {esc(v['detail'])} \\" for k, v in report.items() if k != "software"]
sw = report["software"]
rows.append(rf"software & -- & Python {sw['python']}, NumPy {sw['numpy']}, SciPy {sw['scipy']}, NetworkX {sw['networkx']} \\")
(HERE.parent / "tables").mkdir(exist_ok=True)
(HERE.parent / "tables" / "tab_validation.tex").write_text("\n".join(rows) + "\n", encoding="utf-8")
failed = [k for k, v in report.items() if k != "software" and not v["passed"]]
print("\nall checks passed" if not failed else f"\nFAILED: {failed}")
sys.exit(1 if failed else 0)
