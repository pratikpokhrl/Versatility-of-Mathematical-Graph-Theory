"""Verifies every reference on Crossref and writes ../references.bib and references_verified.csv from Crossref's
own metadata (authors, title, venue, year, volume, issue, pages, DOI). A DOI that does not resolve is not written.
Run from anywhere:  python code/verify_references.py      (needs internet; ~1 min)"""
import csv, html, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = {
    # --- spectral graph theory, electrical networks, robustness
    "fiedler1973": "10.21136/CMJ.1973.101168", "merris1994": "10.1016/0024-3795(94)90486-3",
    "kleinrandic1993": "10.1007/BF01164627", "gutmanmohar1996": "10.1021/ci960007t",
    "ghosh2008": "10.1137/050645452", "ellens2011": "10.1016/j.laa.2011.02.024",
    "jamakovic2008": "10.1007/978-3-540-79549-0_16", "olfati2004": "10.1109/TAC.2004.834113",
    "dorfler2018": "10.1109/JPROC.2018.2821924", "newman2003": "10.1137/S003614450342480",
    "albert2000": "10.1038/35019019", "callaway2000": "10.1103/PhysRevLett.85.5468",
    "cohen2000": "10.1103/PhysRevLett.85.4626", "kivela2014": "10.1093/comnet/cnu016",
    "boccaletti2014": "10.1016/j.physrep.2014.07.001", "buldyrev2010": "10.1038/nature08932",
    "rinaldi2001": "10.1109/37.969131", "holme2012": "10.1016/j.physrep.2012.03.001",
    "kempe2002": "10.1006/jcss.2002.1829", "watts1998": "10.1038/30918", "barabasi1999": "10.1126/science.286.5439.509",
    # --- social networks
    "freeman1978": "10.1016/0378-8733(78)90021-7", "bonacich1987": "10.1086/228631", "krackhardt1990": "10.2307/2393394",
    "borgatti2005": "10.1016/j.socnet.2004.11.008", "borgatti2009": "10.1126/science.1165821",
    "brandes2001": "10.1080/0022250X.2001.9990249", "granovetter1973": "10.1086/225469",
    "zachary1977": "10.1086/jar.33.4.3629752", "girvan2002": "10.1073/pnas.122653799",
    "newman2006": "10.1073/pnas.0601602103", "blondel2008": "10.1088/1742-5468/2008/10/P10008",
    "domingos2001": "10.1145/502512.502525", "kempe2003": "10.1145/956750.956769",
    "watts2002": "10.1073/pnas.082090499", "centola2010": "10.1126/science.1185231",
    "vosoughi2018": "10.1126/science.aap9559", "delvicario2016": "10.1073/pnas.1517441113",
    "cinelli2021": "10.1073/pnas.2023301118", "keeling2005": "10.1098/rsif.2005.0051",
    "pastor2015": "10.1103/RevModPhys.87.925", "fowler2006": "10.1093/pan/mpl002",
    # --- operations research and management
    "dijkstra1959": "10.1007/BF01386390", "fordfulkerson1956": "10.4153/CJM-1956-045-5",
    "kruskal1956": "10.1090/S0002-9939-1956-0078686-7", "kelley1959": "10.1145/1460299.1460318",
    "malcolm1959": "10.1287/opre.7.5.646", "church1974": "10.1007/BF01942293",
    "daskin1983": "10.1287/trsc.17.1.48", "snyder2005": "10.1287/trsc.1040.0107",
    "feige1998": "10.1145/285055.285059", "khuller1999": "10.1016/S0020-0190(99)00031-9",
    "haynes2002": "10.1137/S0895480100375831", "kim2011": "10.1016/j.jom.2010.11.001",
    "craighead2007": "10.1111/j.1540-5915.2007.00151.x", "hearnshaw2013": "10.1108/01443571311307343",
    "perera2017": "10.1007/s41109-017-0053-0", "ivanov2020": "10.1080/00207543.2020.1750727",
    # --- engineering, WSN, early warning, Nepal
    "akyildiz2002": "10.1016/S1389-1286(01)00302-4", "younis2008": "10.1016/j.adhoc.2007.05.003",
    "wan2004": "10.1023/B:MONE.0000013625.87793.13",
    "basher2006": "10.1098/rsta.2006.1819", "sattele2015": "10.1016/j.ress.2015.05.003", "krause2008": "10.1061/(ASCE)0733-9496(2008)134:6(516)",
    # --- added in the November 2026 revision after the documented OpenAlex search (code/literature_search.py)
    "brin1998": "10.1016/S0169-7552(98)00110-X", "latora2001": "10.1103/PhysRevLett.87.198701",
    "burt2004": "10.1086/421787", "coleman1988": "10.1086/228943", "shalizi2011": "10.1177/0049124111404820",
    "bringmann2019": "10.1037/abn0000446", "holme2015": "10.1140/epjb/e2015-60657-4", "williams2016": "10.1098/rsos.160196",
    "fortunato2016": "10.1016/j.physrep.2016.09.002", "dedomenico2013": "10.1103/PhysRevX.3.041022",
    "freitas2022": "10.1109/TKDE.2022.3163672", "meng2018": "10.1016/j.watres.2018.06.048", "berezin2015": "10.1038/srep08934",
    "martin2014": "10.1016/j.physa.2014.02.043", "dixit2020": "10.1016/j.ijpe.2020.107655", "katsaliaki2021": "10.1007/s10479-020-03912-1",
    # --- engineering infrastructure (revision without the Melamchi case study)
    "hines2010": "10.1063/1.3489887", "albert2004": "10.1103/PhysRevE.69.025103", "pagani2013": "10.1016/j.physa.2013.01.023",
    "bompard2009": "10.1016/j.ijcip.2009.02.002", "cuadra2015": "10.3390/en8099211",
    # --- engineering case: the 2021 Melamchi flood
    "adhikari2023": "10.1016/j.nhres.2023.07.001",
    # --- conference version: background, influential spreaders, governance, resilience
    "wasserman1994": "10.1017/CBO9780511815478", "newman2010": "10.1093/acprof:oso/9780199206650.001.0001",
    "borgatti2006": "10.1016/j.socnet.2005.11.005", "spearman1904": "10.2307/1412159",
    "kitsak2010": "10.1038/nphys1746", "lu2016": "10.1016/j.physrep.2016.06.007", "valente2012": "10.1126/science.1217330",
    "provan2008": "10.1093/jopart/mum015", "hosseini2016": "10.1016/j.ress.2015.08.006", "ouyang2014": "10.1016/j.ress.2013.06.040",
}

