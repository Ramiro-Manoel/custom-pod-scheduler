import time
from abc import ABC, abstractmethod
from queue import Queue
from pod import Pod
from worker import Worker

GREEN  = "\033[92m"
RED    = "\033[91m"
RESET  = "\033[0m"


class NoWorkerAvailableException(Exception):
    pass


class Scheduler(ABC):

    def select_worker(self, pod: Pod, workers: list[Worker]) -> Worker:
        raise NotImplementedError

    def _process_pod(self, pod: Pod, workers: list[Worker]) -> bool:
        print(f"  Pod {pod.id:>2} | CPU: {pod.cpu}c  MEM: {pod.memory}MB  DISK: {pod.disk}GB  LAT: {pod.network_latency}ms")
        time.sleep(0.3)

        try:
            target = self.select_worker(pod, workers)
        except NoWorkerAvailableException as e:
            print(f"  -> {RED}[FAILED]{RESET} {e}\n")
            return False

        target.allocate_pod(pod)
        print(f"  -> {GREEN}[OK]{RESET} Worker {target.id}\n")
        return True

    def run(self, pod_queue: "Queue[Pod | None]", workers: list[Worker]) -> dict:
        total = allocated = failed = 0

        while True:
            pod = pod_queue.get()
            if pod is None:
                pod_queue.task_done()
                break

            total += 1
            if self._process_pod(pod, workers):
                allocated += 1
            else:
                failed += 1
            pod_queue.task_done()

        return {"total": total, "allocated": allocated, "failed": failed}


class CustomScheduler(Scheduler):

    def select_worker(self, pod: Pod, workers: list[Worker]) -> Worker:
        best: Worker | None = None
        best_score = -1.0

        for worker in workers:
            if (
                worker.cpu < pod.cpu
                or worker.memory < pod.memory
                or worker.disk < pod.disk
                or worker.network_latency > pod.network_latency
            ):
                continue

            score = worker.availability_score()
            if score > best_score:
                best_score = score
                best = worker

        if best is None:
            raise NoWorkerAvailableException(f"No available worker for Pod {pod.id}.")
        
        return best


class K8sDefaultScheduler(Scheduler):

    def select_worker(self, pod: Pod, workers: list[Worker]) -> Worker:
        for worker in workers:
            if worker.cpu >= pod.cpu and worker.memory >= pod.memory:
                return worker
            
        raise NoWorkerAvailableException(f"No available worker for Pod {pod.id}.")
