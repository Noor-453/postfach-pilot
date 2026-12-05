"""Connection to the language model (LLM).

Which model is used is set in .env (NF9), so it can be changed without
touching code: LLM_PROVIDER, LLM_MODEL, OLLAMA_URL, LLM_TIMEOUT.
"""

import os

import httpx


class LLMError(Exception):
    """A problem with the language model, plus the HTTP status the API should send."""

    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class OllamaLLM:
    """Talks to a local model through Ollama's chat API."""

    def __init__(self, model: str, base_url: str, timeout: float) -> None:
        self.model = model
        self.url = f"{base_url.rstrip('/')}/api/chat"
        self.timeout = timeout

    def extract_json(
        self,
        system_prompt: str,
        user_prompt: str,
        images: list[str] | None,
        schema: dict,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> str:
        """Send instructions (and optionally images as Base64). The answer must follow the JSON schema.

        max_tokens limits how long the answer may get (shorter = faster);
        timeout replaces the default from .env for slower tasks.
        """
        wait = timeout or self.timeout
        options: dict = {"temperature": 0, "num_ctx": 8192}
        if max_tokens:
            options["num_predict"] = max_tokens
        user_message: dict = {"role": "user", "content": user_prompt}
        if images:
            user_message["images"] = images

        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, user_message],
            "format": schema,  # Structured output: the model must fill this shape
            "stream": False,
            "options": options,
            # Keep the model loaded for 30 minutes: loading it again takes 30-60 s
            "keep_alive": "30m",
        }

        try:
            response = httpx.post(self.url, json=payload, timeout=wait)
            response.raise_for_status()
        except httpx.ConnectError as exc:
            raise LLMError("The language model is not reachable. Is Ollama running?", 503) from exc
        except httpx.TimeoutException as exc:
            raise LLMError(f"The language model did not answer within {wait:.0f} s.", 504) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMError(
                f"Ollama returned an error ({exc.response.status_code}). Is the model {self.model} installed?",
                502,
            ) from exc

        return response.json()["message"]["content"]


def get_llm() -> OllamaLLM:
    """Return the language model chosen in .env."""
    provider = os.environ.get("LLM_PROVIDER", "ollama")
    model = os.environ.get("LLM_MODEL", "qwen3-vl:8b-instruct")
    timeout = float(os.environ.get("LLM_TIMEOUT", "60"))

    if provider == "ollama":
        base_url = os.environ.get("OLLAMA_URL", "http://host.docker.internal:11434")
        return OllamaLLM(model, base_url, timeout)

    raise LLMError(f"LLM_PROVIDER '{provider}' is not supported yet.", 500)