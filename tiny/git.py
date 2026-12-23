"""Git, or at least its heart. The commits it makes are real: `git log` reads them.

The idea: everything is an object stored under the hash of its content. A file is
a "blob". A folder is a "tree", a list of names and hashes. A commit is a tree,
a parent and a message. So two identical files are stored once, and nothing in
the past can change without changing every hash after it.
"""
import hashlib
import pathlib
import sys
import time
import zlib


class Repo:
    def __init__(self, folder="."):
        self.folder = pathlib.Path(folder)
        self.git = self.folder / ".git"

    def init(self):
        (self.git / "objects").mkdir(parents=True, exist_ok=True)
        (self.git / "refs/heads").mkdir(parents=True, exist_ok=True)
        (self.git / "HEAD").write_text("ref: refs/heads/main\n")

    def write(self, kind, data):
        data = f"{kind} {len(data)}\0".encode() + data
        name = hashlib.sha1(data).hexdigest()
        path = self.git / "objects" / name[:2] / name[2:]
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(zlib.compress(data))
        return name

    def read(self, name):
        data = zlib.decompress((self.git / "objects" / name[:2] / name[2:]).read_bytes())
        head, _, content = data.partition(b"\0")
        return head.split()[0].decode(), content

    def write_tree(self, folder):
        entries = []
        for path in folder.iterdir():
            if path.name == ".git":
                continue
            if path.is_dir():
                if any(p.is_file() for p in path.rglob("*")):  # Git ignores empty folders
                    entries.append((path.name + "/", b"40000", path.name, self.write_tree(path)))
            else:
                entries.append((path.name, b"100644", path.name, self.write("blob", path.read_bytes())))
        entries.sort(key=lambda e: e[0].encode())  # folders sort as if they ended with a /
        return self.write("tree", b"".join(
            mode + b" " + name.encode() + b"\0" + bytes.fromhex(hash_) for _, mode, name, hash_ in entries))

    def head(self):
        path = self.git / "refs/heads/main"
        return path.read_text().strip() if path.exists() else None

    def commit(self, message, author="You <you@example.com>", when=None):
        when = f"{int(time.time() if when is None else when)} +0000"
        parent = self.head()
        text = f"tree {self.write_tree(self.folder)}\n"
        text += f"parent {parent}\n" if parent else ""
        text += f"author {author} {when}\ncommitter {author} {when}\n\n{message}\n"
        name = self.write("commit", text.encode())
        (self.git / "refs/heads/main").write_text(name + "\n")
        return name

    def log(self):
        name = self.head()
        while name:
            headers, _, message = self.read(name)[1].decode().partition("\n\n")
            yield name, message.strip()
            fields = dict(line.split(" ", 1) for line in headers.splitlines())
            name = fields.get("parent")


if __name__ == "__main__":
    repo, command = Repo(), sys.argv[1:]
    if command == ["init"]:
        repo.init()
    elif command[:1] == ["commit"] and len(command) == 2:
        print(repo.commit(command[1]))
    elif command == ["log"]:
        for name, message in repo.log():
            print(name[:7], message)
    else:
        print('usage: git.py init | commit "message" | log')
