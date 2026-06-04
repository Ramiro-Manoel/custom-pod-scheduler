import os
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from worker import Worker

CHARTS_DIR = os.path.join(os.path.dirname(__file__), "..", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

BLUE   = "#4C9BE8"
ORANGE = "#E8834C"
GREEN  = "#5DBF7A"
RED    = "#E85C5C"
GRAY   = "#CCCCCC"


def _save(fig: plt.Figure, filename: str) -> None:
    path = os.path.join(CHARTS_DIR, filename)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path}")


def _chart_pod_distribution(custom_workers: list[Worker], k8s_workers: list[Worker]) -> None:
    labels = [f"Worker {w.id}" for w in custom_workers]
    custom_counts = [len(w.allocated_pods) for w in custom_workers]
    k8s_counts    = [len(w.allocated_pods) for w in k8s_workers]

    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    bars_c = ax.bar(x - width / 2, custom_counts, width, label="Custom",      color=BLUE)
    bars_k = ax.bar(x + width / 2, k8s_counts,    width, label="K8s Default", color=ORANGE)

    ax.bar_label(bars_c, padding=3)
    ax.bar_label(bars_k, padding=3)

    ax.set_title("Pod Distribution per Worker", fontsize=13, fontweight="bold")
    ax.set_ylabel("Number of Pods")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.legend()
    ax.set_ylim(0, max(custom_counts + k8s_counts) + 3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    _save(fig, "chart_pod_distribution.png")


def _chart_resource_utilization(custom_workers: list[Worker], k8s_workers: list[Worker]) -> None:
    metrics      = ["CPU", "Memory", "Disk"]
    worker_labels = [f"Worker {w.id}" for w in custom_workers]
    n_workers    = len(custom_workers)
    n_metrics    = len(metrics)

    custom_data = np.array([
        [w.cpu_usage_pct(), w.memory_usage_pct(), w.disk_usage_pct()]
        for w in custom_workers
    ])
    k8s_data = np.array([
        [w.cpu_usage_pct(), w.memory_usage_pct(), w.disk_usage_pct()]
        for w in k8s_workers
    ])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    fig.suptitle("Resource Utilization per Worker (%)", fontsize=13, fontweight="bold")

    x = np.arange(n_workers)
    width = 0.22
    metric_colors = [BLUE, ORANGE, GREEN]

    for ax, data, title in zip(axes, [custom_data, k8s_data], ["Custom Scheduler", "K8s Default"]):
        for i, (metric, color) in enumerate(zip(metrics, metric_colors)):
            offset = (i - 1) * width
            bars = ax.bar(x + offset, data[:, i], width, label=metric, color=color)
            ax.bar_label(bars, fmt="%.0f%%", padding=2, fontsize=7)

        ax.set_title(title, fontsize=11)
        ax.set_xticks(x)
        ax.set_xticklabels(worker_labels)
        ax.set_ylim(0, 120)
        ax.set_ylabel("Usage (%)")
        ax.axhline(100, color=RED, linewidth=0.8, linestyle="--", alpha=0.6, label="100% (full)")
        ax.legend(fontsize=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    plt.tight_layout()
    _save(fig, "chart_resource_utilization.png")


def _chart_scheduler_comparison(custom_workers: list[Worker], k8s_workers: list[Worker]) -> None:
    metrics = ["CPU", "Memory", "Disk"]
    worker_labels = [f"Worker {w.id}" for w in custom_workers]

    custom_avgs = [
        np.mean([w.cpu_usage_pct()    for w in custom_workers]),
        np.mean([w.memory_usage_pct() for w in custom_workers]),
        np.mean([w.disk_usage_pct()   for w in custom_workers]),
    ]
    k8s_avgs = [
        np.mean([w.cpu_usage_pct()    for w in k8s_workers]),
        np.mean([w.memory_usage_pct() for w in k8s_workers]),
        np.mean([w.disk_usage_pct()   for w in k8s_workers]),
    ]

    x = np.arange(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    bars_c = ax.bar(x - width / 2, custom_avgs, width, label="Custom",      color=BLUE)
    bars_k = ax.bar(x + width / 2, k8s_avgs,    width, label="K8s Default", color=ORANGE)

    ax.bar_label(bars_c, fmt="%.1f%%", padding=3)
    ax.bar_label(bars_k, fmt="%.1f%%", padding=3)

    ax.set_title("Average Resource Utilization: Custom vs K8s Default", fontsize=13, fontweight="bold")
    ax.set_ylabel("Average Usage (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0, 110)
    ax.legend()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    _save(fig, "chart_scheduler_comparison.png")


def _chart_allocation_summary(
    custom_workers: list[Worker], custom_stats: dict,
    k8s_workers: list[Worker],    k8s_stats: dict,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))
    fig.suptitle("Allocation Summary", fontsize=13, fontweight="bold")

    for ax, stats, title in zip(
        axes,
        [custom_stats, k8s_stats],
        ["Custom Scheduler", "K8s Default"],
    ):
        sizes  = [stats["allocated"], stats["failed"]]
        colors = [GREEN, RED]
        labels = [
            f"Allocated ({stats['allocated']})",
            f"Failed ({stats['failed']})",
        ]
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            colors=colors,
            autopct="%1.1f%%",
            startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
        )
        for at in autotexts:
            at.set_fontsize(11)
            at.set_fontweight("bold")
        ax.set_title(title, fontsize=11)

    _save(fig, "chart_allocation_summary.png")


def generate_charts(
    custom_workers: list[Worker], custom_stats: dict,
    k8s_workers: list[Worker],    k8s_stats: dict,
) -> None:
    print("\nGenerating charts...")
    _chart_pod_distribution(custom_workers, k8s_workers)
    _chart_resource_utilization(custom_workers, k8s_workers)
    _chart_scheduler_comparison(custom_workers, k8s_workers)
    _chart_allocation_summary(custom_workers, custom_stats, k8s_workers, k8s_stats)
