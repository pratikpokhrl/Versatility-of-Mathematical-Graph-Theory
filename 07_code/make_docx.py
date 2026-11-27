"""Builds an editable Word version of a compiled conference manuscript (no Word or pandoc needed).
Usage: python code/make_docx.py conference_v3   (needs conference_v3.aux/.bbl from a full pdflatex+bibtex run)
Text, tables, figures (PNG previews) and numbered references are converted; display equations are rendered as images
with pdflatex + pdftoppm; inline maths becomes text with sub/superscripts.
shortcut: handles only the LaTeX constructs used in conference_v*.tex; extend the tables below if new ones appear."""
import re, sys, subprocess, tempfile, shutil
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
FIG = float(__import__('os').environ.get('FIGSCALE', '1.0'))  # figure width multiplier, used to fit a page target

ROOT = Path(__file__).resolve().parents[1]
stem = sys.argv[1] if len(sys.argv) > 1 else "conference_v3"
tex = (ROOT / f"{stem}.tex").read_text(encoding="utf-8")
aux = (ROOT / f"{stem}.aux").read_text(encoding="utf-8")
bbl = (ROOT / f"{stem}.bbl").read_text(encoding="utf-8")

# ---------------------------------------------------------------- macros, labels, citations
MAC = {}
for f in ("numbers.tex", "numbers_ministries.tex", "numbers_ews.tex"):
    for k, v in re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", (ROOT / "results" / f).read_text(encoding="utf-8")):
        MAC[k] = v
LAB = {k: v for k, v in re.findall(r"\\newlabel\{([^}@]+)\}\{\{([^}]*)\}", aux)}
CITE = {k: n for k, n in re.findall(r"\\bibcite\{([^}]+)\}\{\{(\d+)\}", aux)}
NAME = {}
for m in re.finditer(r"\\bibitem\[(.*?)\]\{([^}]+)\}", bbl, re.S):
    NAME[m.group(2)] = re.sub(r"\s+", " ", m.group(1).split("(")[0]).replace("~", " ").replace("{", "").replace("}", "")


def nums(keys):
    ns = sorted(int(CITE[k.strip()]) for k in keys.split(","))
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        out.append(f"{ns[i]}–{ns[j]}" if j - i >= 2 else ", ".join(str(x) for x in ns[i:j + 1]))
        i = j + 1
    return "[" + ", ".join(out) + "]"


KIND = {"fig": ("Fig.", "Figs."), "tab": ("Table", "Tables"), "sec": ("Section", "Sections"), "eq": ("Eq.", "Eqs.")}


def cref(keys, cap):
    ks = [k.strip() for k in keys.split(",")]
    kind = ks[0].split(":")[0]; one, many = KIND.get(kind, ("", ""))
    vals = [f"({LAB[k]})" if kind == "eq" else LAB[k] for k in ks]
    word = one if len(vals) == 1 else many
    txt = vals[0] if len(vals) == 1 else ", ".join(vals[:-1]) + " and " + vals[-1]
    return f"{word} {txt}"


GREEK = {"alpha": "α", "lambda": "λ", "rho": "ρ", "sigma": "σ", "Delta": "Δ", "Omega": "Ω", "theta": "θ", "varphi": "φ",
         "to": "→", "ne": "≠", "le": "≤", "ge": "≥", "sum": "∑", "dots": "…", "ldots": "…", "cdot": "·", "times": "×",
         "in": "∈", "infty": "∞", "approx": "≈", "quad": " ", "qquad": "  ", ",": " ", ";": " ", "!": ""}


def pre(s):
    """Expand macros, citations and references; keep \\textbf/\\emph/$..$ markers for the run builder."""
    s = re.sub(r"\\(\w+)\{\}", lambda m: MAC.get(m.group(1), m.group(0)), s)
    s = re.sub(r"\\(\w+)(?![\w{])", lambda m: MAC.get(m.group(1), m.group(0)), s)
    s = re.sub(r"\\citep\{([^}]*)\}", lambda m: nums(m.group(1)), s)
    s = re.sub(r"\\citet\{([^}]*)\}", lambda m: f"{NAME[m.group(1).split(',')[0].strip()]} {nums(m.group(1))}", s)
    s = re.sub(r"\\([cC])ref\{([^}]*)\}", lambda m: cref(m.group(2), m.group(1) == "C"), s)
    s = re.sub(r"\\status\{([^}]*)\}", r"\\textbf{\1}", s)
    for a, b in (("``", "“"), ("''", "”"), ("---", "—"), ("--", "–"), ("~", " "), ("\\%", "%"), ("\\&", "&"), ("\\,", " "),
                 ("\\ ", " "), ("\\'", "’"), ("\\_", "_")):
        s = s.replace(a, b)
    return s


