"""Where a real version exists (json, re, git), the tiny one must agree with it."""
import json
import os
import pathlib
import random
import re
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.request

from tiny import (compression, database, diff, event_loop, git, json_parser, lisp, neural_net, regex, template,
                  test_runner, web)


class Json(unittest.TestCase):
    GOOD = ['{}', '[]', ' [1, -2.5, 3e2, 0] ', '"a\\n\\"\\u00e9\\ud83d\\ude00"', '{"a": [true, false, null], "b": {"c": ""}}',
            '"é😀"', '-0', '1E+2', '[[[]]]', '{"a":1,"a":2}']
    BAD = ['', '{', '[1,]', '{"a"}', '{a: 1}', "'a'", '01', '1 2', '"a', '"\\x"', '"\n"', '[1 2]', 'tru', '"\\u12g4"', '-', '{"a":1,}', '+1', '.5', '"\\']

    def test_agrees_with_json(self):
        for text in self.GOOD:
            self.assertEqual(json_parser.parse(text), json.loads(text), text)
        rng = random.Random(1)

        def make(depth):
            kind = rng.randrange(6 if depth else 4)
            return [None, rng.random() * 1e9, rng.randrange(-99, 99), "".join(chr(rng.randrange(1, 0x2FF)) for _ in range(5)),
                    None, None][kind] if kind < 4 else ([make(depth - 1) for _ in range(3)] if kind == 4 else
                                                        {str(i): make(depth - 1) for i in range(3)})
        for _ in range(300):
            value = make(4)
            self.assertEqual(json_parser.parse(json.dumps(value)), value)
            self.assertEqual(json_parser.parse(json.dumps(value, ensure_ascii=False, indent=1)), value)

    def test_refuses_what_json_refuses(self):
        for text in self.BAD:
            self.assertRaises(ValueError, json.loads, text)
            self.assertRaises(ValueError, json_parser.parse, text)


class Regex(unittest.TestCase):
    def test_agrees_with_re(self):
        patterns = ["a", "a*", "a+b", "ab?c", "(ab)+", "a|b|cd", "^a.c$", "[a-c]+", "[^a]b", r"\d+", r"\w+\s\w+", "(a|ab)(c|bcd)",
                    "(a*)*b", "(a|b)*c", r"\.", "x*", "", "a||b", "[-a]+", r"[\d.]+", "(a?)+c", "^$"]
        rng = random.Random(2)
        texts = ["", "abc", "aaab", "a.c 12", "x-y", "abcd", "12.5"] + [
            "".join(rng.choice("abcd1 .-") for _ in range(8)) for _ in range(150)]
        for pattern in patterns:
            for text in texts:
                real = re.search(pattern, text)
                self.assertEqual(regex.search(pattern, text), real and real[0], (pattern, text))

    def test_refuses_mistakes(self):
        for pattern in ["(a", "a)", "*a"]:
            self.assertRaises(ValueError, regex.search, pattern, "a")


class Template(unittest.TestCase):
    def test_fills(self):
        page = "{% for n in items %}{% if n > 1 %}{{ n }}{% elif n == 1 %}one{% else %}-{% endif %},{% endfor %}"
        self.assertEqual(template.render(page, items=[0, 1, 2]), "-,one,2,")
        self.assertEqual(template.render("{{ x }}", x="<script>"), "&lt;script&gt;")
        self.assertEqual(template.render("a 'b' \"c\"\n"), "a 'b' \"c\"\n")

    def test_refuses_mistakes(self):
        self.assertRaises(SyntaxError, template.render, "{% for a in [] %}")
        self.assertRaises(SyntaxError, template.render, "{% wat %}")


class Database(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "a.db")

    def test_remembers(self):
        db = database.Database(self.path)
        for i in range(50):
            db.set("same", i)
        db.set("text", "é\n")
        db.set("gone", 1)
        db.delete("gone")
        db.delete("never there")
        size = os.path.getsize(self.path)
        for _ in range(2):
            db.close()
            db = database.Database(self.path)
            self.assertEqual((db.get("same"), db.get("text"), db.get("gone", "no")), (49, "é\n", "no"))
            db.compact()
        self.assertLess(os.path.getsize(self.path), size / 10)
        db.set("after", 1)
        self.assertEqual((db.get("after"), db.get("same")), (1, 49))
        db.close()

    def test_survives_a_cut_write(self):
        db = database.Database(self.path)
        db.set("safe", 1)
        safe = os.path.getsize(self.path)
        db.set("cut", "x" * 20)
        db.close()
        data = pathlib.Path(self.path).read_bytes()
        for size in range(safe, len(data)):
            pathlib.Path(self.path).write_bytes(data[:size])
            db = database.Database(self.path)
            self.assertEqual((db.get("safe"), db.get("cut")), (1, None))
            db.set("new", 2)
            db.close()
            db = database.Database(self.path)
            self.assertEqual(db.get("new"), 2)
            db.close()


class Git(unittest.TestCase):
    def test_real_git_agrees(self):
        folder = pathlib.Path(tempfile.mkdtemp())
        repo = git.Repo(folder)
        repo.init()
        (folder / "a").mkdir()
        (folder / "empty").mkdir()
        (folder / "a" / "deep.txt").write_text("deep")
        for name in ["a.txt", "a-b", "é.txt"]:  # names that sort in a tricky way
            (folder / name).write_text(name)
        repo.commit("first")
        (folder / "a.txt").write_text("changed")
        last = repo.commit("second")

        def real(*args):
            return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, check=True).stdout
        real("fsck", "--strict")
        self.assertEqual(real("log", "--format=%H %s").splitlines(), [f"{n} {m}" for n, m in repo.log()])
        self.assertEqual(real("show", "HEAD~1:a.txt"), "a.txt")
        self.assertEqual(real("rev-parse", "HEAD").strip(), last)
        real("add", ".")  # what real Git would save for the same files
        self.assertEqual(real("write-tree"), real("rev-parse", "HEAD^{tree}"))


