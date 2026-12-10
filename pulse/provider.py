"""One explicit HTTP attempt per completion; no SDK retries hidden in accounting."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request


def load_env(path: Path) -> None:
    """Simple KEY=value dotenv loader; never evaluates shell syntax or prints values."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if key.replace("_", "").isalnum():
            os.environ.setdefault(key, value.strip('"').strip("'"))


@dataclass
class Step:
    step: str
    model: str
    provider: str
    request_id: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    latency_s: float = 0.0
    error: str | None = None
    simulated: bool = False
    reasoning_tokens: int | None = None
    rate_limits: dict | None = None


class ProviderError(RuntimeError):
    pass


def duration_seconds(text: str) -> float:
    units = {"ms": 0.001, "s": 1, "m": 60, "h": 3600}
    return sum(float(value) * units[unit] for value, unit in re.findall(r"([0-9.]+)(ms|s|m|h)", text))


class Client:
    def __init__(self, mock: bool = False, model: str | None = None, provider: str = "openrouter"):
        if provider not in {"openrouter", "groq"}:
            raise ValueError("Supported providers are openrouter and groq")
        self.mock = mock
        self.name = "mock" if mock else provider
        self.provider = provider
        self.key_variable = "GROQ_API_KEY" if provider == "groq" else "OPENROUTER_API_KEY"
        self.url = "https://api.groq.com/openai/v1/chat/completions" if provider == "groq" else "https://openrouter.ai/api/v1/chat/completions"
        default_model = "openai/gpt-oss-120b" if provider == "groq" else "nvidia/nemotron-3.5-super-vl:free"
        self.model = "mock" if mock else model or os.environ.get("GROQ_MODEL" if provider == "groq" else "OPENROUTER_MODEL", default_model)
        if not mock and not os.environ.get(self.key_variable):
            raise ValueError(f"Add {self.key_variable} to .env, or use --mock. Never commit the key.")
        # The user requested free inference. A paid model needs an explicit opt-in.
        if not mock and provider == "openrouter" and not self.model.endswith(":free"):
            raise ValueError("Select a fixed model ending in :free. Paid and random routes are disabled.")
        if not mock and provider == "groq" and self.model not in {"openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"}:
            raise ValueError("Select an explicitly supported Groq free-plan text model; automatic routing is disabled")
        self.interval = float(os.environ.get("GROQ_REQUEST_INTERVAL_SECONDS", "2.2")) if provider == "groq" else float(os.environ.get("REQUEST_INTERVAL_SECONDS", "3.2"))
        self.timeout = float(os.environ.get("REQUEST_TIMEOUT_SECONDS", "60"))
        self.last_request = 0.0
        self.steps: list[Step] = []
        self.tokens_remaining: int | None = None
        self.tokens_reset_at = 0.0

    def complete(self, messages: list[dict], step: str, temperature: float = 0.0,
                 response_format: dict | None = None) -> str:
        if self.mock:
            import baseline
            prompt = messages[-1]["content"]
            # These are simulated tokens, never reported as measured API usage.
            self.steps.append(Step(step, "mock", "mock", input_tokens=max(1, len(str(messages)) // 4),
                                   output_tokens=40, cost_usd=0.0, simulated=True))
            if step == "reply":
                return json.dumps({"status": "refused", "reply": "[mock] No model was called.", "evidence": []})
            return baseline._mock_reply(prompt)
        wait = self.interval - (time.perf_counter() - self.last_request)
        # Provider headers are authoritative; the character estimate is only a
        # conservative pacing reservation, never reported as measured token usage.
        reservation = len(json.dumps(messages, ensure_ascii=False)) // 3 + 2048
        if self.provider == "groq" and self.tokens_remaining is not None and self.tokens_remaining < reservation:
            wait = max(wait, self.tokens_reset_at - time.perf_counter())
        if wait > 0:
            time.sleep(wait)
        payload = {"model": self.model, "messages": messages, "temperature": temperature,
                   "max_tokens": 1600, "provider": {"allow_fallbacks": False},
                   "usage": {"include": True}, "reasoning": {"enabled": False}}
        if self.provider == "groq":
            payload = {"model": self.model, "messages": messages, "temperature": temperature,
                       "max_completion_tokens": 2048, "include_reasoning": False,
                       "reasoning_effort": "none" if self.model.startswith("qwen/") else "low"}
        if response_format:
            payload["response_format"] = response_format
            if self.provider == "openrouter":
                payload["provider"]["require_parameters"] = True
        request = urllib.request.Request(self.url,
                                         data=json.dumps(payload).encode("utf-8"),
                                         headers={"Authorization": "Bearer " + os.environ[self.key_variable],
                                                  "User-Agent": "pulse-takehome/1.0",
                                                  "Content-Type": "application/json"})
        attempt = Step(step, self.model, self.provider)
        self.steps.append(attempt)  # Include failed requests; tokens/cost stay unknown.
        self.last_request = time.perf_counter()
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                headers = getattr(response, "headers", {})
                safe_headers = {k: headers[k] for k in ("x-ratelimit-limit-requests", "x-ratelimit-limit-tokens", "x-ratelimit-remaining-requests", "x-ratelimit-remaining-tokens", "x-ratelimit-reset-tokens") if k in headers}
                attempt.rate_limits = safe_headers or None
                if "x-ratelimit-remaining-tokens" in safe_headers:
                    self.tokens_remaining = int(safe_headers["x-ratelimit-remaining-tokens"])
                    self.tokens_reset_at = time.perf_counter() + duration_seconds(safe_headers.get("x-ratelimit-reset-tokens", "60s")) + 1
                data = json.load(response)
            if "error" in data:
                raise ProviderError("Provider returned an error response")
            usage = data.get("usage") or {}
            attempt.input_tokens = usage.get("prompt_tokens")
            attempt.output_tokens = usage.get("completion_tokens")
            attempt.cost_usd = usage.get("cost")
            attempt.reasoning_tokens = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
            attempt.request_id = data.get("id")
            attempt.model = data.get("model", self.model)
            attempt.provider = data.get("provider", self.provider)
            choice = data["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise ProviderError("Incomplete model output: " + str(choice.get("finish_reason")))
            content = choice["message"].get("content")
            if not isinstance(content, str) or not content.strip():
                raise ProviderError("Provider returned no text")
            return content.strip()
        except urllib.error.HTTPError as exc:
            # Do not include the response body/headers; they can contain sensitive data.
            attempt.error = f"HTTP {exc.code}"
            raise ProviderError(f"{self.provider} HTTP {exc.code}; no automatic retry. Saved runs can be resumed.") from None
        except KeyboardInterrupt:
            attempt.error = "Interrupted; usage may be unknown"
            raise
        except ProviderError as exc:
            attempt.error = str(exc)
            raise
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError) as exc:
            attempt.error = type(exc).__name__
            raise ProviderError(self.provider + " request failed (" + type(exc).__name__ + "); no automatic retry.") from None
        finally:
            attempt.latency_s = round(time.perf_counter() - started, 6)

    def records(self, start: int = 0) -> list[dict]:
        return [asdict(step) for step in self.steps[start:]]
