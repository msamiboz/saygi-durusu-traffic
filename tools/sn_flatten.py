"""Build a Springer Nature (sn-jnl) submission from a paper source in paper/.

    python tools/sn_flatten.py paper/main.tex paper/lsrs

Writes OUT/manuscript.tex as one file, as the template asks: no \\input, number macros
and tables inlined, non-ASCII letters as TeX codes, figures copied next to it with flat
names, bibliography file copied. The manuscript is anonymized for double-anonymous
review: no author, no repository link, no PDF author metadata. Title page material
(name, affiliation, declarations) goes in OUT/title_page.tex.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

TEMPLATE = Path(__file__).parent / "sn-template"  # sn-jnl.cls and sn-basic.bst

TEX = {
    "İ": r"\.{I}", "ı": r"{\i}", "ş": r"\c{s}", "Ş": r"\c{S}", "ç": r"\c{c}", "Ç": r"\c{C}",
    "ğ": r"\u{g}", "Ğ": r"\u{G}", "ü": r'\"u', "Ü": r'\"U', "ö": r'\"o', "Ö": r'\"O',
    "â": r"\^a", "î": r"\^{\i}", "û": r"\^u", "é": r"\'e", "á": r"\'a", "–": "--", "—": "---",
    "ó": r"\'o", "í": r"\'{\i}", "ő": r"\H{o}", "ß": r"{\ss}", "‐": "-", "’": "'", "‘": "`", "“": "``", "”": "''", "×": r"$\times$", "−": "-",
}  # fmt: skip


def ascii_tex(s: str) -> str:
    for k, v in TEX.items():
        s = s.replace(k, v)
    bad = sorted({c for c in s if ord(c) > 127})
    if bad:
        raise SystemExit(f"unmapped characters: {bad}")
    return s


def braced(s: str, i: int) -> tuple[str, int]:
    """Content of the {...} group starting at s[i] == '{', and the index after it."""
    depth = 0
    for j in range(i, len(s)):
        depth += {"{": 1, "}": -1}.get(s[j], 0)
        if depth == 0:
            return s[i + 1 : j], j + 1
    raise ValueError("unbalanced braces")


def main(src: str, out: str) -> None:
    src, out = Path(src), Path(out)
    root = src.parent
    out.mkdir(parents=True, exist_ok=True)
    t = src.read_text()
    pre, body = t.split(r"\begin{document}", 1)
    body = body.split(r"\end{document}", 1)[0]

    # number macros, inlined as definitions
    nums = (root / "numbers.tex").read_text().splitlines()
    nums = "\n".join(x for x in nums if x.startswith(r"\newcommand"))

    # tables: \Tab{name} -> contents
    def tab(m):
        inner = (root / "tables" / f"{m.group(1)}.tex").read_text()
        return "{\\footnotesize\\setlength{\\tabcolsep}{3.5pt}\n" + inner.rstrip() + "\\par}"

    body = re.sub(r"\\Tab\{([^}]+)\}", tab, body)

    # figures: copy with flat names
    figdir = root.parent / "figures"

    def fig(m):
        name = Path(m.group(2)).name
        for cand in (root / m.group(2), figdir / name):
            if cand.exists():
                shutil.copy(cand, out / name)
                break
        else:
            raise SystemExit(f"figure not found: {m.group(2)}")
        return f"\\includegraphics{m.group(1)}{{{name}}}"

    body = re.sub(r"\\includegraphics(\[[^\]]*\])?\{([^}]+)\}", fig, body)

    # title, abstract, keywords
    title, _ = braced(pre, pre.index(r"\title{") + len(r"\title"))
    title = title.replace(r"\\", " ")
    a0 = body.index(r"\begin{abstract}")
    a1 = body.index(r"\end{abstract}")
    abstract = body[a0 + len(r"\begin{abstract}") : a1]
    kw = ""
    m = re.search(r"\\textbf\{Keywords:\}(.*)", abstract, re.S)
    if m:
        kw = " ".join(m.group(1).split()).replace(";", ",")
        abstract = abstract[: m.start()]
    abstract = re.sub(r"\\(noindent|medskip)\b", "", abstract).strip()
    jel = re.search(r"%\s*JEL:\s*(.*)", t)
    body = body[a1 + len(r"\end{abstract}") :]
    body = body.replace(r"\maketitle", "")

    # anonymize: drop the data-and-code section (repository link) and bibliography commands
    body = re.sub(
        r"\\section\*\{Data and code\}.*?(?=\\bibliographystyle|\\bibliography|\\appendix)",
        "",
        body,
        flags=re.S,
    )
    body = re.sub(r"\\bibliographystyle\{[^}]*\}\s*", "", body)
    body = re.sub(r"\\bibliography\{[^}]*\}\s*", "", body)
    statements = ""
    if r"\appendix" in body:
        main_part, app = body.split(r"\appendix", 1)
        body = (
            main_part + statements + "\\bibliography{references}\n\n\\begin{appendices}\n"
            + app + "\n\\end{appendices}\n"
        )  # fmt: skip
    else:
        body += statements + "\\bibliography{references}\n"

    jel_line = "\\pacs[JEL Classification]{" + jel.group(1).strip() + "}" if jel else ""
    head = rf"""\documentclass[pdflatex,sn-basic]{{sn-jnl}}

