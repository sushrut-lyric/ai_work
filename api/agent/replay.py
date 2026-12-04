# The one place the model client is made. Replay mode joins here in M5.
import anthropic

from api import settings


def client() -> anthropic.Anthropic:
    # max_retries 0: an ask has its own 120 s limit and its own repair count.
    return anthropic.Anthropic(
        api_key=settings.ANTHROPIC_API_KEY, timeout=settings.LLM_TIMEOUT_S, max_retries=0
    )