def math_runs(m):
    """Plain-text rendering of inline maths: list of (text, sub/sup flag)."""
    m = re.sub(r"\\(text|mathrm|operatorname|textstyle|mathbb)\{([^}]*)\}", lambda x: "ℝ" if x.group(1) == "mathbb" else x.group(2), m)
    m = m.replace("\\textstyle", "")
    m = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1)/(\2)", m)
    m = re.sub(r"\\([A-Za-z]+|[,;!])", lambda x: GREEK.get(x.group(1), x.group(1)), m)
    runs, i = [], 0
    while i < len(m):
        c = m[i]
        if c in "_^" and i + 1 < len(m):
            if m[i + 1] == "{":
                j = m.index("}", i + 2); body = m[i + 2:j]; i = j + 1
            else:
                body = m[i + 1]; i += 2
            runs.append((body.replace("{", "").replace("}", ""), c)); continue
        if c not in "{}": runs.append((c, ""))
        i += 1
    return runs


def add_runs(par, s, size=None, base_bold=False, base_ital=False):
    s = pre(s)
    tok = re.compile(r"\\textbf\{|\\emph\{|\\textit\{|\\texttt\{|\\href\{[^}]*\}\{|\\url\{|\$[^$]+\$|\}|\\\\|[^\\${}]+|\\[A-Za-z]+|.", re.S)
    stack = []
    for t in tok.findall(s):
        bold = base_bold or "b" in stack; ital = base_ital or "i" in stack; mono = "t" in stack
        if t == "\\textbf{": stack.append("b")
        elif t in ("\\emph{", "\\textit{"): stack.append("i")
        elif t in ("\\texttt{", "\\url{") or t.startswith("\\href{"): stack.append("t")
        elif t == "}": stack and stack.pop()
        elif t == "\\\\": par.add_run().add_break()
        elif t.startswith("$"):
            for txt, f in math_runs(t[1:-1]):
                r = par.add_run(txt); r.bold = bold; r.font.subscript = f == "_"; r.font.superscript = f == "^"
                if size: r.font.size = size
        elif t.startswith("\\"):
            continue  # unknown command: dropped (layout commands only)
        else:
            r = par.add_run(re.sub(r"\s+", " ", t)); r.bold = bold; r.italic = ital
            if mono: r.font.name = "Consolas"
            if size: r.font.size = size


def eq_image(body, n, tmp):
    src = ("\\documentclass[border=2pt,12pt]{standalone}\\usepackage{amsmath,amssymb}\\begin{document}"
           f"$\\displaystyle {body}$\\end{{document}}")
    (tmp / f"eq{n}.tex").write_text(src, encoding="utf-8")
    subprocess.run(["pdflatex", "-interaction=nonstopmode", f"eq{n}.tex"], cwd=tmp, capture_output=True)
    subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", f"eq{n}.pdf", f"eq{n}"], cwd=tmp, capture_output=True)
    return tmp / f"eq{n}.png"


def balanced(s):
    """s starts with '{': return (argument, remainder) using brace matching."""
    d = 0
    for i, ch in enumerate(s):
        d += ch == "{"; d -= ch == "}"
        if d == 0: return s[1:i], s[i + 1:]
    return s[1:], ""


# ---------------------------------------------------------------- document
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(11)
for s in doc.sections: s.left_margin = s.right_margin = Cm(1.8); s.top_margin = s.bottom_margin = Cm(1.6)  # same as the LaTeX version
tmp = Path(tempfile.mkdtemp())
body = tex.split("\\begin{document}", 1)[1].split("\\FloatBarrier", 1)[0]

# title and authors
title = re.search(r"\\title\{(.*?)\}\s*\\author", tex, re.S).group(1)
title = re.sub(r"\\vspace\{[^}]*\}", "", title).replace("\\textbf{", "").rstrip("}")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; add_runs(p, title, Pt(16), base_bold=True)
auth = re.search(r"\\author\{(.*?)\}\s*\\date", tex, re.S).group(1)
for line in re.split(r"\\\\(?:\[[^]]*\])?", auth):
    line = line.replace("\\small", "").strip()
    if line:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; add_runs(p, line, Pt(10))

