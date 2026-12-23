"""A key-value database that survives crashes.

The idea: never change the file, only add to the end. Keep in memory where the
last version of each key is, so reading is one jump. Every line carries a
checksum: if the power goes out in the middle of a write, the broken end is
found and cut when you reopen. Real databases (Bitcask, Kafka) are built on this.
"""
import json
import os
import zlib


class Database:
    def __init__(self, path):
        self.path = path
        self.places = {}  # key -> where its line starts
        self.file = open(path, "a+b")
        self._load()

    def _load(self):
        self.file.seek(0)
        good = 0
        for line in self.file:
            entry = self._decode(line)
            if entry is None:
                break  # a write that was cut: nothing after it can be trusted
            self._remember(entry, good)
            good += len(line)
        self.file.truncate(good)

    @staticmethod
    def _encode(entry):
        data = json.dumps(entry).encode()
        return b"%08x %s\n" % (zlib.crc32(data), data)

    @staticmethod
    def _decode(line):
        data = line[9:-1]
        if line.endswith(b"\n") and line[:8] == b"%08x" % zlib.crc32(data):
            return json.loads(data)

    def _remember(self, entry, place):
        if len(entry) == 2:
            self.places[entry[0]] = place
        else:  # only a key: it was deleted
            self.places.pop(entry[0], None)

    def _append(self, entry):
        place = self.file.seek(0, os.SEEK_END)
        self.file.write(self._encode(entry))
        self.file.flush()
        os.fsync(self.file.fileno())  # wait until it is really on the disk
        self._remember(entry, place)

    def set(self, key, value):
        self._append([key, value])

    def get(self, key, default=None):
        if key not in self.places:
            return default
        self.file.seek(self.places[key])
        return self._decode(self.file.readline())[1]

    def delete(self, key):
        if key in self.places:
            self._append([key])

    def compact(self):
        """Old versions pile up. Write only the last ones in a new file, then swap."""
        with open(self.path + ".new", "wb") as new:
            for key in self.places:
                new.write(self._encode([key, self.get(key)]))
            new.flush()
            os.fsync(new.fileno())
        self.close()
        os.replace(self.path + ".new", self.path)  # all or nothing
        self.__init__(self.path)

    def close(self):
        self.file.close()


if __name__ == "__main__":
    import tempfile
    path = os.path.join(tempfile.mkdtemp(), "demo.db")
    db = Database(path)
    db.set("ada", {"level": 7})
    db.close()
    print(Database(path).get("ada"))
