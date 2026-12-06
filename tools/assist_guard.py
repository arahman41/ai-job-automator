#!/usr/bin/env python3
"""assist_guard: the safety layer of assisted apply.

Assisted apply lets an agent drive a browser to fill an application form and
stop before submit. This module holds the decisions that must not depend on the
agent's judgment in the moment:

  * host_allowed   - only HTTPS pages on standard ATS apexes (greenhouse.io,
                     lever.co, myworkdayjobs.com, workday.com, ashbyhq.com,
                     smartrecruiters.com, workable.com), with look-alike and
                     userinfo tricks failing closed; LinkedIn is never automated.
  * check_answers  - the answers file must be complete and truthful: work
                     authorization Yes, sponsorship needed Yes, never evasive.
  * needs_human    - CAPTCHA, verification codes, email confirmation and
                     two-factor prompts hand control back to the human.
  * is_final_submit- the buttons the agent must never click.
  * load_secrets, leaks, redact - the login password lives only in a
                     git-ignored file and must never appear in a log, a
                     document or a tracked file.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

ATS_APEXES = ("greenhouse.io", "lever.co", "myworkdayjobs.com", "workday.com",
              "ashbyhq.com", "smartrecruiters.com", "workable.com")
NEVER_AUTOMATE = ("linkedin.com",)
REQUIRED_ANSWERS = ("work_authorized_us", "requires_sponsorship", "phone", "email",
                    "linkedin", "github", "address")

HUMAN_STOPS = {
    "captcha": r"captcha|are you a robot|security check|unusual activity",
    "verification code": r"verification code|security code|one-time (?:code|password)|\botp\b",
    "email verification": r"verify your e-?mail|confirm your e-?mail",
    "two-factor": r"two-?factor|\b2fa\b|multi-?factor",
}
FINAL_SUBMIT = re.compile(r"^(?:submit(?: application)?|apply(?: now)?|send application|finish|"
                          r"complete application|confirm and submit)$", re.IGNORECASE)


def _under(host, apex):
    return host == apex or host.endswith("." + apex)


def host_allowed(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or "@" in parts.netloc:
        return False
    host = (parts.hostname or "").lower()
    if not host or any(_under(host, apex) for apex in NEVER_AUTOMATE):
        return False
    return any(_under(host, apex) for apex in ATS_APEXES)


def check_answers(answers):
    problems = [f"missing answer: {key}" for key in REQUIRED_ANSWERS if not str(answers.get(key, "")).strip()]
    for key, label in (("work_authorized_us", "work authorization"), ("requires_sponsorship", "sponsorship needed")):
        if answers.get(key) and answers[key] != "Yes":
            problems.append(f"{label} must be answered truthfully (Yes), never evasively")
    return problems


def needs_human(text):
    return [reason for reason, pattern in HUMAN_STOPS.items() if re.search(pattern, text, re.IGNORECASE)]


def is_final_submit(label):
    return FINAL_SUBMIT.match(label.strip()) is not None


GO_GATES = ("fresh_verified", "no_dealbreaker", "answers_complete")


def click_allowed(label, url, page_text, answers, go=False, gates=None):
    """Decide whether the agent may click `label` now. Returns (allowed, reason).

    Every click needs an allowlisted host and a page that does not need a human.
    A final Submit additionally needs go mode (the user typed `/hunt go` this
    session), truthful and complete answers, and every gate in GO_GATES true.
    """
    if not host_allowed(url):
        return False, "host is not on the allowlist (never LinkedIn, http, or lookalikes)"
    stops = needs_human(page_text)
    if stops:
        return False, "page needs a human: " + ", ".join(stops)
    if not is_final_submit(label):
        return True, "not a final submit"
    if not go:
        return False, "final submit needs go mode (the user must type /hunt go)"
    problems = check_answers(answers)
    if problems:
        return False, "answers not safe to submit: " + "; ".join(problems)
    gates = gates or {}
    failed = [g for g in GO_GATES if gates.get(g) is not True]
    if failed:
        return False, "gate not met: " + ", ".join(failed)
    return True, "go mode, all gates met"


def load_secrets(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not data.get("username") or not data.get("password"):
        raise ValueError("secrets file needs a username and a password")
    return {"username": data["username"], "password": data["password"]}


def leaks(text, secrets):
    return secrets["password"] in text


def redact(text, secrets):
    return text.replace(secrets["password"], "[REDACTED]")
