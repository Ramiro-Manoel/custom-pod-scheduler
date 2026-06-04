from pod import Pod


class Worker:
    def __init__(self, id, cpu, memory, disk, network_latency):
        self.id = id
        self.cpu_total = cpu
        self.memory_total = memory
        self.disk_total = disk
        self.network_latency = network_latency

        self.cpu = cpu
        self.memory = memory
        self.disk = disk
        self.allocated_pods: list[Pod] = []

    def allocate_pod(self, pod: Pod) -> None:
        self.cpu -= pod.cpu
        self.memory -= pod.memory
        self.disk -= pod.disk
        self.allocated_pods.append(pod)

    def cpu_usage_pct(self) -> float:
        return round((1 - self.cpu / self.cpu_total) * 100, 1)

    def memory_usage_pct(self) -> float:
        return round((1 - self.memory / self.memory_total) * 100, 1)

    def disk_usage_pct(self) -> float:
        return round((1 - self.disk / self.disk_total) * 100, 1)

    def availability_score(self) -> float:
        return (
            (self.cpu / self.cpu_total) * 0.4
            + (self.memory / self.memory_total) * 0.3
            + (self.disk / self.disk_total) * 0.2
            + (1 - self.network_latency / 200) * 0.1
        )
