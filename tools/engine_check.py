#!/usr/bin/env python3
"""engine_check: the independent, deterministic judge of the resume loop.

The drafting agent proposes an application spec; this script decides whether it
is acceptable. It is separate from the drafter on purpose (a loop that grades
its own homework always passes) and it is machine-decidable: every check is a
regex, a count or a set lookup, never "looks right".

Three layers:
  * check_spec   - the spec before anything is compiled: every bullet must come
                   from the bank (so no claim exists that the profile does not
                   support), numbers must exist in the bank, the letter length
                   and the lesson rules apply.
  * check_texts  - the extracted PDF text layer: junk characters, footers,
                   dates, literal phone and email, one-line letter header.
  * check_pages  - page counts against the limits.

Rules live in docs/lessons_rules.json. Each rule is tied to a lesson and must
carry a bad and a good example (tests/test_engine_check.py enforces this), so a
mistake logged in docs/LESSONS.md becomes a check that cannot silently rot.
"""
import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_RULES = REPO / "docs" / "lessons_rules.json"
# A number is a claim only when it is not glued to letters or digits: "41" in
# "github.com/yourname" and the "1" in "F1" are identifiers, not metrics.
NUMBER = re.compile(r"(?<![A-Za-z0-9])\d+(?:[.,]\d+)*%?")


def load_rules(path=DEFAULT_RULES):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _finding(rule, severity, message, where="", lesson=""):
    return {"rule": rule, "severity": severity, "message": message, "where": where, "lesson": lesson}


def has_errors(findings):
    return any(f["severity"] == "error" for f in findings)


def rule_triggers(rule, text):
    """True when the rule would raise a finding on this text."""
    found = re.search(rule["pattern"], text) is not None
    return (not found) if rule["type"] == "required_regex" else found


def _resolve(entries, bank, where, findings):
    """Bullet entries to (kind, text); unknown IDs are errors, custom text a warning."""
    out = []
    for entry in entries:
        if isinstance(entry, dict) and "custom" in entry:
            findings.append(_finding("spec-custom-bullet", "warn",
                                     "Custom bullet needs a user-confirmed fact first: " + entry["custom"][:60], where))
            out.append(("custom", entry["custom"]))
        elif isinstance(entry, str) and entry in bank.get("bullets", {}):
            out.append(("bank", bank["bullets"][entry]["text"]))
        else:
            findings.append(_finding("spec-unknown-bullet", "error", f"Bullet {entry!r} is not in the bank", where))
    return out


def _spec_texts(spec, bank, findings):
    cv, custom = [spec.get("summary", "")], []
    cv.extend(f"{label} {value}" for label, value in spec.get("skills", []))
    for section, head in (("experience", ("title", "org")), ("projects", ("title", "stack"))):
        for item in spec.get(section, []):
            where = f"{section}:{item.get(head[1], '')}"
            cv.append(" ".join(str(item.get(k, "")) for k in head))
            for kind, text in _resolve(item.get("bullets", []), bank, where, findings):
                cv.append(text)
                if kind == "custom":
                    custom.append(text)
    letter = spec.get("letter", {})
    return cv, custom, [letter.get("salutation", "")] + list(letter.get("paragraphs", []))


def _allowed_numbers(bank):
    allowed = set(bank.get("extra_numbers", []))
    for b in bank.get("bullets", {}).values():
        allowed.update(NUMBER.findall(b["text"]))
    return allowed | {n.rstrip("%") for n in allowed}


def _apply_rules(rules, cv_texts, letter_texts, stage, findings):
    for r in rules:
        if stage not in r.get("stage", ["spec", "text"]):
            continue
        targets = []
        if r["scope"] in ("cv", "both"):
            targets.append(("cv", "\n".join(cv_texts)))
        if r["scope"] in ("letter", "both"):
            targets.append(("letter", "\n".join(letter_texts)))
        for where, text in targets:
            if rule_triggers(r, text):
                findings.append(_finding(r["id"], r["severity"], r["message"], where, r["lesson"]))


