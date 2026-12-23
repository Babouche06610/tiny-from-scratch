"""An event loop, what hides behind `async` and `await`.

The idea: a generator can stop in the middle (`yield`) and continue later. The
loop keeps a list of paused functions, sorted by the time they want to wake up,
and always runs the next one. One thread, many things "at the same time".
"""
import heapq
import time


class Loop:
    def __init__(self, clock=time.monotonic, sleep=time.sleep):
        self.clock, self.sleep = clock, sleep
        self.waiting = []  # (when, order, task)
        self.order = 0  # two tasks at the same time run in the order they came

    def start(self, generator):
        task = Task(generator)
        self.schedule(task, 0)
        return task

    def schedule(self, task, delay):
        self.order += 1
        heapq.heappush(self.waiting, (self.clock() + delay, self.order, task))

    def run(self, generator):
        main = self.start(generator)
        while not main.done:
            if not self.waiting:
                raise RuntimeError("everybody is waiting for somebody else")
            when, _, task = heapq.heappop(self.waiting)
            if when > self.clock():
                self.sleep(when - self.clock())
            self.step(task)
        return main.get()

    def step(self, task):
        try:
            wanted = task.resume()
        except StopIteration as end:
            task.result = end.value
        except Exception as error:
            task.error = error
        else:
            if isinstance(wanted, Task):  # wait for another task
                if wanted.done:
                    task.waits_for = wanted
                    self.schedule(task, 0)
                else:
                    wanted.watchers.append(task)
            else:  # a number: sleep
                self.schedule(task, wanted)
            return
        task.done = True
        for watcher in task.watchers:
            watcher.waits_for = task
            self.schedule(watcher, 0)


class Task:
    def __init__(self, generator):
        self.generator = generator
        self.done, self.result, self.error = False, None, None
        self.waits_for, self.watchers = None, []

    def resume(self):
        other, self.waits_for = self.waits_for, None
        if other is None:
            return next(self.generator)
        if other.error:
            return self.generator.throw(other.error)
        return self.generator.send(other.result)

    def get(self):
        if self.error:
            raise self.error
        return self.result


if __name__ == "__main__":
    loop = Loop()

    def download(name, seconds):
        print("start", name)
        yield seconds
        print("end", name)
        return name

    def main():
        tasks = [loop.start(download("big", 0.3)), loop.start(download("small", 0.1))]
        names = []
        for task in tasks:
            names.append((yield task))
        return names

    print(loop.run(main()))
