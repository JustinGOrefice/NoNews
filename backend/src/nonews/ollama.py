"""Local editorial filter backed by an Ollama model (default: gpt-oss:20b).

Same policy, same Verdict schema and normalization as the Claude classifier, so the
pipeline and API cannot tell them apart. Useful for free local runs and for comparing
a local model's verdicts with Claude's. Every stored verdict records which model made it.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Literal

import httpx
from pydantic import ValidationError

from .classify import (
    EFFORT,
    SYSTEM_PROMPT,
    ClassifierUnavailable,
    Effort,
    Verdict,
    _normalize,
    _verdict_schema,
    build_user_message,
)
from .fetch import RawArticle
from .sources import Source

log = logging.getLogger(__name__)

# OLLAMA_API_BASE is the same variable aider reads, so one setting serves both tools.
DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "gpt-oss:20b"
# The policy plus one article is about 1.5k tokens; 8K leaves room for reasoning while
# keeping the KV cache small enough that a 20B model stays fully in 16 GB of VRAM.
DEFAULT_NUM_CTX = 8192
# One more try when a reply is not a valid Verdict, telling the model what was wrong.
REPAIR_ATTEMPTS = 1
MAX_REPAIR_PROBLEMS = 5

# gpt-oss takes a reasoning level instead of on/off thinking.
_THINK: dict[Effort, Literal["low", "medium", "high"]] = {
    "low": "low",
    "medium": "medium",
    "high": "high",
    "xhigh": "high",
    "max": "high",
}


# Ollama's schema-constrained decoding (format=<schema>) drops the final answer of
# reasoning models like gpt-oss about a third of the time: the reply has thinking but
# empty content. Plain JSON mode with the schema in the prompt was valid 30/30 times.
LOCAL_SYSTEM_PROMPT = (
    SYSTEM_PROMPT
    + "\n\nReply with only a JSON object that matches this JSON schema:\n"
    + json.dumps(_verdict_schema())
)


class OllamaClassifier:
    """Classifies articles with a model served by a local Ollama."""

    # A single local GPU works through requests one at a time; parallel requests only
    # multiply KV-cache memory and can push the model out of VRAM.
    workers = 1

    def __init__(
        self,
        http: httpx.Client | None = None,
        model: str | None = None,
        base_url: str | None = None,
        num_ctx: int | None = None,
    ) -> None:
        self.model = model or os.environ.get("NONEWS_OLLAMA_MODEL", DEFAULT_MODEL)
        base = base_url or os.environ.get("OLLAMA_API_BASE", DEFAULT_BASE_URL)
        self.num_ctx = num_ctx or int(os.environ.get("NONEWS_OLLAMA_NUM_CTX", DEFAULT_NUM_CTX))
        # Local generation of a reasoning model can take a while on a busy GPU.
        self.http = http or httpx.Client(base_url=base, timeout=httpx.Timeout(300, connect=5))

    def _request(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        return {
            "model": self.model,
            "stream": False,
            "think": _THINK[EFFORT],
            "format": "json",
            "options": {"num_ctx": self.num_ctx, "temperature": 0},
            "messages": messages,
        }

    def classify(self, article: RawArticle, source: Source) -> Verdict | None:
        """Return a Verdict, or None if the output was unusable.

        A reply that is not a valid Verdict gets one more try, with the validation errors
        sent back to the model. Small local models sometimes invent enum values, and not
        every server enforces the schema in `format` (Lemonade's NPU backend ignores it).

        Raises ClassifierUnavailable when Ollama is not running or lacks the model,
        so the run stops instead of burning every article's retry attempts.
        """
        messages = [
            {"role": "system", "content": LOCAL_SYSTEM_PROMPT},
            {"role": "user", "content": build_user_message(article, source)},
        ]
        for attempt in range(1 + REPAIR_ATTEMPTS):
            content = self._chat(messages, article)
            if content is None:
                return None
            try:
                return _normalize(Verdict.model_validate_json(json_object_text(content)))
            except ValidationError as e:
                level = logging.WARNING if attempt == REPAIR_ATTEMPTS else logging.INFO
                log.log(level, "invalid verdict from %s for %s: %s", self.model, article.id, e)
                messages = [
                    *messages,
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": _repair_message(e)},
                ]
        return None

    def _chat(self, messages: list[dict[str, str]], article: RawArticle) -> str | None:
        """One chat call: the reply text, or None if the call failed or was cut off."""
        try:
            response = self.http.post("/api/chat", json=self._request(messages))
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise ClassifierUnavailable(
                f"cannot reach Ollama at {self.http.base_url} (is `ollama serve` running?)"
            ) from e
        except httpx.HTTPError as e:
            log.warning("ollama classify failed for %s: %s", article.id, e)
            return None

        if response.status_code == httpx.codes.NOT_FOUND:
            raise ClassifierUnavailable(
                f"Ollama has no model {self.model!r}; run `ollama pull {self.model}`"
            )
        if response.is_error:
            log.warning(
                "ollama classify failed for %s: %s %s",
                article.id,
                response.status_code,
                response.text[:200],
            )
            return None

        return self._reply_text(response, article)

    def _reply_text(self, response: httpx.Response, article: RawArticle) -> str | None:
        """The reply text of a successful chat response, or None if it has none to use."""
        try:
            body = response.json()
        except ValueError:  # a proxy's HTML error page with status 200, say (#179)
            log.warning("ollama answered %s with non-JSON: %s", article.id, response.text[:200])
            return None
        if not isinstance(body, dict):
            log.warning("ollama answered %s with a %s", article.id, type(body).__name__)
            return None
        if body.get("done_reason") != "stop":
            log.info("ollama classify for %s stopped with %s", article.id, body.get("done_reason"))
            return None
        message = body.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            log.warning("no message content from %s for %s", self.model, article.id)
            return None
        return content


def json_object_text(reply: str) -> str:
    """The JSON object in a reply, without the Markdown fence some local models wrap it in.

    Returns the text from the first "{" to the last "}", or the reply unchanged when it has
    no braces (so validation reports it as not JSON).
    """
    start, end = reply.find("{"), reply.rfind("}")
    return reply[start : end + 1] if 0 <= start < end else reply


def _repair_message(error: ValidationError) -> str:
    """Tell the model which fields were wrong, in pydantic's words (which list valid values)."""
    problems = "\n".join(
        f"- {'.'.join(map(str, err['loc'])) or 'reply'}: {err['msg']}"
        for err in error.errors()[:MAX_REPAIR_PROBLEMS]
    )
    return (
        "Your reply does not match the JSON schema:\n"
        f"{problems}\n"
        "Reply again with only the corrected JSON object."
    )
