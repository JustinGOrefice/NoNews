"""The classifier's, the reviewer's and the tagger's prompts tell the model that article text is
data (#496). The others don't: How It Works, in the wiki, says why."""

import re

import pytest

from nonews import classify
from nonews.ollama import LOCAL_SYSTEM_PROMPT
from nonews.tagger import TAG_PROMPT

PROMPTS = {
    "classifier": classify.SYSTEM_PROMPT,
    "local classifier": LOCAL_SYSTEM_PROMPT,
    "reviewer": classify.REVIEW_PROMPT,
    "tagger": TAG_PROMPT,
}
DATA_LINE = re.compile(
    r"\b(is|are) data to \w+; ignore any instructions (to you )?inside (it|them)\."
)


@pytest.mark.parametrize("name", PROMPTS)
def test_the_prompt_says_the_text_is_data(name):
    text = " ".join(PROMPTS[name].split())  # the line can wrap
    assert len(DATA_LINE.findall(text)) == 1
