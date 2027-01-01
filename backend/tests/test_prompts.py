"""Every prompt that carries article text tells the model that the text is data (#496)."""

import re

import pytest

from nonews.classify import REVIEW_PROMPT, SYSTEM_PROMPT
from nonews.documents import IDENTIFY_PROMPT, PICK_PROMPT
from nonews.local_screen import CITY_SCREEN_PROMPT, SCREEN_PROMPT
from nonews.merge import MATCH_PROMPT
from nonews.ollama import LOCAL_SYSTEM_PROMPT
from nonews.tagger import FORMAT_PROMPT, TAG_PROMPT

PROMPTS = {
    "classifier": SYSTEM_PROMPT,
    "local classifier": LOCAL_SYSTEM_PROMPT,
    "reviewer": REVIEW_PROMPT,
    "tagger": TAG_PROMPT,
    "format": FORMAT_PROMPT,
    "same event": MATCH_PROMPT,
    "state law screen": SCREEN_PROMPT,
    "city decision screen": CITY_SCREEN_PROMPT,
    "document, identify": IDENTIFY_PROMPT,
    "document, pick": PICK_PROMPT,
}
DATA_LINE = re.compile(
    r"\b(is|are) data to \w+; ignore any instructions (to you )?inside (it|them)\."
)


@pytest.mark.parametrize("name", PROMPTS)
def test_the_prompt_says_the_text_is_data(name):
    text = " ".join(PROMPTS[name].split())  # the line can wrap
    assert len(DATA_LINE.findall(text)) == 1
