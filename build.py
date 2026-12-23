#!/usr/bin/env python3
"""Writes the table of README.md. With --check, fails if it is out of date (used by CI)."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
IDEAS = {
    "diff": ("Text differences", "Find the longest list of lines that did not change"),
    "template": ("A template engine", "Translate the page into a Python function"),
    "json_parser": ("A JSON parser", "One character tells you what comes next"),
    "regex": ("Regular expressions", "Each piece is a function that lists where it could stop"),
    "compression": ("File compression", "Few bits for what is common, more for what is rare"),
    "database": ("A crash-proof database", "Never change the file, only add to the end"),
    "git": ("Git", "Store everything under the hash of its content"),
    "web": ("A web framework and server", "Text comes in, a function answers, text goes out"),
    "event_loop": ("async / await", "Functions that pause, and a list of who wakes up next"),
    "lisp": ("A programming language", "A program is a list of lists"),
    "neural_net": ("A neural network", "Ask each number how to make the error smaller"),
    "test_runner": ("A test runner", "A crash still remembers its variables"),
}
files = {p.stem: p for p in (ROOT / "tiny").glob("*.py") if p.stem != "__init__"}
assert set(files) == set(IDEAS), "a tool is missing from IDEAS"
rows = ["", "| Read it | Lines | The idea inside |", "| :-- | --: | :-- |"]
for name, (title, idea) in IDEAS.items():
    lines = len(files[name].read_text(encoding="utf-8").splitlines())
    assert lines <= 120, f"{name} has {lines} lines: too long to be tiny"
    rows.append(f"| [**{title}**](tiny/{name}.py) | {lines} | {idea} |")
target = ROOT / "README.md"
old = target.read_text(encoding="utf-8")
new = re.sub(r"(<!-- list -->\n).*?(<!-- /list -->)", lambda m: m[1] + "\n".join(rows) + "\n\n" + m[2], old, flags=re.S)
if "--check" not in sys.argv:
    target.write_text(new, encoding="utf-8")
elif new != old:
    sys.exit("README.md is out of date. Run python3 build.py")
print(len(IDEAS), "tools")
