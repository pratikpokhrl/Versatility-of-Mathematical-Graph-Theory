"""Flesch-Kincaid grade level of the prose in each section (LaTeX commands, maths, tables and figures stripped).
Target for this manuscript: grade 11-12.   Run: python code/readability.py"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def prose(tex):
    tex = re.sub(r"(?<!\\)%.*", "", tex)  # comments only; keep escaped \%
    tex = re.sub(r"\\begin\{(table|figure|equation|align|gather|algorithm|tabular|tabularx)\*?\}.*?\\end\{\1\*?\}", " ", tex, flags=re.S)
    tex = re.sub(r"\$[^$]*\$|\\\[.*?\\\]", " X ", tex, flags=re.S)                 # maths -> one word
    tex = re.sub(r"\\(sub)*section\*?\{[^}]*\}|\\paragraph\{[^}]*\}", " ", tex)       # headings are not sentences
    tex = re.sub(r"\\[a-zA-Z]+\{\}", " 9 ", tex)                                       # number macros like \supFlow{} count as one word
    tex = re.sub(r"\\(cite[pt]?|citealp|cref|Cref|ref|label|eqref)\{[^}]*\}", " ", tex)
    tex = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", tex).replace("{", " ").replace("}", " ")
    return tex


def syllables(word):
    w = word.lower().strip(".,;:!?()'\"")
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def grade(text):
    sentences = [s for s in re.split(r"[.!?]+\s", text) if len(s.split()) > 2]
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*|\d[\d.,]*", text)]
    if not sentences or not words:
        return 0.0, 0, 0.0
    syl = sum(syllables(w) for w in words)
    return 0.39 * len(words) / len(sentences) + 11.8 * syl / len(words) - 15.59, len(words), len(words) / len(sentences)


assert abs(grade("The cat sat on the mat. The dog ran to the park.")[0]) < 3  # simple text scores low

if __name__ == "__main__":
    files = sorted((ROOT / "sections").glob("*.tex"))
    abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", (ROOT / "main.tex").read_text(encoding="utf-8"), re.S).group(1)
    rows = [("abstract", *grade(prose(abstract)))] + [(f.stem, *grade(prose(f.read_text(encoding="utf-8")))) for f in files]
    for name, g, n, wps in rows:
        print(f"{name:32} grade {g:5.1f}   words {n:5d}   words/sentence {wps:4.1f}")
    total = sum(n for _, _, n, _ in rows)
    print(f"{'weighted mean':32} grade {sum(g * n for _, g, n, _ in rows) / total:5.1f}   words {total}")
