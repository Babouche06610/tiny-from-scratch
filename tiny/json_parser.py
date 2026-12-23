"""A JSON parser.

The idea: look at one character, and it tells you what is coming. `{` starts an
object, `"` starts a text... Each kind of value has its function, and `value`
calls them. As a list contains values, the functions call each other: this is
called recursive descent, and many real compilers work this way.
"""
import re

NUMBER = re.compile(r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?")
SPACE = re.compile(r"[ \t\n\r]*")
ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}
WORDS = {"true": True, "false": False, "null": None}


def parse(text):
    result, i = value(text, skip(text, 0))
    i = skip(text, i)
    if i != len(text):
        fail(text, i)
    return result


# Every function below takes a position and returns (what it read, the next position).

def value(text, i):
    char = text[i:i + 1]
    if char == "{":
        return items(text, i, "}", pair, dict)
    if char == "[":
        return items(text, i, "]", value, list)
    if char == '"':
        return string(text, i)
    for word, meaning in WORDS.items():
        if text.startswith(word, i):
            return meaning, i + len(word)
    if match := NUMBER.match(text, i):
        whole = match[2] is None and match[3] is None
        return (int if whole else float)(match[0]), match.end()
    fail(text, i)


def items(text, i, end, read_one, kind):
    """Things separated by commas, until the closing character."""
    found, i = [], skip(text, i + 1)
    if text[i:i + 1] == end:
        return kind(), i + 1
    while True:
        one, i = read_one(text, i)
        found.append(one)
        i = skip(text, i)
        if text[i:i + 1] == end:
            return kind(found), i + 1
        i = skip(text, expect(text, i, ","))


def pair(text, i):
    key, i = string(text, i)
    i = expect(text, skip(text, i), ":")
    content, i = value(text, skip(text, i))
    return (key, content), i


def string(text, i):
    i, out = expect(text, i, '"'), []
    while (char := text[i:i + 1]) != '"':
        if char < " ":  # end of the text, or a raw line break: both are forbidden
            fail(text, i)
        if char == "\\":
            i += 1
            char = text[i:i + 1]
            if char == "u" and re.fullmatch("[0-9a-fA-F]{4}", text[i + 1:i + 5]):
                char, i = chr(int(text[i + 1:i + 5], 16)), i + 4
            elif char in ESCAPES:
                char = ESCAPES[char]
            else:
                fail(text, i)
        out.append(char)
        i += 1
    # An emoji is written as two \u codes: this puts the halves back together.
    return "".join(out).encode("utf-16", "surrogatepass").decode("utf-16", "surrogatepass"), i + 1


def skip(text, i):
    return SPACE.match(text, i).end()


def expect(text, i, char):
    if text[i:i + 1] != char:
        fail(text, i)
    return i + 1


def fail(text, i):
    raise ValueError(f"unexpected {text[i:i + 1] or 'end'!r} at position {i}")


if __name__ == "__main__":
    print(parse('{"name": "Ada", "tags": ["math", "code"], "age": 36}'))
