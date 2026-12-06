#!/usr/bin/env python3
"""engine_build: render, compile and judge one application from a spec.

A spec is a small JSON file that references bullets in the bank by ID, so a CV
bullet cannot exist unless the profile supports it. This script:

  1. judges the spec with engine_check (nothing is written if it has errors),
  2. renders the one-page moderncv CV and the hybrid cover letter,
  3. compiles them (lualatex twice for the CV, xelatex for the letter),
  4. judges the compiled PDFs (text layer, page counts, keyword coverage),
  5. appends one line per run to job_scraper/engine_runs.jsonl so the rules
     that fire most often are visible.

Every formatting lesson from docs/LESSONS.md is encoded in the templates below
(plain-text contact line, plain bullets, no page counter, escaped specials,
stack-first project headings) so it cannot recur by accident.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import engine_check as ec

CV_PREAMBLE = r"""%% CV - @NAME@ - @TAG@
%% One-page tailored CV. Compile with: lualatex @FILE@.tex (twice, after deleting aux files)
\documentclass[10pt,letterpaper,sans]{moderncv}
\moderncvstyle{banking}
\moderncvcolor{blue}
\renewcommand*{\namefont}{\fontsize{30}{32}\bfseries\upshape}
\colorlet{firstnamecolor}{color1}
\colorlet{lastnamecolor}{color1}
\colorlet{namecolor}{color1}
\renewcommand*{\sectionstyle}[1]{{\sectionfont\color{color1}#1}}
\usepackage[utf8]{inputenc}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage{needspace}
\AtEndPreamble{\hypersetup{
    colorlinks=true,
    linkcolor=blue,
    filecolor=magenta,
    urlcolor=blue,
    pdftitle={@NAME@ - CV},
    pdfpagemode=UseNone,
}}
\usepackage[scale=0.84]{geometry}
\setlength{\hintscolumnwidth}{2.6cm}
\name{@FIRST@}{@LAST@}
\address{@ADDRESS@}{}{}
\extrainfo{@PHONE@ \textbar{} \href{mailto:@EMAIL_RAW@}{@EMAIL@} \textbar{} \href{https://@LINKEDIN_RAW@}{@LINKEDIN@} \textbar{} \href{https://@GITHUB_RAW@}{@GITHUB@}}
\renewcommand*{\listitemsymbol}{\textcolor{color1}{\small\textbullet}}
\begin{document}
\pagestyle{empty}
\renewcommand*{\labelitemi}{\textcolor{color1}{\small\textbullet}}
\renewcommand*{\labelitemii}{\textcolor{color1}{\small\textbullet}}
\makecvtitle
\vspace{-14pt}
\small{@SUMMARY@}
"""

LETTER_PREAMBLE = r"""%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Cover Letter - @TAG@
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
\documentclass[]{cover}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\rfoot{Page \thepage \hspace{0pt}}
\thispagestyle{empty}
\renewcommand{\headrulewidth}{0pt}
\begin{document}
\namesection{}{\Huge{@NAME@}}{  \href{mailto:@EMAIL_RAW@}{@EMAIL@} | @PHONE@ |  \urlstyle{same}\href{https://@LINKEDIN_RAW@}{@LINKEDIN@}
}
\currentdate{\today}
"""


def escape_latex(text):
    """Escape the characters that break or silently truncate LaTeX; reject backslashes."""
    if "\\" in text:
        raise ValueError("spec text must be plain text, not LaTeX: " + text[:40])
    for char, escaped in (("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_")):
        text = text.replace(char, escaped)
    return text


def _fill(template, values):
    for token, value in values.items():
        template = template.replace("@" + token + "@", value)
    return template


def _contact(bank):
    c = bank["contact"]
    return {
        "NAME": escape_latex(f"{c['first']} {c['last']}"), "FIRST": escape_latex(c["first"]),
        "LAST": escape_latex(c["last"]), "ADDRESS": escape_latex(c["address"]),
        "PHONE": escape_latex(c["phone"]),
        "EMAIL": escape_latex(c["email"]), "EMAIL_RAW": c["email"],
        "LINKEDIN": escape_latex(c["linkedin"]), "LINKEDIN_RAW": c["linkedin"],
        "GITHUB": escape_latex(c["github"]), "GITHUB_RAW": c["github"],
    }


def _bullet_texts(entries, bank):
    texts = []
    for entry in entries:
        texts.append(entry["custom"] if isinstance(entry, dict) else bank["bullets"][entry]["text"])
    return texts


def _itemize(texts):
    return "\\begin{itemize}\n" + "\n".join("\\item {" + escape_latex(t) + "}" for t in texts) + "\n\\end{itemize}"


def render_cv(spec, bank):
    values = _contact(bank)
    values.update({"TAG": escape_latex(spec.get("tag", spec["key"])), "FILE": "main_" + spec["key"],
                   "SUMMARY": escape_latex(spec["summary"])})
    tex = _fill(CV_PREAMBLE, values)
    tex += "\\section{Skills}\n\\vspace{-2pt}\n"
    tex += "\n".join("\\cvitem{%s}{%s}" % (escape_latex(a), escape_latex(b)) for a, b in spec["skills"]) + "\n"
    sections = {
        "exp": "\\section{Experience}\n\\vspace{-2pt}\n" + "".join(
            "\\cventry{%s}{%s}{%s}{%s}{}{%s}\n" % (
                escape_latex(e["dates"]), escape_latex(e["title"]), escape_latex(e["org"]),
                escape_latex(e["loc"]), _itemize(_bullet_texts(e["bullets"], bank)))
            for e in spec["experience"]),
        # Project headings put the stack first: \cventry prints argument 2 italic and 3 bold.
        "proj": "\\section{Projects}\n\\vspace{-2pt}\n" + "".join(
            "\\cventry{}{%s}{%s}{}{}{%s}\n" % (
                escape_latex(p["stack"]), escape_latex(p["title"]), _itemize(_bullet_texts(p["bullets"], bank)))
            for p in spec["projects"]),
    }
    for name in spec.get("order", ["exp", "proj"]):
        tex += sections[name]
    education = bank.get("education", [])
    if education:
        tex += "\\section{Education}\n\\vspace{-2pt}\n" + "".join(
            "\\cventry{%s}{%s}{%s}{%s}{}{}\n" % tuple(escape_latex(e[k]) for k in ("dates", "degree", "school", "loc"))
            for e in education)
    return tex + "\\end{document}\n"


def render_letter(spec, bank):
    values = _contact(bank)
    values["TAG"] = escape_latex(spec.get("tag", spec["key"]))
    tex = _fill(LETTER_PREAMBLE, values)
    letter = spec["letter"]
    tex += "\\lettercontent{%s}\n\n" % escape_latex(letter["salutation"])
    for paragraph in letter["paragraphs"]:
        tex += "\\lettercontent{%s}\n\n" % escape_latex(paragraph)
    return tex + "\\begin{flushright}\n\\closing{Best,}\n\n\\signature{%s}\n\\end{flushright}\n\\end{document}\n" % values["NAME"]


def _clean_aux(directory, stem):
    for ext in (".aux", ".out", ".log"):
        path = directory / (stem + ext)
        if path.exists():
            path.unlink()


def _run_tex(engine, directory, tex_name, passes):
    extra = os.environ.get("ENGINE_TEX_FLAGS", "").split()
    for _ in range(passes):
        result = subprocess.run([engine, "-interaction=nonstopmode", *extra, tex_name], cwd=directory,
                                capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
    return result.returncode == 0


def _log(out_root, report):
    log = Path(out_root) / "job_scraper" / "engine_runs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    entry = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "key": report["key"], "ok": report["ok"],
             "rules": sorted({f["rule"] for f in report["findings"]})}
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def build(spec_path, bank_path, out_root, compile_pdfs=True, rules_path=ec.DEFAULT_RULES):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    bank = json.loads(Path(bank_path).read_text(encoding="utf-8"))
    rules = ec.load_rules(rules_path)
    out_root = Path(out_root)
    findings = ec.check_spec(spec, bank, rules)
    report = {"key": spec["key"], "ok": not ec.has_errors(findings), "findings": findings,
              "coverage": None, "files": []}
    if not report["ok"]:
        _log(out_root, report)
        return report
    cv_dir, letter_dir = out_root / "cv", out_root / "cover_letters"
    cv_stem, letter_stem = "main_" + spec["key"], "cover_" + spec["key"]
    (cv_dir / (cv_stem + ".tex")).write_text(render_cv(spec, bank), encoding="utf-8")
    (letter_dir / (letter_stem + ".tex")).write_text(render_letter(spec, bank), encoding="utf-8")
    report["files"] = [f"cv/{cv_stem}.tex", f"cover_letters/{letter_stem}.tex"]
    if compile_pdfs:
        _clean_aux(cv_dir, cv_stem)
        _clean_aux(letter_dir, letter_stem)
        built = _run_tex("lualatex", cv_dir, cv_stem + ".tex", 2) and _run_tex("xelatex", letter_dir, letter_stem + ".tex", 1)
        if not built:
            findings.append({"rule": "build-compile-failed", "severity": "error", "where": "build", "lesson": "",
                             "message": "LaTeX failed to compile; read the .log next to the .tex."})
        else:
            cv_text, cv_pages = ec.extract_pdf_text(cv_dir / (cv_stem + ".pdf"))
            letter_text, letter_pages = ec.extract_pdf_text(letter_dir / (letter_stem + ".pdf"))
            findings += ec.check_texts(cv_text, letter_text, spec, rules) + ec.check_pages(cv_pages, letter_pages, rules)
            report["coverage"] = ec.keyword_coverage(cv_text, spec.get("required_keywords", []))
            report["files"] += [f"cv/{cv_stem}.pdf", f"cover_letters/{letter_stem}.pdf"]
        _clean_aux(cv_dir, cv_stem)
        _clean_aux(letter_dir, letter_stem)
        report["ok"] = not ec.has_errors(findings)
    _log(out_root, report)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render, compile and judge one application spec.")
    ap.add_argument("spec")
    ap.add_argument("--bank", required=True)
    ap.add_argument("--out-root", default=str(ec.REPO))
    ap.add_argument("--no-compile", action="store_true")
    args = ap.parse_args(argv)
    report = build(args.spec, args.bank, args.out_root, compile_pdfs=not args.no_compile)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
