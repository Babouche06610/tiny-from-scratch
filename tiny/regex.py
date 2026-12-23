"""A regular expression engine: . * + ? | ( ) [a-z] [^a-z] \\d \\w \\s ^ $

The idea: each piece of the pattern becomes a function. Give it a position and
it yields every position where it could stop. If the rest fails, we simply ask
for the next one: this is backtracking, and generators do it for us.
"""
import string

CLASSES = {"d": set(string.digits), "w": set(string.ascii_letters + string.digits + "_"), "s": set(" \t\n\r\f\v")}


def search(pattern, text):
    """The first match, or None."""
    node, i = either(pattern, 0)
    if i != len(pattern):
        raise ValueError(f"unexpected {pattern[i]!r} at position {i}")
    for start in range(len(text) + 1):
        for end in node(text, start):
            return text[start:end]
    return None


# Pieces. Each one makes a function (text, position) -> every possible end.

def one(test):
    def match(text, i):
        if i < len(text) and test(text[i]):
            yield i + 1
    return match


def sequence(nodes):
    def match(text, i, n=0):
        if n == len(nodes):
            yield i
        else:
            for end in nodes[n](text, i):
                yield from match(text, end, n + 1)
    return match


def repeat(node, least, most):
    def match(text, i, count=0):
        if count < most:
            for end in node(text, i):
                if end > i or count < least:  # an empty match would repeat forever
                    yield from match(text, end, count + 1)
        if count >= least:  # after trying more: * and + take as much as they can
            yield i
    return match


# Reading the pattern. Each function returns (piece, next position).

def either(p, i):
    choices = []
    while True:
        nodes = []
        while i < len(p) and p[i] not in "|)":
            node, i = atom(p, i)
            if i < len(p) and p[i] in "*+?":
                least, most = {"*": (0, float("inf")), "+": (1, float("inf")), "?": (0, 1)}[p[i]]
                node, i = repeat(node, least, most), i + 1
            nodes.append(node)
        choices.append(sequence(nodes))
        if i == len(p) or p[i] == ")":
            return lambda text, at: (end for c in choices for end in c(text, at)), i
        i += 1


def atom(p, i):
    char = p[i]
    if char == "(":
        node, i = either(p, i + 1)
        if i == len(p):
            raise ValueError("missing )")
        return node, i + 1
    if char == "[":
        return char_set(p, i + 1)
    if char == "^":
        return (lambda text, at: iter([at] if at == 0 else [])), i + 1
    if char == "$":
        return (lambda text, at: iter([at] if at == len(text) else [])), i + 1
    if char == ".":
        return one(lambda c: c != "\n"), i + 1
    if char == "\\":
        allowed = CLASSES.get(p[i + 1], {p[i + 1]})
        return one(lambda c: c in allowed), i + 2
    if char in "*+?":
        raise ValueError(f"nothing to repeat at position {i}")
    return one(lambda c: c == char), i + 1


def char_set(p, i):
    negated = p[i] == "^"
    i, allowed = i + negated, set()
    while p[i] != "]":
        if p[i] == "\\":
            allowed |= CLASSES.get(p[i + 1], {p[i + 1]})
            i += 2
        elif p[i + 1] == "-" and p[i + 2] != "]":
            allowed |= {chr(c) for c in range(ord(p[i]), ord(p[i + 2]) + 1)}
            i += 3
        else:
            allowed.add(p[i])
            i += 1
    return one(lambda c: (c in allowed) != negated), i + 1


if __name__ == "__main__":
    print(search(r"\w+@\w+\.(com|org)", "write to ada@example.org today"))
