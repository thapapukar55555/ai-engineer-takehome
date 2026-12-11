"""Try single messages or an interactive terminal chat without exposing the key."""
import argparse
import json
from pathlib import Path
import sys

from pulse.engine import Engine
from pulse.provider import Client, ProviderError, load_env


def show(result, steps, mock, as_json):
    if as_json:
        public = {k: v for k, v in result.items() if k != "context"}
        print(json.dumps({**public, "mode": "mock" if mock else "live", "steps": steps}, ensure_ascii=False, indent=2))
        return
    print("\nBot: " + result["reply"])
    fields = {k: v for k, v in result["lead_fields"].items() if v is not None}
    print("Details from this message: " + (", ".join(f"{k}={v}" for k, v in fields.items()) or "none"))
    sources = list(dict.fromkeys(e["doc_id"] for e in result.get("evidence", [])))
    print("Sources: " + (", ".join(sources) or "none cited"))
    qualifier = " (simulated)" if mock and steps else " (local answer)" if not steps else ""
    print(f"API calls: {len(steps)}{qualifier}")
    if result.get("validation_error"):
        print("Answer withheld by validation: " + result["validation_error"])
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", nargs="?")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--provider", choices=("openrouter", "groq"), default="openrouter")
    parser.add_argument("--interactive", action="store_true", help="Type multiple messages; enter /exit to stop")
    parser.add_argument("--json", action="store_true", help="Show the full diagnostic JSON instead of the readable reply")
    args = parser.parse_args()
    root = Path(__file__).parent
    load_env(root / ".env")
    try:
        client = Client(mock=args.mock, provider=args.provider)
        engine = Engine(root, client)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    interactive = args.interactive or args.message is None
    if not args.json:
        print("OFFLINE/MOCK: AI-route replies are placeholders; local calculations still run." if args.mock else f"LIVE: {args.provider} / {client.model}")
        if interactive:
            print("Type a question or your details. Enter /exit to stop. No local chat transcript is saved.")
    history, pending = [], args.message
    try:
        while True:
            if pending is not None:
                message, pending = pending.strip(), None
            elif interactive:
                message = input("You: ").strip()
            else:
                break
            if message.casefold() in {"/exit", "/quit", "exit", "quit"}:
                break
            if not message:
                if interactive:
                    continue
                break
            before = len(client.steps)
            try:
                result = engine.handle(message, history)
            except ProviderError as exc:
                print("Request stopped: " + str(exc), file=sys.stderr)
                return 2
            show(result, client.records(before), args.mock, args.json)
            history = (history + [{"role": "customer", "text": message}, {"role": "bot", "text": result["reply"]}])[-8:]
            if not interactive:
                break
    except (EOFError, KeyboardInterrupt):
        if not args.json:
            print("\nChat ended.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
