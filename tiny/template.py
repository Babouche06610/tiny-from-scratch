"""A template engine, like the ones that fill web pages.

The idea: do not fill the template, translate it into a Python function and run
that. `{% for x in items %}` becomes a real `for`, so loops and conditions come
for free. Jinja works the same way.

Only use it with templates you wrote yourself: they can run any Python.
"""
import html
import re

TOKENS = re.compile(r"({{.*?}}|{%.*?%})", re.S)


def compile_template(source):
    lines, depth = ["def render(out, show):"], 1

    def add(line):
        lines.append("    " * depth + line)

    for token in TOKENS.split(source):
        if token.startswith("{{"):
            add(f"out(show({token[2:-2].strip()}))")
        elif token.startswith("{%"):
            code = token[2:-2].strip()
            word = code.split()[0]
            if word in ("for", "if"):
                add(code + ":")
                depth += 1
                add("pass")
            elif word in ("elif", "else"):
                depth -= 1
                add(code + ":")
                depth += 1
                add("pass")
            elif word in ("endfor", "endif"):
                depth -= 1
            else:
                raise SyntaxError(f"unknown tag: {code}")
        elif token:
            add(f"out({token!r})")
    if depth != 1:
        raise SyntaxError("a for or an if is not closed")
    return compile("\n".join(lines), "<template>", "exec")


def escape(value):
    """Text from users must not become HTML, or they can run scripts on your page."""
    return html.escape(str(value))


def render(source, **values):
    pieces = []
    exec(compile_template(source), values)
    values["render"](pieces.append, escape)
    return "".join(pieces)


if __name__ == "__main__":
    print(render("""<h1>{{ title }}</h1>
{% for p in products %}<li>{{ p["name"] }}{% if p["price"] == 0 %} (free!){% endif %}</li>
{% endfor %}""", title="Shop <3", products=[{"name": "Pen", "price": 2}, {"name": "Sticker", "price": 0}]))