\usepackage{{graphicx}}
\usepackage{{amsmath,amssymb,amsfonts}}
\usepackage{{booktabs}}
\usepackage[title]{{appendix}}
\usepackage{{xcolor}}
\usepackage{{textcomp}}
\usepackage{{url}}

\raggedbottom

{nums}

\begin{{document}}

\title{{{title}}}

\abstract{{{abstract}}}

\keywords{{{kw}}}

{jel_line}

\maketitle
"""
    doc = ascii_tex(head + body + "\n\\end{document}\n")
    (out / "manuscript.tex").write_text(doc)
    (out / "references.bib").write_text(ascii_tex((root / "references.bib").read_text()))
    for f in ("sn-jnl.cls", "sn-basic.bst"):
        shutil.copy(TEMPLATE / f, out / f)
    import json

    apath = out / "author.json"  # personal details, kept out of git
    a = (
        json.loads(apath.read_text())
        if apath.exists()
        else dict.fromkeys(
            ["first", "last", "email", "department", "institution", "city", "country", "orcid"],
            "FILL IN",
        )
    )
    (out / "title_page.tex").write_text(
        ascii_tex(rf"""\documentclass[pdflatex,sn-basic]{{sn-jnl}}
\usepackage{{amsmath}}
\begin{{document}}
\title{{{title}}}
\author*[1]{{\fnm{{{a["first"]}}} \sur{{{a["last"]}}}}}\email{{{a["email"]}}}
\affil*[1]{{\orgdiv{{{a["department"]}}}, \orgname{{{a["institution"]}}},
\orgaddress{{\city{{{a["city"]}}}, \country{{{a["country"]}}}}}}}
\abstract{{Title page for double-anonymous review. ORCID: {a["orcid"]}.}}
\maketitle
\bmhead{{Competing interests}} The author has no relevant financial or non-financial interests to disclose.
\bmhead{{Funding}} No funding was received for this work.
\bmhead{{Data availability}} All data are public: Istanbul Metropolitan Municipality open data portal
(hourly traffic density data set), Turkish Statistical Institute election results, Open-Meteo and
OpenStreetMap. The code that reproduces every number, table and figure is publicly available.
\bmhead{{Generative AI and AI-assisted technologies}} During the preparation of this work the author
used Claude (Anthropic) to write and debug the analysis code and to draft and edit the text. The author
takes full responsibility for the content of the article.
\end{{document}}
""")
    )
    print(f"wrote {out / 'manuscript.tex'} and title_page.tex")


if __name__ == "__main__":
    main(*sys.argv[1:3])
