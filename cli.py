"""Check a prompt from the command line:  python cli.py "your prompt" [--negative "..."] [--cfg 1.0]"""
import argparse
import sys

from lint import lint, report

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Wan Prompt Lint")
    ap.add_argument("positive")
    ap.add_argument("--negative", default="")
    ap.add_argument("--cfg", type=float, default=None)
    a = ap.parse_args()
    found = lint(a.positive, a.negative, a.cfg)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(found))
    sys.exit(1 if any(f.level == "warn" for f in found) else 0)
