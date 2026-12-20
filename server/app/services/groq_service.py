import json
import re
import time

import httpx

from app.core.config import settings
from app.prompts.resume_prompt import RESUME_PROMPT


class LLMError(Exception):
    """Raised when the LLM provider returns an error or an unusable response."""


class GroqService:
    """LLM client for any OpenAI-compatible chat API (Groq or xAI; see app/core/config.py)."""

    client = httpx.Client(
        base_url=settings.LLM_BASE_URL,
        headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
        timeout=httpx.Timeout(60.0, connect=10.0),
    )

    MODEL = settings.LLM_MODEL
    EXTRA_PARAMS = settings.llm_extra_params

    MAX_ATTEMPTS = 3
    RETRY_STATUSES = {429, 500, 502, 503, 504}
    MAX_RETRY_WAIT = 30.0
    # Only errors where the request was not (fully) processed are retried; a read
    # timeout means the provider may still be working, so retrying it would just
    # multiply the wait and duplicate the request.
    RETRY_TRANSPORT_ERRORS = (httpx.ConnectError, httpx.ConnectTimeout, httpx.RemoteProtocolError)

    @classmethod
    def _retry_delay(cls, response: httpx.Response, attempt: int) -> float:
        retry_after = response.headers.get("retry-after")
        if retry_after:
            try:
                return min(float(retry_after), cls.MAX_RETRY_WAIT)
            except ValueError:
                pass
        return min(2.0 ** attempt, cls.MAX_RETRY_WAIT)

    @classmethod
    def _post_chat(cls, payload: dict) -> dict:
        for attempt in range(1, cls.MAX_ATTEMPTS + 1):
            try:
                response = cls.client.post("/chat/completions", json=payload)
            except cls.RETRY_TRANSPORT_ERRORS as e:
                if attempt == cls.MAX_ATTEMPTS:
                    raise LLMError(f"LLM request to {settings.LLM_BASE_URL} failed: {e!r}") from e
                time.sleep(min(2.0 ** attempt, cls.MAX_RETRY_WAIT))
                continue
            except httpx.TransportError as e:
                raise LLMError(f"LLM request to {settings.LLM_BASE_URL} failed: {e!r}") from e

            if response.is_success:
                try:
                    return response.json()
                except ValueError as e:
                    raise LLMError(
                        f"LLM provider returned a non-JSON response (check LLM_BASE_URL={settings.LLM_BASE_URL}, "
                        f"url={response.url}): {response.text[:500]}"
                    ) from e

            if response.status_code in cls.RETRY_STATUSES and attempt < cls.MAX_ATTEMPTS:
                time.sleep(cls._retry_delay(response, attempt))
                continue

            raise LLMError(
                f"LLM provider returned HTTP {response.status_code} "
                f"(model={cls.MODEL}, url={response.url}): {response.text[:1000]}"
            )

        raise LLMError("LLM request failed after retries")  # unreachable

    @classmethod
    def generate_json(cls,prompt:str):
        payload = {
            "model": cls.MODEL,
            "temperature": 0,
            "messages": [{"role": "user", "content": prompt}],
            # Reasoning-model params for the configured provider/model, if any
            # (see REASONING_DEFAULTS in app/core/config.py).
            **cls.EXTRA_PARAMS,
        }
        data = cls._post_chat(payload)

        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content")
        if not content:
            raise LLMError(
                f"LLM returned no content (model={cls.MODEL}, "
                f"finish_reason={choice.get('finish_reason')!r}): {json.dumps(data)[:1000]}"
            )

        text = content.strip()

        text =(
            text.replace("```json","")
            .replace("```","")
            .strip()
        )

        try:
            return json.loads(text)
        except json.JSONDecodeError:

            match = re.search(r"\{.*}",text,re.DOTALL)

            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
            raise LLMError(
                f"Invalid JSON returned by LLM:\n\n{text}"
            )


    @classmethod
    def analyze_resume(cls,resume:str):
        prompt = RESUME_PROMPT.format(resume=resume)

        return cls.generate_json(prompt)

