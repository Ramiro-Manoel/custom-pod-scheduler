import threading
from queue import Queue
from pod import Pod
from worker import Worker
from scheduler import Scheduler


class Master:
    def __init__(self, workers: list[Worker], scheduler: Scheduler):
        self.workers = workers
        self._scheduler = scheduler
        self._pod_queue: Queue[Pod | None] = Queue()
        self._scheduler_thread = threading.Thread(target=self._run, daemon=False)
        self._stats: dict = {}

    def _run(self) -> None:
        self._stats = self._scheduler.run(self._pod_queue, self.workers)

    def start(self) -> None:
        self._scheduler_thread.start()

    def submit_pod(self, pod: Pod) -> None:
        self._pod_queue.put(pod)

    def shutdown(self) -> None:
        self._pod_queue.put(None)
        self._scheduler_thread.join()

    def stats(self) -> dict:
        return self._stats
