"""Try a single customer message without exposing the API key."""
import argparse
import json
from pathlib import Path

from pulse.engine import Engine
from pulse.provider import Client, ProviderError, load_env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--provider", choices=("openrouter", "groq"), default="openrouter")
    args = parser.parse_args()
    root = Path(__file__).parent
    load_env(root / ".env")
    try:
        client = Client(mock=args.mock, provider=args.provider)
        result = Engine(root, client).handle(args.message, [])
    except (ValueError, ProviderError) as exc:
        raise SystemExit(str(exc)) from None
    result.pop("context")
    result["steps"] = client.records()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