def check_spec(spec, bank, rules_doc):
    findings = []
    cv, custom, letter = _spec_texts(spec, bank, findings)
    if any("\\" in t for t in cv + letter):
        findings.append(_finding("spec-backslash", "error",
                                 "Spec text must be plain text; the builder escapes LaTeX characters itself."))
    allowed = _allowed_numbers(bank)
    seen = set()
    for text in [spec.get("summary", "")] + custom + letter[1:]:
        for token in NUMBER.findall(text):
            if token not in allowed and token.rstrip("%") not in allowed and token not in seen:
                seen.add(token)
                findings.append(_finding("spec-unknown-number", "error",
                                         f"Number {token} is not in the bank of confirmed facts", "spec"))
    lo, hi = rules_doc["limits"]["letter_words"]
    count = sum(len(p.split()) for p in letter[1:])
    if not lo <= count <= hi:
        findings.append(_finding("spec-letter-length", "error",
                                 f"Letter body is {count} words; the limit is {lo} to {hi}", "letter"))
    _apply_rules(rules_doc["rules"], cv, letter, "spec", findings)
    return findings


def check_texts(cv_text, letter_text, spec, rules_doc):
    findings = []
    _apply_rules(rules_doc["rules"], [cv_text], [letter_text], "text", findings)
    for line in letter_text.splitlines():
        if "linkedin.com" in line and "@" not in line:
            findings.append(_finding("text-header-one-line", "error",
                                     "Letter header wrapped; email, phone and LinkedIn must fit on one line.",
                                     "letter", "L7"))
            break
    return findings


def check_pages(cv_pages, letter_pages, rules_doc):
    limits = rules_doc["limits"]["pages"]
    findings = []
    if cv_pages != limits["cv"]:
        findings.append(_finding("text-pages-cv", "error", f"CV is {cv_pages} pages; it must be {limits['cv']}", "cv", "L4"))
    if letter_pages != limits["letter"]:
        findings.append(_finding("text-pages-letter", "error",
                                 f"Letter is {letter_pages} pages; it must be {limits['letter']}", "letter"))
    return findings


def keyword_coverage(text, keywords):
    """Case- and whitespace-insensitive: extractors split kerned pairs ("AWS" read as "A WS")."""
    low = text.lower()
    squashed = re.sub(r"\s+", "", low)

    def found(keyword):
        key = keyword.lower()
        return key in low or re.sub(r"\s+", "", key) in squashed

    return {"covered": [k for k in keywords if found(k)], "missing": [k for k in keywords if not found(k)]}


def extract_pdf_text(path):
    from pypdf import PdfReader  # imported here so the pure checks work without it

    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages), len(reader.pages)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Judge an application spec and, optionally, its compiled PDFs.")
    ap.add_argument("spec")
    ap.add_argument("--bank", required=True)
    ap.add_argument("--rules", default=str(DEFAULT_RULES))
    ap.add_argument("--cv-pdf")
    ap.add_argument("--letter-pdf")
    args = ap.parse_args(argv)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    bank = json.loads(Path(args.bank).read_text(encoding="utf-8"))
    rules = load_rules(args.rules)
    findings, coverage = check_spec(spec, bank, rules), None
    if args.cv_pdf and args.letter_pdf:
        cv_text, cv_pages = extract_pdf_text(args.cv_pdf)
        letter_text, letter_pages = extract_pdf_text(args.letter_pdf)
        findings += check_texts(cv_text, letter_text, spec, rules) + check_pages(cv_pages, letter_pages, rules)
        coverage = keyword_coverage(cv_text, spec.get("required_keywords", []))
    print(json.dumps({"ok": not has_errors(findings), "findings": findings, "coverage": coverage}, indent=2))
    return 1 if has_errors(findings) else 0


if __name__ == "__main__":
    sys.exit(main())
