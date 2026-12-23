<div align="center">

<img src="assets/banner.svg" alt="tiny-from-scratch, by BOX² Studio" width="100%" />

**The tools you use every day, rebuilt in about a hundred lines of Python each.**

</div>

You use Git, databases and `async` all the time. Inside, each one has one clever idea, and thousands of lines around it. Here is only the idea: twelve small programs you can read in one sitting, run, and change.

<!-- list -->

| Read it | Lines | The idea inside |
| :-- | --: | :-- |
| [**Text differences**](tiny/diff.py) | 40 | Find the longest list of lines that did not change |
| [**A template engine**](tiny/template.py) | 62 | Translate the page into a Python function |
| [**A JSON parser**](tiny/json_parser.py) | 99 | One character tells you what comes next |
| [**Regular expressions**](tiny/regex.py) | 111 | Each piece is a function that lists where it could stop |
| [**File compression**](tiny/compression.py) | 65 | Few bits for what is common, more for what is rare |
| [**A crash-proof database**](tiny/database.py) | 89 | Never change the file, only add to the end |
| [**Git**](tiny/git.py) | 86 | Store everything under the hash of its content |
| [**A web framework and server**](tiny/web.py) | 95 | Text comes in, a function answers, text goes out |
| [**async / await**](tiny/event_loop.py) | 96 | Functions that pause, and a list of who wakes up next |
| [**A programming language**](tiny/lisp.py) | 114 | A program is a list of lists |
| [**A neural network**](tiny/neural_net.py) | 87 | Ask each number how to make the error smaller |
| [**A test runner**](tiny/test_runner.py) | 59 | A crash still remembers its variables |

<!-- /list -->

New to this? Start with `diff`, `template` and `json_parser`. The most surprising ones are `git` and `event_loop`.

## Try them

You need Python 3.10 or newer, and nothing else.

```
git clone https://github.com/Babouche06610/tiny-from-scratch
cd tiny-from-scratch
python -m tiny.neural_net
```

Every file does something when you run it this way. `python -m tiny.lisp` opens a small console, and `python -m tiny.web` starts a website.

The commits made by `tiny/git.py` are real ones. Run it in an empty folder, then ask the real Git:

```
python path/to/tiny/git.py init
python path/to/tiny/git.py commit "My first commit"
git log
```

## Do they really work?

**They are tested against the real thing.** The JSON parser must agree with Python's on hundreds of random documents, the regex engine must find the same matches as `re`, and Git itself checks our commits with `git fsck`. The database is cut in the middle of a write, at every possible byte, and must recover each time.

```
python -m unittest
```

They are made to be read, not to run your company. The top of each file says how it works, and the real tools add what is missing here: speed, security, and years of special cases.

## Things to try

- **json_parser**: accept comments, or a comma after the last item.
- **template**: add `{% include "file" %}`.
- **regex**: add `{2,5}`, then make it return the groups.
- **database**: make `set` ten times faster by saving several writes together. What do you lose if the power goes out?
- **git**: add `checkout`, to go back to an old commit.
- **lisp**: write `filter` in Lisp itself, then add `let`.
- **neural_net**: teach it to tell if a point is inside a circle.
- **compression**: compress a photo. Why does it not get smaller?
- **diff**: only show three lines around each change.
- **web**: serve files from a folder, without letting visitors out of it.
- **event_loop**: add a timeout to a task.
- **test_runner**: run only the tests that failed last time.

## Contribute

Want another tool? [Suggest it](https://github.com/Babouche06610/tiny-from-scratch/issues/new). The rules: one file, no library, about 120 lines at most, one clear idea explained at the top, and tests.

If one of them made something click, a star helps the next person find it.

---

**The BOX² Studio team:** Babouche (founder, lead developer) · killian.maro (co-lead developer) · slimecarlate (CMO) · SirMacFrog (designer) · lilayo (administrator)

Made by [BOX² Studio](https://github.com/Babouche06610). Stuck on an error? [errors-explained](https://github.com/Babouche06610/errors-explained) · [Discord](https://discord.gg/krqDb83zG6) · [Support us](https://buymeacoffee.com/box2studio) · MIT license
