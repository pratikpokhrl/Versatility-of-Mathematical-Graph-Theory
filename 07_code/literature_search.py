"""Documented literature search (OpenAlex API, public, no key). For each fixed query it records the date, the number
of matching works (OpenAlex type 'article', which includes conference papers; 1950-2026) and the 15 most-cited records, which were then screened
by title and abstract against the inclusion criteria in the manuscript (Section 2.1). Writes ../data/literature_search.csv
and ../data/literature_search_top.csv.   Run: python code/literature_search.py  (needs internet)"""
import csv, datetime, json, time, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
QUERIES = {
    "Q01 centrality assumptions": '"centrality" AND "network flow"',
    "Q02 algebraic connectivity robustness": '"algebraic connectivity" AND robustness',
    "Q03 effective resistance": '"effective graph resistance" OR "Kirchhoff index"',
    "Q04 social influence diffusion": '("influence maximization" OR "information diffusion") AND "social network"',
    "Q05 structural holes and social capital": '("structural holes" OR "social capital") AND network',
    "Q06 temporal networks": '"temporal network" AND (reachability OR "time-respecting")',
    "Q07 supply chain network resilience": '"supply chain" AND network AND resilience AND (centrality OR topology)',
    "Q08 critical infrastructure interdependence": '"critical infrastructure" AND (interdependency OR interdependencies OR interdependent)',
    "Q09 multilayer network resilience": '"multilayer network" AND (robustness OR resilience)',
    "Q10 flood early warning sensor network": '"early warning" AND flood AND "sensor network"',
    "Q11 sensor placement flood": '"sensor placement" AND flood',
    "Q12 LoRa link reliability": 'LoRa AND (reliability OR coverage) AND link',
    "Q13 Nepal flood early warning": 'Nepal AND flood AND "early warning"',
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "literature-search/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=60))


rows, top = [], []
stamp = datetime.date.today().isoformat()
for key, q in QUERIES.items():
    filt = "type:article,publication_year:1950-2026"  # OpenAlex "article" includes conference papers
    # two screening lists per query: the 15 most-cited and the 15 most relevant (OpenAlex relevance score)
    for order in ("cited_by_count:desc", "relevance_score:desc"):
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": q, "filter": filt, "sort": order, "per-page": 15})
        try:
            res = get(url)
            if order.startswith("cited"):
                rows.append([stamp, key, q, res["meta"]["count"]])
            for w in res["results"]:
                src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
                top.append([key, order.split(":")[0], w.get("publication_year"), (w.get("title") or "")[:160], src, (w.get("doi") or "").replace("https://doi.org/", ""), w.get("cited_by_count")])
        except Exception as e:
            rows.append([stamp, key, q, f"ERROR {e}"])
        time.sleep(0.3)
    time.sleep(0.5)

with (DATA / "literature_search.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["date", "query_id", "openalex_search", "n_records"]); w.writerows(rows)
with (DATA / "literature_search_top.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["query_id", "list", "year", "title", "venue", "doi", "cited_by"]); w.writerows(top)
for r in rows:
    print(r[1], "->", r[3])