eqn = 0
SEC = [0, 0]
pos = 0
blocks = re.split(r"(\\begin\{(?:abstract|figure|table|equation|align|itemize)\}.*?\\end\{(?:abstract|figure|table|equation|align|itemize)\})", body, flags=re.S)
for blk in blocks:
    if blk.startswith("\\begin{abstract}"):
        inner = blk[len("\\begin{abstract}"):-len("\\end{abstract}")]
        h = doc.add_paragraph(); h.alignment = WD_ALIGN_PARAGRAPH.CENTER; h.add_run("Abstract").bold = True
        for para in re.split(r"\n\s*\n", inner):
            para = para.replace("\\noindent", "").replace("\\smallskip", "").strip()
            if para: add_runs(doc.add_paragraph(), para, Pt(10))
        continue
    if blk.startswith("\\begin{itemize}"):
        for it in re.split(r"\\item", blk)[1:]:
            it = re.sub(r"\\end\{itemize\}", "", it).strip()
            add_runs(doc.add_paragraph(style="List Bullet"), it)
        continue
    if blk.startswith("\\begin{equation}") or blk.startswith("\\begin{align}"):
        eqn += 1
        b = re.sub(r"\\begin\{(equation|align)\}|\\end\{(equation|align)\}|\\label\{[^}]*\}", "", blk).strip()
        b = re.sub(r"&", r"\\quad ", b).replace("\\\\", "")
        lab = re.search(r"\\label\{([^}]*)\}", blk)
        img = eq_image(b, eqn, tmp)
        t = doc.add_table(rows=1, cols=2); t.autofit = True
        c0, c1 = t.rows[0].cells; c0.width = Cm(15); c1.width = Cm(2)
        pr = c0.paragraphs[0]; pr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if img.exists():  # natural size: rendered at 12 pt / 300 dpi, shown at body size (11 pt)
            from PIL import Image as _I; wpx = _I.open(img).size[0]; pr.add_run().add_picture(str(img), width=Cm(min(14.5, wpx / 300 * 2.54 * 11 / 12)))
        c1.paragraphs[0].add_run(f"({LAB[lab.group(1)]})" if lab else ""); c1.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
        continue
    if blk.startswith("\\begin{figure}"):
        name = re.search(r"\\(?:pdffig|tikzfig)(?:\[[^]]*\])?\{([^}]*)\}", blk).group(1)
        w = re.search(r"\\(?:pdffig|tikzfig)\[([0-9.]+)\\linewidth\]", blk)
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(ROOT / "figures" / "previews" / f"{name}.png"), width=Cm(min(17.4, 17.4 * FIG * float(w.group(1))) if w else 17.4))
        cap = re.search(r"\\caption\{(.*)\}\s*\\label\{([^}]*)\}", blk, re.S)
        p = doc.add_paragraph(); r = p.add_run(f"Figure {LAB[cap.group(2)]}: "); r.bold = True; r.font.size = Pt(9)
        add_runs(p, cap.group(1), Pt(9))
        continue
    if blk.startswith("\\begin{table}"):
        cap = re.search(r"\\caption\{(.*?)\}\s*\\label\{([^}]*)\}", blk, re.S)
        p = doc.add_paragraph(); r = p.add_run(f"Table {LAB[cap.group(2)]}: "); r.bold = True; r.font.size = Pt(9)
        add_runs(p, cap.group(1), Pt(9))
        inner = re.search(r"\\midrule(.*?)\\bottomrule", blk, re.S).group(1)
        head = re.search(r"\\toprule(.*?)\\midrule", blk, re.S).group(1)
        inner = re.sub(r"\\inputtable\{([^}]*)\}", lambda m: (ROOT / m.group(1)).read_text(encoding="utf-8"), inner)
        rows = [r for r in (x.strip() for x in (head + "\\\\" + inner).split("\\\\")) if r]
        ncol = max(len(r.split("&")) for r in rows)
        t = doc.add_table(rows=0, cols=ncol); t.style = "Table Grid"
        for i, row in enumerate(rows):
            cells = t.add_row().cells
            parts = [c.strip() for c in row.split("&")]
            mc = re.match(r"\\multicolumn\{(\d)\}\{[^}]*\}\{(.*)\}", parts[1]) if len(parts) > 1 else None
            if mc:  # one merged two-column cell (used once)
                parts = [parts[0], mc.group(2), ""] + parts[2:]
            for c, txt in zip(cells, parts):
                add_runs(c.paragraphs[0], txt, Pt(8), base_bold=(i == 0))
        doc.add_paragraph()
        continue
    # running text: sections, paragraphs
    for para in re.split(r"\n\s*\n", blk):
        para = re.sub(r"%[^\n]*", "", para).strip()
        para = re.sub(r"\\(maketitle|vspace\{[^}]*\}|raggedbottom|label\{[^}]*\}|noindent|smallskip)", "", para).strip()
        if not para: continue
        while True:  # one or more headings at the start of the block
            m = re.match(r"\\(section|subsection)\{", para)
            if not m: break
            arg, rest = balanced(para[m.end() - 1:])
            if m.group(1) == "section": SEC[0] += 1; SEC[1] = 0; num = f"{SEC[0]}"
            else: SEC[1] += 1; num = f"{SEC[0]}.{SEC[1]}"
            add_runs(doc.add_heading(level=1 if m.group(1) == "section" else 2), f"{num}  {arg}")
            para = rest.strip()
        if not para: continue
        p = doc.add_paragraph()
        if para.startswith("\\paragraph{"):
            arg, para = balanced(para[len("\\paragraph"):])
            add_runs(p, arg + " ", base_bold=True)
        add_runs(p, para.strip())

