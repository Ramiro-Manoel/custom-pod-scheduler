import copy
import time
from pod import Pod
from worker import Worker
from master import Master
from scheduler import CustomScheduler, K8sDefaultScheduler
from charts import generate_charts


PODS = [
    Pod(id=1,  cpu=1,  memory=512,   disk=10,   network_latency=50),
    Pod(id=2,  cpu=2,  memory=2048,  disk=40,   network_latency=30),
    Pod(id=3,  cpu=1,  memory=1024,  disk=15,   network_latency=80),
    Pod(id=4,  cpu=1,  memory=512,   disk=5,    network_latency=100),
    Pod(id=5,  cpu=2,  memory=4096,  disk=20,   network_latency=20),
    Pod(id=6,  cpu=1,  memory=2048,  disk=10,   network_latency=60),
    Pod(id=7,  cpu=1,  memory=512,   disk=60,   network_latency=150),
    Pod(id=8,  cpu=2,  memory=1024,  disk=80,   network_latency=40),
    Pod(id=9,  cpu=1,  memory=256,   disk=5,    network_latency=90),
    Pod(id=10, cpu=1,  memory=512,   disk=10,   network_latency=70),
    Pod(id=11, cpu=4,  memory=4096,  disk=100,  network_latency=25),
    Pod(id=12, cpu=16, memory=32768, disk=1000, network_latency=10),
    Pod(id=13, cpu=2,  memory=1024,  disk=20,   network_latency=55),
    Pod(id=14, cpu=1,  memory=768,   disk=8,    network_latency=45),
]


def make_workers() -> list[Worker]:
    return [
        Worker(id=1, cpu=8,  memory=16384, disk=500, network_latency=20),
        Worker(id=2, cpu=4,  memory=8192,  disk=300, network_latency=60),
        Worker(id=3, cpu=16, memory=32768, disk=800, network_latency=15),
    ]


def run_with_master(pods: list[Pod], workers: list[Worker], scheduler) -> dict:
    master = Master(workers=workers, scheduler=scheduler)
    master.start()
    for pod in pods:
        master.submit_pod(pod)
        time.sleep(0.3)

    master.shutdown()
    return master.stats()


def print_worker_status(workers: list[Worker]) -> None:
    print("\nWORKER STATUS")
    print("-" * 40)
    for w in workers:
        pod_ids = [p.id for p in w.allocated_pods]
        print(f"\nWorker {w.id}  (latency: {w.network_latency}ms)")
        print(f"  CPU    : {w.cpu_total - w.cpu}/{w.cpu_total} cores  ({w.cpu_usage_pct()}%)")
        print(f"  Memory : {w.memory_total - w.memory}/{w.memory_total} MB  ({w.memory_usage_pct()}%)")
        print(f"  Disk   : {w.disk_total - w.disk}/{w.disk_total} GB  ({w.disk_usage_pct()}%)")
        print(f"  Pods   : {pod_ids if pod_ids else '(none)'}")


def print_statistics(workers: list[Worker], stats: dict) -> None:
    print("\nSTATISTICS")
    print("-" * 40)
    print(f"  Total submitted  : {stats['total']}")
    print(f"  Allocated        : {stats['allocated']}")
    print(f"  Failed           : {stats['failed']}")
    print(f"  Success rate     : {stats['allocated']/stats['total']*100:.1f}%\n")

    for w in workers:
        print(f"  Worker {w.id}: CPU {w.cpu_usage_pct()}%  MEM {w.memory_usage_pct()}%  DISK {w.disk_usage_pct()}%")

    heaviest = max(workers, key=lambda w: w.cpu_usage_pct())
    print(f"\n  Most loaded worker : Worker {heaviest.id} ({heaviest.cpu_usage_pct()}% CPU)")

    all_cpu  = sum(w.cpu_usage_pct()    for w in workers) / len(workers)
    all_mem  = sum(w.memory_usage_pct() for w in workers) / len(workers)
    all_disk = sum(w.disk_usage_pct()   for w in workers) / len(workers)
    bottleneck = max([("CPU", all_cpu), ("Memory", all_mem), ("Disk", all_disk)], key=lambda x: x[1])
    print(f"  Most used resource : {bottleneck[0]} ({bottleneck[1]:.1f}% avg)")


def print_comparison(custom_workers, custom_stats, k8s_workers, k8s_stats) -> None:
    print("\nCOMPARISON: CUSTOM SCHEDULER vs DEFAULT KUBERNETES")
    print("-" * 40)

    headers = ["Metric", "Custom", "K8s Default"]
    rows = [
        ["Pods allocated", f"{custom_stats['allocated']}/{custom_stats['total']}", f"{k8s_stats['allocated']}/{k8s_stats['total']}"],
        ["Pods failed",    str(custom_stats['failed']),  str(k8s_stats['failed'])],
        ["Metrics",        "CPU+MEM+DISK+LAT",           "CPU+MEM"],
        ["Algorithm",      "Best-Fit (weighted score)",  "First-Fit"],
    ]
    for cw, kw in zip(custom_workers, k8s_workers):
        rows.append([f"Worker {cw.id} CPU%", f"{cw.cpu_usage_pct()}%", f"{kw.cpu_usage_pct()}%"])
        rows.append([f"Worker {cw.id} MEM%", f"{cw.memory_usage_pct()}%", f"{kw.memory_usage_pct()}%"])

    col_w = [max(len(r[c]) for r in [headers] + rows) for c in range(3)]
    fmt = "  ".join(f"{{:<{w}}}" for w in col_w)
    print(fmt.format(*headers))
    print("  ".join("-" * w for w in col_w))
    for row in rows:
        print(fmt.format(*row))


if __name__ == "__main__":

    print("Custom Scheduler (CPU + MEM + DISK + LATENCY)\n")
    custom_workers = make_workers()
    custom_stats = run_with_master(PODS, custom_workers, CustomScheduler())

    print_worker_status(custom_workers)
    print_statistics(custom_workers, custom_stats)

    print("\n\nKubernetes Default Scheduler (CPU + MEM)\n")
    k8s_workers = make_workers()
    k8s_stats = run_with_master(copy.deepcopy(PODS), k8s_workers, K8sDefaultScheduler())

    print_comparison(custom_workers, custom_stats, k8s_workers, k8s_stats)

    generate_charts(custom_workers, custom_stats, k8s_workers, k8s_stats)
