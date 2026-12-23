"""A web framework and its server, straight on the network.

The idea: a browser sends text (`GET /hello HTTP/1.1`), you answer with text. The
rest is comfort: find which function handles which address, and pull the variable
parts like `<name>` out of it.
"""
import json
import re
import socket
import threading
from http import HTTPStatus


class App:
    def __init__(self):
        self.routes = []

    def route(self, path, method="GET"):
        pattern = re.compile(re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", path))

        def remember(function):
            self.routes.append((method, pattern, function))
            return function
        return remember

    def handle(self, method, path, body=b""):
        """Returns (status, type, content). No network here, so it is easy to test."""
        status = 404
        for wanted, pattern, function in self.routes:
            if match := pattern.fullmatch(path.split("?")[0]):
                if wanted != method:
                    status = 405
                    continue
                try:
                    extra = [json.loads(body)] if method == "POST" else []
                except ValueError:
                    return 400, "text/plain", b"the body is not JSON"
                try:
                    answer = function(*extra, **match.groupdict())
                except Exception as error:
                    print("error:", repr(error))
                    return 500, "text/plain", b"something broke"
                if isinstance(answer, str):
                    return 200, "text/html; charset=utf-8", answer.encode()
                return 200, "application/json", json.dumps(answer).encode()
        return status, "text/plain", HTTPStatus(status).phrase.encode()

    def talk(self, connection):
        with connection, connection.makefile("rb") as request:
            connection.settimeout(10)
            try:
                method, path, _ = request.readline(8192).decode("latin-1").split()
                headers = {}
                while (line := request.readline(8192).decode("latin-1").strip()):
                    name, _, value = line.partition(":")
                    headers[name.lower()] = value.strip()
                size = min(int(headers.get("content-length", 0)), 1_000_000)
                status, kind, content = self.handle(method, path, request.read(size))
            except (ValueError, OSError):
                return  # not HTTP, or the visitor left
            connection.sendall(
                f"HTTP/1.1 {status} {HTTPStatus(status).phrase}\r\nContent-Type: {kind}\r\n"
                f"Content-Length: {len(content)}\r\nConnection: close\r\n\r\n".encode() + content)

    def listen(self, port=8000):
        server = socket.create_server(("127.0.0.1", port))

        def accept():
            while True:
                try:
                    connection, _ = server.accept()
                except OSError:
                    return  # the server was closed
                threading.Thread(target=self.talk, args=(connection,), daemon=True).start()
        thread = threading.Thread(target=accept, daemon=True)
        thread.start()
        return server, thread


if __name__ == "__main__":
    app = App()

    @app.route("/")
    def home():
        return "<h1>It works</h1><a href='/hello/Ada'>Say hello</a>"

    @app.route("/hello/<name>")
    def hello(name):
        return {"hello": name}

    print("http://127.0.0.1:8000 (Ctrl+C to stop)")
    try:
        app.listen()[1].join()
    except KeyboardInterrupt:
        pass
