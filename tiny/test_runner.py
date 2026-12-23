"""A test runner, like pytest: `python -m tiny.test_runner my_folder`

The idea: load each file named test_*.py, call each function named test_*, and
see if it crashes. When an `assert` fails, the error still holds the variables of
the function at that moment, so we can show them.
"""
import ast
import importlib.util
import inspect
import pathlib
import sys
import time


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def explain(error):
    """The line that failed, and the value of each variable on it."""
    trace = error.__traceback__
    while trace.tb_next:
        trace = trace.tb_next
    frame, number = trace.tb_frame, trace.tb_lineno
    lines = pathlib.Path(frame.f_code.co_filename).read_text(encoding="utf-8").splitlines()
    line = lines[number - 1].strip()
    out = [f"line {number}: {line}", f"{type(error).__name__}: {error}".rstrip(": ")]
    try:
        names = {n.id for n in ast.walk(ast.parse(line)) if isinstance(n, ast.Name)}
    except SyntaxError:  # an assert on several lines
        names = set()
    known = frame.f_globals | frame.f_locals
    return out + [f"  {n} = {known[n]!r}" for n in sorted(names) if n in known and not callable(known[n])]


def run(folder, show=print):
    passed, failed, start = 0, 0, time.perf_counter()
    for path in sorted(pathlib.Path(folder).rglob("test_*.py")):
        module = load(path)
        for name, test in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith("test_") or test.__module__ != module.__name__:
                continue
            try:
                test()
                passed += 1
            except Exception as error:
                failed += 1
                show(f"FAILED {path.name}::{name}")
                for line in explain(error):
                    show("    " + line)
    show(f"{passed} passed, {failed} failed in {time.perf_counter() - start:.2f}s")
    return failed


if __name__ == "__main__":
    sys.exit(bool(run(sys.argv[1] if len(sys.argv) > 1 else ".")))
