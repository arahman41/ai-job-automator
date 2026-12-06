"""Match an application form label to an answer from the answer bank, or tell the caller to ask the user.

Used by /assist. It never invents an answer: an unknown label or a key missing from the bank returns action "ask".
Voluntary self-identification (gender, race, veteran, disability) is filled only from answers the user supplied
(eeo_* keys in the bank); anything not supplied returns "ask".
"""
import re

# Voluntary self-identification: the user answers these every time, never the tool.
SELF_ID = re.compile(
    r"\b(gender|sex|race|ethnic\w*|hispanic|latino|veteran|disabilit\w*|pronoun\w*|sexual orientation|transgender|lgbtq?\w*)\b", re.I)

# Ordered most specific first. Each rule: (answer key, pattern on the normalized label).
RULES = [
    ("requires_sponsorship", r"sponsor|visa"),
    ("work_authorized_us", r"authori[sz]ed to work|work authori[sz]ation|eligible to work|right to work|legally (able|allowed)"),
    ("willing_to_relocate", r"relocat"),
    ("availability", r"start date|when can you start|available to start|availability|earliest start"),
    ("first_name", r"^(legal )?first name|given name|^forename"),
    ("last_name", r"^(legal )?last name|surname|family name"),
    ("full_name", r"^(full |legal )?name$|^your name$"),
    ("email", r"e-?mail"),
    ("phone", r"phone|mobile|telephone|cell"),
    ("linkedin", r"linked ?in"),
    ("github", r"git ?hub"),
    ("grad_date_current", r"graduat\w* (date|year|month)|expected graduation|date of graduation"),
    ("school_current", r"^(school|university|college|institution)\b|school.*name|name of (school|university)"),
    ("degree_current", r"^degree\b|degree (type|level|name)|level of education|highest (degree|education)"),
    ("salary_expectation", r"salary|compensation|pay expectation|desired pay"),
    ("address", r"\baddress\b|street"),
]


SELF_ID_KEYS = [
    ("eeo_sexual_orientation", r"sexual orientation"),
    ("eeo_hispanic_latino", r"hispanic|latino"),
    ("eeo_race", r"\brace\b|ethnic"),
    ("eeo_veteran", r"veteran"),
    ("eeo_disability", r"disabilit"),
    ("eeo_gender", r"\bgender\b|\bsex\b"),
]


def self_id_key(norm):
    for key, pattern in SELF_ID_KEYS:
        if re.search(pattern, norm):
            return key
    return None


def normalize(label):
    s = (label or "").lower()
    s = re.sub(r"\(.*?(required|optional).*?\)", " ", s)
    s = re.sub(r"[*:?]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def match(label, answers):
    """Return {"action": "fill"|"ask", "key": str|None, "value": str|None, "reason": str}."""
    norm = normalize(label)
    if SELF_ID.search(norm):
        key = self_id_key(norm)
        value = answers.get(key) if key else None
        if value:
            return {"action": "fill", "key": key, "value": value, "reason": "user-supplied self-identification answer: confirm the option wording on the form"}
        return {"action": "ask", "key": key, "value": None, "reason": "voluntary self-identification: the user answers"}
    for key, pattern in RULES:
        if re.search(pattern, norm):
            value = answers.get(key)
            if value in (None, ""):
                return {"action": "ask", "key": key, "value": None, "reason": f"no '{key}' in the answer bank"}
            return {"action": "fill", "key": key, "value": value, "reason": "matched"}
    return {"action": "ask", "key": None, "value": None, "reason": "no matching rule"}


def verify(expected, actual):
    """Second pass: return (label, expected, actual) for every field whose value differs."""
    return [(k, v, actual.get(k, "")) for k, v in expected.items() if (actual.get(k, "") or "").strip() != (v or "").strip()]
