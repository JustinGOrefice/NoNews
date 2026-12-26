"""The identify live check (evals/documents/run_identify_check.py), which isn't a package. No
test here calls Claude: the command-line tool is a stand-in script."""

import importlib.util
import json
import stat
import sys
from pathlib import Path

import pytest

from nonews.documents import IDENTIFY_PROMPT, DocRef, DocumentFinder
from nonews.sources import ALL_SOURCES_BY_ID

SCRIPT = Path(__file__).resolve().parents[1] / "evals" / "documents" / "run_identify_check.py"
_spec = importlib.util.spec_from_file_location("run_identify_check", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


def ref(kind="national_act", issuer="Canada", number="", name=""):
    return DocRef(kind=kind, name=name, number=number, issuer=issuer, search_queries=[])


def test_the_cases_load_with_their_stories():
    """Every case is a story the finder could get: a known source, paused ones too, that isn't
    a primary one (the finder skips those), and text of its own or from the other sets."""
    cases = check.load_cases()
    assert len({c["id"] for c in cases}) == len(cases) >= 24
    for case in cases:
        assert ALL_SOURCES_BY_ID[case["source_id"]].kind != "primary", case["id"]
        assert case["title"], case["id"]
        assert case["description"], case["id"]
        assert case["why"], case["id"]
        item = check.item_of(case)
        assert item.original_title == case["title"]
    borrowed = next(c for c in cases if c.get("story") == "s088")
    assert borrowed["title"].startswith("Renters' Rights Act becomes law")


def write(path, *cases):
    path.write_text("".join(json.dumps(c) + "\n" for c in cases))
    return path


STORY = {
    "source_id": "bbc-world",
    "title": "An example headline",
    "description": "An example summary.",
    "published": "2026-12-17",
}


@pytest.mark.parametrize(
    ("cases", "message"),
    [
        (
            [
                {"id": "d1", **STORY, "expect": {"kind": ["other"]}},
                {"id": "d1", **STORY, "expect": {"kind": ["other"]}},
            ],
            "d1: id used twice",
        ),
        ([{"id": "d1", "story": "zz9", "expect": {"kind": ["other"]}}], "no story zz9"),
        (
            [{"id": "d1", **STORY, "source_id": "nowhere", "expect": {"kind": ["other"]}}],
            "unknown source",
        ),
        ([{"id": "d1", **STORY, "expect": {"kind": ["uk_law"]}}], "expect.kind"),
        ([{"id": "d1", **STORY, "expect": {"kind": []}}], "expect.kind"),
        (
            [
                {
                    "id": "d1",
                    **STORY,
                    "expect": {"kind": ["other", "national_act"], "parliament": "ca-parliament"},
                }
            ],
            "national_act alone",
        ),
        (
            [
                {
                    "id": "d1",
                    **STORY,
                    "expect": {"kind": ["national_act"], "bill": "C-42", "no_number": True},
                }
            ],
            "both bill and no_number",
        ),
    ],
)
def test_a_mistake_in_the_cases_stops_the_run(tmp_path, cases, message):
    with pytest.raises(SystemExit, match=message):
        check.load_cases(write(tmp_path / "cases.jsonl", *cases), ())


def test_misses():
    act = {"kind": ["national_act"], "parliament": "ca-parliament", "bill": "C-42"}
    assert check.misses(act, ref(number="Bill C-42")) == []
    assert check.misses(act, ref(number="C-24")) == ["number 'C-24' (want C-42)"]
    assert check.misses(act, ref(kind="other", issuer="")) == ["kind other (want national_act)"]
    # The right kind, but an issuer the lookup can't place: the story would get no link.
    assert check.misses(act, ref(issuer="Parliament", number="C-42")) == [
        "issuer 'Parliament' leads to no parliament (want ca-parliament)"
    ]
    assert check.misses(act, ref(issuer="Australia", number="C-42")) == [
        "issuer 'Australia' leads to au-legislation (want ca-parliament)"
    ]
    untitled = {"kind": ["national_act"], "parliament": "gb-legislation", "no_number": True}
    assert check.misses(untitled, ref(issuer="United Kingdom")) == []
    assert check.misses(untitled, ref(issuer="UK", number="HL Bill 12")) == [
        "number 'HL Bill 12' (the story gives none)"
    ]
    either = {"kind": ["other", "none"]}
    assert check.misses(either, ref(kind="none", issuer="")) == []
    assert check.misses(either, ref()) == ["kind national_act (want other or none)"]


def test_summary():
    cases = {
        "d1": {
            "source_id": "cbc-politics",
            "title": "An Act",
            "expect": {"kind": ["national_act"], "parliament": "ca-parliament"},
        },
        "d2": {"source_id": "bbc-world", "title": "A bill", "expect": {"kind": ["other"]}},
    }
    rows = [
        {"id": "d1", "rep": 0, "ref": ref(name="Example Act").model_dump()},
        {"id": "d2", "rep": 0, "ref": ref(kind="other", issuer="").model_dump()},
        {"id": "d2", "rep": 1, "ref": ref(issuer="United Kingdom").model_dump()},
    ]
    summary = check.summarize(rows, cases)
    assert "d1 [cbc-politics] An Act" in summary
    assert "  rep0 ok: national_act, issuer='Canada', name='Example Act'" in summary
    assert "  rep1 WRONG: national_act, issuer='United Kingdom'" in summary
    assert "    kind national_act (want other)" in summary
    assert "Stories: 2; right in every run: 1" in summary
    assert "Wrong: d2" in summary
    assert "Kind differs between runs: d2" in summary


STAND_IN = """\
import json, sys
from pathlib import Path

here = Path(__file__).parent
args = sys.argv[1:]
if args == ["auth", "status"]:
    print(json.dumps(json.loads((here / "auth.json").read_text())))
else:
    (here / "call.json").write_text(json.dumps({"args": args, "stdin": sys.stdin.read()}))
    print((here / "answer.json").read_text())
"""


@pytest.fixture
def cli(tmp_path, monkeypatch):
    """A stand-in for the `claude` command: it answers from files and keeps what it was sent."""
    (tmp_path / "claude.py").write_text(STAND_IN)
    tool = tmp_path / "claude"
    tool.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{tmp_path / "claude.py"}" "$@"\n')
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    (tmp_path / "auth.json").write_text(
        json.dumps({"authMethod": "claude.ai", "subscriptionType": "max"})
    )
    monkeypatch.setenv("CLAUDE_CLI", str(tool))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "an-example-key")
    return tmp_path


