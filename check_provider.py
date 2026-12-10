"""Read-only provider preflight. Prints no credentials or key labels."""
import argparse
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from pulse.provider import load_env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("openrouter", "groq"), default="openrouter")
    args = parser.parse_args()
    load_env(Path(__file__).parent / ".env")
    variable = "GROQ_API_KEY" if args.provider == "groq" else "OPENROUTER_API_KEY"
    key = os.environ.get(variable)
    if not key:
        raise SystemExit(variable + " is missing or empty in .env")
    try:
        if args.provider == "groq":
            req = urllib.request.Request("https://api.groq.com/openai/v1/models", headers={"Authorization": "Bearer " + key, "User-Agent": "pulse-takehome/1.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                models = {m["id"] for m in json.load(response)["data"]}
            model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
            print(json.dumps({"key_valid": True, "model": model, "model_available": model in models,
                              "billing_status": "not exposed by this endpoint; no billing settings changed"}, indent=2))
            return
        req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.load(response)["data"]
        safe = {k: data[k] for k in ("is_free_tier", "free_model_daily_requests") if k in data}
        safe["key_configured"] = True
        safe["model"] = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")
        print(json.dumps(safe, indent=2))
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"{args.provider} HTTP {exc.code}; key not displayed") from None
    except (urllib.error.URLError, TimeoutError):
        raise SystemExit("Cannot reach provider; key not displayed") from None


if __name__ == "__main__":
    main()
