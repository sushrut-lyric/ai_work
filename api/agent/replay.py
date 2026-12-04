# The one place the model client is made. In replay mode it plays back answers a test has loaded.
import copy
from typing import Any

import anthropic
from anthropic.types import Message

from api import settings


class Scripted:
    """A client shaped like the real one that answers from a list. It never calls the model."""

    def __init__(self) -> None:
        self.script: list[dict[str, Any] | Exception] = []
        self.calls: list[dict[str, Any]] = []
        self.messages = self

    def load(self, answers: list[dict[str, Any] | Exception]) -> None:
        self.script, self.calls = list(answers), []

    def create(self, **arguments: Any) -> Message:
        self.calls.append(copy.deepcopy(arguments))  # the loop goes on adding to its messages
        if not self.script:
            raise AssertionError("The replay script ran out: the loop asked for another answer.")
        answer = self.script.pop(0)
        if isinstance(answer, Exception):
            raise answer
        usage = {"input_tokens": 100, "output_tokens": 50} | answer.get("usage", {})
        shell = {"id": "msg_replay", "type": "message", "role": "assistant", "model": "replay"}
        return Message.model_validate(shell | {"stop_sequence": None} | answer | {"usage": usage})


scripted = Scripted()


def client() -> Any:
    if settings.LLM_MODE == "replay":
        return scripted
    # max_retries 0: an ask has its own 120 s limit and its own repair count.
    return anthropic.Anthropic(
        api_key=settings.ANTHROPIC_API_KEY, timeout=settings.LLM_TIMEOUT_S, max_retries=0
    )
