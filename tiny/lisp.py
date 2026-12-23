"""A programming language: a small Lisp, with functions, recursion and closures.

The idea: a program is a list of lists. `(+ 1 (* 2 3))` becomes
`["+", 1, ["*", 2, 3]]`, and running it means: work out each item, then call the
first one with the others. A function remembers the variables around it.
"""
import math
import operator
from functools import reduce


class Scope(dict):
    """Variables. When one is not here, look in the scope around."""

    def __init__(self, names=(), values=(), outer=None):
        super().__init__(zip(names, values))
        self.outer = outer

    def find(self, name):
        if name in self:
            return self
        if self.outer is None:
            raise NameError(f"{name} is not defined")
        return self.outer.find(name)


class Text(str):
    """A text in quotes, to tell it from a name."""


def parse(source):
    tokens = []
    for n, piece in enumerate(source.split('"')):  # every other piece is inside quotes
        tokens += [Text(piece)] if n % 2 else piece.replace("(", " ( ").replace(")", " ) ").split()
    program = []
    while tokens:
        program.append(read(tokens))
    return program


def read(tokens):
    if not tokens:
        raise SyntaxError("missing )")
    token = tokens.pop(0)
    if isinstance(token, Text):
        return token
    if token == "(":
        items = []
        while tokens and (isinstance(tokens[0], Text) or tokens[0] != ")"):
            items.append(read(tokens))
        if not tokens:
            raise SyntaxError("missing )")
        tokens.pop(0)
        return items
    if token == ")":
        raise SyntaxError("unexpected )")
    for kind in (int, float):
        try:
            return kind(token)
        except ValueError:
            pass
    return token


def evaluate(x, scope):
    if isinstance(x, Text) or isinstance(x, (int, float)):
        return x
    if isinstance(x, str):
        return scope.find(x)[x]
    word = x[0]
    if word == "if":
        return evaluate(x[2] if evaluate(x[1], scope) else x[3], scope)
    if word == "define":
        scope[x[1]] = evaluate(x[2], scope)
        return None
    if word == "set!":
        scope.find(x[1])[x[1]] = evaluate(x[2], scope)
        return None
    if word == "lambda":
        return lambda *args: run(x[2:], Scope(x[1], args, scope))
    function, *args = [evaluate(item, scope) for item in x]
    return function(*args)


def run(program, scope):
    result = None
    for line in program:
        result = evaluate(line, scope)
    return result


def new_scope():
    many = lambda f: lambda *args: reduce(f, args)
    scope = Scope()
    scope.update({
        "+": many(operator.add), "-": lambda *a: -a[0] if len(a) == 1 else reduce(operator.sub, a),
        "*": many(operator.mul), "/": many(operator.truediv), "%": operator.mod,
        "<": operator.lt, ">": operator.gt, "<=": operator.le, ">=": operator.ge, "=": operator.eq,
        "list": lambda *a: list(a), "first": lambda a: a[0], "rest": lambda a: a[1:], "join": lambda x, a: [x, *a],
        "empty?": lambda a: not a, "map": lambda f, a: [f(i) for i in a], "sqrt": math.sqrt, "print": print,
        "true": True, "false": False,
    })
    return scope


if __name__ == "__main__":
    scope = new_scope()
    while True:
        try:
            print(run(parse(input("lisp> ")), scope))
        except EOFError:
            break
        except Exception as error:
            print("error:", error)
