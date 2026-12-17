"""What a new Act does, read from its own text (act_texts.py, #288). The markup is trimmed from
parl.ca's and Australia's Federal Register's real answers of 2026-12-17."""

import io
import zipfile
from datetime import UTC, datetime

import httpx
import pytest

from nonews import act_texts
from nonews.act_texts import (
    CUT_NOTE,
    ActTexts,
    NotPublishedError,
    UnreadableTextError,
    australian_summary,
    canadian_summary,
)
from nonews.fetch import RawArticle

BILL = """<ul>ENGLISH<li><a href="#ID0EBBBA">SUMMARY</a></li>SUMMARY<li>1 Short Title</li></ul>
<h2 id="ID0EBBBA" ext:n="en-28" style="text-align: left;">SUMMARY</h2>
<div lang="en-ca"><p ext:n="en-30" class="justified-para ">This enactment amends the
<span style="font-style: italic;">Criminal Code</span> to, among other things,</p>
<div><p ext:n="en-34"><span lang="en-ca">(a)<span> </span></span>create an offence; and</p></div>
<div><p ext:n="en-37"><span>(b)<span> </span></span>raise the limit to $1.\u200d25&nbsp;million.</p>
</div></div><table><tr><td><div>Available on the House of Commons website at the following
address:</div></td></tr></table><p>3-4 Charles III</p><h2>CHAPTER 15</h2><p>His Majesty enacts</p>
"""
SUMMARY = (
    "This enactment amends the Criminal Code to, among other things, (a) create an offence; and "
    "(b) raise the limit to $1.25 million."
)
UNCHANGED = [{"NumberCode": "C-9", "BillStages": {"InterChamberMessages": []}}]
AMENDED = [{"BillStages": {"InterChamberMessages": [{"EventNameEn": "Message sent to the House"}]}}]


def act(source_id, url):
    when = datetime(2026, 12, 2, tzinfo=UTC)
    return RawArticle("x", source_id, url, "An Act", "Received Royal Assent.", when)


CANADIAN = act("ca-parliament", "https://www.parl.ca/legisinfo/en/bill/45-1/c-9")
AUSTRALIAN = act("au-legislation", "https://www.legislation.gov.au/C2026A00119/asmade")


def texts(answers):
    """ActTexts whose service answers by the last part of the path, and what was asked."""
    asked = []

    def handler(request):
        asked.append(str(request.url))
        answer = answers.get(request.url.path.rsplit("/", 1)[-1])
        if answer is None:  # parl.ca's answer for a version it doesn't have
            return httpx.Response(302, headers={"location": "/ErrorPage/Default.aspx"})
        if isinstance(answer, int):
            return httpx.Response(answer)
        if isinstance(answer, bytes):
            return httpx.Response(200, content=answer)
        if isinstance(answer, str):
            return httpx.Response(200, text=answer)
        return httpx.Response(200, json=answer)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return ActTexts(client, sleep=lambda _: None), asked


def test_a_canadian_act_s_summary_comes_from_its_royal_assent_text():
    reader, asked = texts({"royal-assent": BILL})
    assert reader.summary(CANADIAN) == SUMMARY  # and nothing of the Act after it
    assert asked == ["https://www.parl.ca/DocumentViewer/en/45-1/bill/C-9/royal-assent"]


def test_before_that_text_is_online_the_passed_one_serves_if_nothing_changed_since():
    reader, asked = texts({"json": UNCHANGED, "third-reading": BILL})
    assert reader.summary(CANADIAN) == SUMMARY
    assert [url.rsplit("/", 1)[-1] for url in asked] == ["royal-assent", "json", "third-reading"]


@pytest.mark.parametrize(
    "answers",
    [
        {"json": AMENDED, "third-reading": BILL},  # the other chamber sent amendments back
        {"json": [{"BillStages": {}}], "third-reading": BILL},  # the record doesn't say
        {"json": [], "third-reading": BILL},
        {"json": UNCHANGED},  # no passed text either
    ],
)
def test_a_summary_that_may_be_out_of_date_is_never_used(answers):
    reader, _ = texts(answers)
    with pytest.raises(NotPublishedError):
        reader.summary(CANADIAN)


@pytest.mark.parametrize(
    "page",
    [
        "<html>Down for maintenance</html>",
        BILL.replace("Available on the House", "Elsewhere on the House"),  # where does it end?
        BILL.replace("<p ", "<span ").replace("</p>", "</span>"),
    ],
)
def test_a_changed_canadian_page_is_unreadable(page):
    with pytest.raises(UnreadableTextError):
        canadian_summary(page)


def test_a_very_long_summary_is_cut_after_a_whole_part_and_says_so(monkeypatch):
    monkeypatch.setattr(act_texts, "MAX_SUMMARY", 100)
    assert canadian_summary(BILL) == (
        "This enactment amends the Criminal Code to, among other things, (a) create an offence; "
        f"and {CUT_NOTE}"
    )