def fetch(doi):
    req = urllib.request.Request("https://api.crossref.org/works/" + urllib.parse.quote(doi), headers={"User-Agent": "reference-check/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=30))["message"]

LATEX = {"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#"}
def tex(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s or ""))  # Crossref titles may carry <i>, &amp;
    s = unicodedata.normalize("NFC", s).replace("​", "")  # pdfLaTeX cannot take combining accents or zero-width spaces
    s = re.sub(r"\s+", " ", s.replace("‐", "-").replace("’", "'").replace("‘", "'").replace("*", ""))
    return "".join(LATEX.get(c, c) for c in s).strip()

def bib_entry(key, doi, m):
    typ = m.get("type", "")
    year = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
    names = []
    for a in m.get("author", []):
        names.append(f"{tex(a['family'])}, {tex(a.get('given', ''))}".rstrip(", ") if "family" in a else "{" + tex(a.get("name", "")) + "}")
    f = {"author": " and ".join(names) or "{" + tex(m.get("publisher", "")) + "}", "title": "{{" + tex((m.get("title") or [""])[0]) + "}}",  # keep Crossref capitalisation (proper nouns)
         "year": str(year), "doi": doi}
    venue = tex((m.get("container-title") or [""])[0])
    if typ == "journal-article":
        kind = "article"; f["journal"] = venue
    elif typ in ("proceedings-article", "book-chapter"):
        kind = "inproceedings"; f["booktitle"] = venue
    else:
        kind = "misc"; f["howpublished"] = venue or tex(m.get("publisher", ""))
    for k in ("volume", "issue", "page"):
        if m.get(k):
            f[{"issue": "number", "page": "pages"}.get(k, k)] = tex(m[k]).replace("-", "--")
    body = ",\n".join(f"  {k} = {{{v}}}" if not v.startswith("{") else f"  {k} = {v}" for k, v in f.items())
    return f"@{kind}{{{key},\n{body}\n}}\n", year, (m.get("title") or [""])[0], venue

rows, bib, failed = [], [], []
for key, doi in CANDIDATES.items():
    try:
        entry, year, title, venue = bib_entry(key, doi, fetch(doi))
        bib.append(entry); rows.append({"key": key, "doi": doi, "year": year, "title": html.unescape(title), "venue": html.unescape(venue)})
    except Exception as e:
        failed.append((key, doi, str(e)))
    time.sleep(0.15)  # be polite to the public API

(ROOT / "references.bib").write_text("% Generated by code/verify_references.py from Crossref metadata. Do not edit by hand.\n\n" + "\n".join(bib), encoding="utf-8")
with (ROOT / "code" / "references_verified.csv").open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["key", "doi", "year", "title", "venue"]); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['key']:16} {r['year']}  {r['title'][:72]} | {r['venue'][:38]}")
print(f"\nverified {len(rows)} / {len(CANDIDATES)}")
for k, d, e in failed:
    print("FAILED", k, d, e)
sys.exit(1 if failed else 0)
