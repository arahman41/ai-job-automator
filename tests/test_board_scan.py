import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("board_scan", Path(__file__).parents[1] / "tools" / "board_scan.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)


def role(**kw):
    return {**dict(slug="acme", title="Software Engineer", age=1, body="Python and SQL."), **kw}


def test_keeps_a_fresh_entry_level_role():
    assert bs.passes(role(), done=set(), needs_sponsorship=True)


def test_drops_old_applied_and_experienced_roles():
    assert not bs.passes(role(age=8), set(), False)
    assert not bs.passes(role(), {"acme"}, False)
    assert not bs.passes(role(body="5+ years of experience required."), set(), False)


def test_sponsorship_screen_only_for_people_who_need_it():
    r = role(body="We are unable to sponsor visas.")
    assert not bs.passes(r, set(), True)
    assert bs.passes(r, set(), False)


def test_title_filter():
    assert bs.title_ok("QA Engineer")
    assert not bs.title_ok("Senior Software Engineer")
    assert not bs.title_ok("Account Executive")
