"""Exports every TikZ diagram in figures/source/ as a standalone vector PDF (figures/pdf/) and a 300-dpi PNG preview
(figures/previews/). The manuscript itself \\input s the same sources, so the exports are for reuse and review.
Requires pdflatex (TeX Live or MiKTeX with the standalone and tikz packages) and pdftoppm (Poppler).
Run after generate_figures.py (some diagrams use numbers from results/numbers.tex):  python code/build_tikz_figures.py"""
import shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, PDF, PNG = ROOT / "figures" / "source", ROOT / "figures" / "pdf", ROOT / "figures" / "previews"
PREAMBLE = r"""\documentclass[border=4pt]{standalone}
\usepackage[T1]{fontenc}\usepackage{lmodern}\usepackage{amsmath,amssymb}
\usepackage{tikz}\usetikzlibrary{positioning,arrows.meta,shapes.geometric,fit,backgrounds,calc,decorations.pathreplacing}
\input{colors.tex}
\newcommand{\Kf}{\mathrm{Kf}}
\input{numbers.tex}\input{numbers_ministries.tex}\input{numbers_ews.tex}
\begin{document}
\input{figure.tex}
\end{document}
"""
failed = []
for src in sorted(SRC.glob("*.tex")):
    if src.name == "colors.tex":
        continue
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copy(src, t / "figure.tex"); shutil.copy(SRC / "colors.tex", t / "colors.tex"); [shutil.copy(ROOT / "results" / n, t / n) for n in ("numbers.tex", "numbers_ministries.tex", "numbers_ews.tex")]
        (t / "wrap.tex").write_text(PREAMBLE, encoding="utf-8")
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "wrap.tex"], cwd=t, capture_output=True, text=True)
        if r.returncode != 0 or not (t / "wrap.pdf").exists():
            failed.append(src.name); print("FAILED", src.name); print("\n".join(l for l in r.stdout.splitlines() if l.startswith("!"))[:600]); continue
        shutil.copy(t / "wrap.pdf", PDF / f"{src.stem}.pdf")
        subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(PDF / f"{src.stem}.pdf"), str(PNG / src.stem)], capture_output=True)
        print("ok", src.stem)
sys.exit(1 if failed else 0)