class Lisp(unittest.TestCase):
    def go(self, source):
        return lisp.run(lisp.parse(source), lisp.new_scope())

    def test_programs(self):
        self.assertEqual(self.go("(+ 1 (* 2 3) (- 4))"), 3)
        self.assertEqual(self.go("(define fact (lambda (n) (if (< n 2) 1 (* n (fact (- n 1)))))) (fact 20)"), 2432902008176640000)
        self.assertEqual(self.go("(define new (lambda () (define n 0) (lambda () (set! n (+ n 1)) n)))"
                                 "(define a (new)) (define b (new)) (a) (a) (b) (list (a) (b))"), [3, 2])
        self.assertEqual(self.go('(join "a (b)" (map (lambda (x) (* x x)) (list 1 2 3)))'), ["a (b)", 1, 4, 9])

    def test_mistakes(self):
        self.assertRaises(SyntaxError, self.go, "(+ 1")
        self.assertRaises(SyntaxError, self.go, ")")
        self.assertRaises(NameError, self.go, "(wat)")


class NeuralNet(unittest.TestCase):
    def test_slopes_are_right(self):
        net = neural_net.Network(2, 3, 1)
        out = net([0.5, -0.3])[0]
        out.backward()
        for w in net.weights:
            w.value += 1e-6
            up = net([0.5, -0.3])[0].value
            w.value -= 2e-6
            down = net([0.5, -0.3])[0].value
            w.value += 1e-6
            self.assertAlmostEqual(w.slope, (up - down) / 2e-6, places=5)

    def test_learns_xor(self):
        xor = [((-1, -1), -1), ((-1, 1), 1), ((1, -1), 1), ((1, 1), -1)]
        for seed in range(1, 4):
            net = neural_net.Network(2, 4, 1, seed=seed)
            net.learn(xor)
            for inputs, wanted in xor:
                self.assertGreater(net(inputs)[0].value * wanted, 0.5)


class Compression(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(3)
        for data in [b"", b"a", b"aaaa", b"ab", bytes(range(256)), rng.randbytes(3000), b"\0\0\0\1"]:
            self.assertEqual(compression.decompress(compression.compress(data)), data)
        text = pathlib.Path(compression.__file__).read_bytes()
        packed = compression.compress(text)
        self.assertEqual(compression.decompress(packed), text)
        self.assertLess(len(packed), len(text) * 0.8)


class Diff(unittest.TestCase):
    def test_shows_what_changed(self):
        self.assertEqual(diff.diff("a\nb\nc", "a\nx\nc\nd"), ["  a", "- b", "+ x", "  c", "+ d"])

    def test_rebuilds_the_new_text(self):
        rng = random.Random(4)
        for _ in range(200):
            old, new = ("\n".join(rng.choice("abc") for _ in range(rng.randrange(8))) for _ in range(2))
            lines = diff.diff(old, new)
            self.assertEqual(diff.patch(lines), new)
            self.assertEqual("\n".join(x[2:] for x in lines if x[0] != "+"), old)


class Web(unittest.TestCase):
    def test_over_the_network(self):
        app = web.App()
        app.route("/hello/<name>")(lambda name: {"hello": name})
        app.route("/add", "POST")(lambda body: body["a"] + body["b"])
        app.route("/broken")(lambda: 1 / 0)
        server, _ = app.listen(0)
        base = "http://127.0.0.1:%d" % server.getsockname()[1]

        def ask(path, data=None):
            try:
                with urllib.request.urlopen(base + path, data, timeout=5) as answer:
                    return answer.status, answer.read()
            except urllib.error.HTTPError as error:
                with error:
                    return error.code, error.read()
        self.assertEqual(ask("/hello/Ada?x=1"), (200, b'{"hello": "Ada"}'))
        self.assertEqual(ask("/add", b'{"a": 1, "b": 2}'), (200, b"3"))
        self.assertEqual(ask("/add", b"nope")[0], 400)
        self.assertEqual(ask("/add")[0], 405)
        self.assertEqual(ask("/nothing")[0], 404)
        self.assertEqual(app.handle("GET", "/broken")[0], 500)
        server.close()


class EventLoop(unittest.TestCase):
    def test_order_results_and_errors(self):
        now, said = [0.0], []
        loop = event_loop.Loop(clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))

        def work(name, seconds):
            yield seconds
            said.append(name)
            return name.upper()

        def broken():
            yield 1
            raise ValueError("oops")

        def main():
            slow, fast, bad = loop.start(work("slow", 3)), loop.start(work("fast", 1)), loop.start(broken())
            results = [(yield slow), (yield fast)]
            try:
                yield bad
            except ValueError as error:
                results.append(str(error))
            return results
        self.assertEqual(loop.run(main()), ["SLOW", "FAST", "oops"])
        self.assertEqual((said, now[0]), (["fast", "slow"], 3.0))


class TestRunner(unittest.TestCase):
    def test_finds_and_explains(self):
        folder = pathlib.Path(tempfile.mkdtemp())
        (folder / "test_x.py").write_text("def test_ok():\n    assert True\n\ndef test_bad():\n    total = 3\n    assert total == 4\n")
        said = []
        self.assertEqual(test_runner.run(folder, said.append), 1)
        text = "\n".join(said)
        self.assertIn("line 6: assert total == 4", text)
        self.assertIn("total = 3", text)
        self.assertIn("1 passed, 1 failed", text)


if __name__ == "__main__":
    unittest.main()