# references (numbered, from the .bbl so the order matches the PDF)
doc.add_heading("References", level=1)
from docx.enum.section import WD_SECTION  # references in two columns, as in the LaTeX version
refsec = doc.add_section(WD_SECTION.CONTINUOUS)
cols = refsec._sectPr.find(qn("w:cols"))
if cols is None:
    from docx.oxml import OxmlElement
    cols = OxmlElement("w:cols"); refsec._sectPr.append(cols)
cols.set(qn("w:num"), "2"); cols.set(qn("w:space"), "425")
for i, m in enumerate(re.finditer(r"\\bibitem\[.*?\]\{[^}]+\}(.*?)(?=\\bibitem|\\end\{thebibliography\})", bbl, re.S), 1):
    s = m.group(1)
    s = re.sub(r"\\newblock\s*", " ", s); s = s.replace("\\penalty0", "")
    s = re.sub(r"\\natexlab\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\doi\{([^}]*)\}", r"doi:\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.first_line_indent = Cm(-0.8)
    s = re.sub(r"\\url\{([^}]*)\}", r"\1", s).replace("{", "").replace("}", "")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT  # long URLs: justification would stretch the spacing
    p.paragraph_format.space_after = Pt(1); p.add_run(f"[{i}] ").font.size = Pt(8); add_runs(p, s, Pt(8))

# uniform print style: black Times New Roman everywhere, justified running text (tables and centred lines excepted)
from docx.shared import RGBColor
BLACK = RGBColor(0, 0, 0)
BODY = float(__import__("os").environ.get("BODYPT", "11"))
for name, size in (("Normal", BODY), ("Heading 1", BODY + 2), ("Heading 2", BODY + 0.5), ("List Bullet", BODY)):
    s = doc.styles[name]; s.font.name = "Times New Roman"; s.font.size = Pt(size); s.font.color.rgb = BLACK
    s.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman"); s.element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman"); s.element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    if name.startswith("Heading"):
        s.font.bold = True; s.font.italic = False
        s.paragraph_format.space_before = Pt(8); s.paragraph_format.space_after = Pt(3)
doc.styles["Normal"].paragraph_format.space_after = Pt(3); doc.styles["Normal"].paragraph_format.line_spacing = 1.0
for par in doc.paragraphs:
    if par.alignment is None and not par.style.name.startswith("Heading"):
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for r in par.runs: r.font.color.rgb = BLACK
for tb in doc.tables:
    for row in tb.rows:
        for c in row.cells:
            for par in c.paragraphs:
                for r in par.runs: r.font.color.rgb = BLACK

out = ROOT / f"{stem}.docx"
doc.save(out); shutil.rmtree(tmp, ignore_errors=True)
print("wrote", out, "| equations:", eqn)
