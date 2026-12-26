"""CLI and local web server entry points."""
import argparse
from pathlib import Path
import json
from .retrieval import PolicyIndex
from .generation import generate

ROOT = Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(
        prog="policy_assistant", description="Ask questions about fictional HR policies.")
    parser.add_argument("--policies", type=Path, default=ROOT / "policies")
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("ask", help="Retrieve policy passages")
    ask.add_argument("question")
    ask.add_argument("--llm", action="store_true", help="Explicit opt-in to send retrieved text to your configured provider")
    ask.add_argument("--json", action="store_true")
    evaluation = sub.add_parser("evaluate", help="Run a reproducible benchmark")
    evaluation.add_argument("--suite", choices=("questions", "regressions", "challenge", "holdout"), default="questions")
    serve = sub.add_parser("serve", help="Open the offline browser interface")
    serve.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    index = PolicyIndex.from_directory(args.policies)
    if args.command == "ask":
        answer = index.answer(args.question)
        if args.llm:
            answer = generate(answer)
        if args.json:
            print(json.dumps(answer.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(f"Mode: {answer.mode} | Status: {answer.status}")
            if answer.reason:
                print(f"Note: {answer.reason}")
            print(answer.text)
    elif args.command == "evaluate":
        from .evaluation import evaluate
        report = evaluate(index, ROOT / "eval" / (args.suite + ".json"))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        from .web import run
        run(index, args.port)

if __name__ == "__main__":
    main()
