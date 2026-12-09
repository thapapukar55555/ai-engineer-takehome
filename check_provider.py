"""Read-only OpenRouter preflight. Prints no credentials or key labels."""
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from pulse.provider import load_env


def main():
    load_env(Path(__file__).parent / ".env")
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise SystemExit("OPENROUTER_API_KEY is missing or empty in .env")
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.load(response)["data"]
        safe = {k: data[k] for k in ("is_free_tier", "free_model_daily_requests") if k in data}
        safe["key_configured"] = True
        safe["model"] = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")
        print(json.dumps(safe, indent=2))
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"OpenRouter HTTP {exc.code}; key not displayed") from None
    except (urllib.error.URLError, TimeoutError):
        raise SystemExit("Cannot reach OpenRouter; key not displayed") from None


if __name__ == "__main__":
    main()