def answer(cli, **changes):
    out = {
        "subtype": "success",
        "is_error": False,
        "modelUsage": {"claude-haiku-5-5": {}},
        "structured_output": ref(number="C-42").model_dump(),
        "usage": {},
        **changes,
    }
    (cli / "answer.json").write_text(json.dumps(out))


def test_identify_runs_the_production_call_on_the_subscription(cli):
    answer(cli)
    client = check.SubscriptionClient("claude-haiku-5-5", "low")
    assert "ANTHROPIC_API_KEY" not in client.env  # so a call can't bill the API
    finder = DocumentFinder([], client=client, model="claude-haiku-5-5")
    case = {"id": "d1", **STORY}
    assert finder.identify(check.item_of(case)) == ref(number="C-42")
    call = json.loads((cli / "call.json").read_text())
    args = call["args"]
    assert args[args.index("--system-prompt") + 1] == IDENTIFY_PROMPT
    assert args[args.index("--model") + 1] == "claude-haiku-5-5"
    assert args[args.index("--effort") + 1] == "low"
    assert json.loads(args[args.index("--json-schema") + 1]) == DocRef.model_json_schema()
    assert args[args.index("--tools") + 1] == ""
    assert json.loads(call["stdin"]) == {
        "source": "bbc-world",
        "published": "2026-12-17",
        "headline": "An example headline",
        "summary": "An example summary.",
    }


def test_an_api_key_sign_in_is_refused(cli):
    (cli / "auth.json").write_text(json.dumps({"authMethod": "api_key"}))
    with pytest.raises(RuntimeError, match="not signed in with a Claude"):
        check.SubscriptionClient("claude-haiku-5-5", "low")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"modelUsage": {"claude-opus-5-5": {}}}, "not served by claude-haiku-5-5"),
        ({"is_error": True, "result": "limit reached"}, "claude -p failed: limit reached"),
        ({"structured_output": None}, "no structured output"),
    ],
)
def test_a_failed_call_is_an_error_not_an_answer(cli, changes, message):
    answer(cli, **changes)
    client = check.SubscriptionClient("claude-haiku-5-5", "low")
    finder = DocumentFinder([], client=client, model="claude-haiku-5-5")
    with pytest.raises(RuntimeError, match=message):
        finder.identify(check.item_of({"id": "d1", **STORY}))


def test_another_version_of_the_finder_runs_with_its_own_prompt_and_answer_format(cli):
    """--prompt-ref: the stories run on documents.py as another commit has it. Here that is
    this checkout's file with a marked prompt and no national_act kind, as on main before
    #84's change."""
    source = (Path(__file__).resolve().parents[1] / "src/nonews/documents.py").read_text()
    assert source.count("You read a news article") == 1
    assert source.count('    "national_act",\n') == 1
    source = source.replace("You read a news article", "EARLIER. You read a news article")
    source = source.replace('    "national_act",\n', "")
    earlier = check.finder_from(source)
    assert earlier.IDENTIFY_PROMPT.startswith("EARLIER. You read")
    assert check.prompt_sha(earlier) != check.prompt_sha(check.documents)
    answer(cli, structured_output=ref(kind="us_bill", issuer="U.S. Congress").model_dump())
    client = check.SubscriptionClient("claude-haiku-5-5", "low")
    finder = earlier.DocumentFinder([], client=client, model="claude-haiku-5-5")
    found = finder.identify(check.item_of({"id": "d1", **STORY}))
    assert found.model_dump() == ref(kind="us_bill", issuer="U.S. Congress").model_dump()
    args = json.loads((cli / "call.json").read_text())["args"]
    assert args[args.index("--system-prompt") + 1] == earlier.IDENTIFY_PROMPT
    kinds = json.loads(args[args.index("--json-schema") + 1])["properties"]["kind"]["enum"]
    assert "us_bill" in kinds
    assert "national_act" not in kinds
    # The checked-out finder is untouched.
    assert not IDENTIFY_PROMPT.startswith("EARLIER")


def test_a_ref_git_does_not_have_stops_the_run():
    with pytest.raises(SystemExit, match="at no-such-ref-zz9"):
        check.finder_at("no-such-ref-zz9")