def epub(*paragraphs):
    """A register EPUB with these (class, text) paragraphs."""
    body = "".join(f'<p class="{k}" style="x"><span>{t}</span></p>' for k, t in paragraphs)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("OEBPS/document_1/styles.css", "p {}")
        z.writestr("OEBPS/document_1/document_1.html", f"<html><body>{body}</body></html>")
    return out.getvalue()


OUTLINE = [
    ("ActHead5", "4<span>&#xa0; </span>Simplified outline of this Act"),
    ("SOText", "This Act regulates exporters of liquefied natural gas by:"),
    ("SOPara", "<span>(a)</span><span>&#xa0;</span>requiring a licence."),
]


def test_a_new_australian_act_gives_its_long_title_and_outline():
    title = "An Act to make arrangements in relation to gas, and for related purposes"
    reader, asked = texts(
        {
            "documents(titleid='C2026A00119',start=2026-12-02,retrospectivestart=2026-12-02,"
            "rectificationversionnumber=0,type='Primary',uniqueTypeNumber=0,volumeNumber=0,"
            "format='Epub')": epub(
                ("LongT", title), *OUTLINE, ("ActHead5", "5 Crown"), ("SOText", "Not this")
            )
        }
    )
    assert reader.summary(AUSTRALIAN) == (
        "An Act to make arrangements in relation to gas. Outline: This Act regulates exporters of "
        "liquefied natural gas by: (a) requiring a licence."
    )
    assert len(asked) == 1


def test_an_amending_australian_act_gives_what_its_schedules_are_about():
    text = epub(
        ("LongT", "An Act to amend the law relating to online safety, and for related purposes"),
        ("TOC6", "Schedule 1\u2014From the contents page"),
        ("ActHead6", "Schedule 1\u2014Amendments"),
        ("ActHead7", "Part 1\u2014Increased penalties"),
        ("ActHead7", "Part 2\u2014Application and transitional provisions"),
        ("ActHead6", "Schedule 2\u2014Digital duty of care"),
        ("ActHead7", "Part 1\u2014Amendment of the Online Safety Act 2021"),
        *OUTLINE,  # the new outline of the Act it amends: says nothing about this one
        ("ActHead6", "Schedule 3\u2014Digital duty of care"),
    )
    assert australian_summary(text) == (
        "An Act to amend the law relating to online safety. "
        "Its schedules: Increased penalties; Digital duty of care."
    )


@pytest.mark.parametrize(
    ("title", "summary"),
    [
        ("An Act to amend the National Health Act 1953, and for related purposes", ""),
        ("An Act to amend the Wine Australia Act 2013 and other legislation", ""),
        ("An Act to amend the law relating to defence, and for other purposes", ""),
        (
            "An Act to amend the law relating to child support, including to reduce abuse",
            "An Act to amend the law relating to child support, including to reduce abuse.",
        ),
        (
            "An Act to establish a Trade Advisory Group",
            "An Act to establish a Trade Advisory Group.",
        ),
    ],
)
def test_a_long_title_alone_counts_only_when_it_says_something(title, summary):
    schedule = ("ActHead6", "Schedule 1\u2014Amendments")
    assert australian_summary(epub(("LongT", title), schedule)) == summary


def test_an_australian_text_of_another_shape_is_unreadable(monkeypatch):
    with pytest.raises(UnreadableTextError, match="no EPUB"):
        australian_summary(b"%PDF-1.7")
    with pytest.raises(UnreadableTextError, match="no long title"):
        australian_summary(epub(("ShortT", "Gas Act 2026")))
    monkeypatch.setattr(act_texts, "MAX_EPUB", 10)
    with pytest.raises(UnreadableTextError, match="too large"):
        australian_summary(epub(("LongT", "An Act to tax gas")))


def test_a_missing_text_waits_and_a_failing_service_raises():
    missing = ActTexts(
        httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(404))),
        sleep=lambda _: None,
    )
    with pytest.raises(NotPublishedError):
        missing.summary(AUSTRALIAN)
    with pytest.raises(httpx.HTTPStatusError):  # the bill's own record must be there
        missing.summary(CANADIAN)
    reader, asked = texts({"royal-assent": 403})
    with pytest.raises(httpx.HTTPStatusError):
        reader.summary(CANADIAN)
    assert len(asked) == 1  # a refusal isn't asked around
    reader, _ = texts({"json": "<html>"})
    with pytest.raises(UnreadableTextError, match="no JSON"):
        reader.summary(CANADIAN)


def test_other_pages_are_unreadable_and_other_countries_need_no_text():
    reader, asked = texts({})
    for source_id in ("ca-parliament", "au-legislation"):
        with pytest.raises(UnreadableTextError):
            reader.summary(act(source_id, "https://example.org/act"))
    for source_id in ("ie-oireachtas", "gb-legislation"):
        assert reader.summary(act(source_id, "https://example.org/act")) == ""
    assert asked == []


def test_requests_are_spaced():
    waits = []
    client = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(200, text=BILL)))
    ActTexts(client, sleep=waits.append).summary(CANADIAN)
    assert waits == [act_texts.GAP_S]
