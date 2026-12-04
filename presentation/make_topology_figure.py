"""Draw ER / WS / BA example graphs with the project's own generators (src/stage2v2/networks.py).

Illustration only (N = 100, mean degree 6; the experiment uses N = 200 and 1000).
Node colour marks the degree quartiles that the placement factor uses:
top 25% by degree = "hub" slots, bottom 25% = "periphery" slots.
Needs matplotlib + numpy:  <venv>/bin/python presentation/make_topology_figure.py
"""
import random
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from stage2v2.networks import barabasi_albert, erdos_renyi, watts_strogatz  # noqa: E402

N = 100
HUB, PERI, MID, EDGE = "#E4572E", "#1A9E8F", "#B8C2CC", "#9AA5B1"


def spring(adj, seed, iters=400):
    rng = np.random.default_rng(seed)
    n = len(adj)
    pos = rng.uniform(-1, 1, (n, 2))
    edges = np.array([(i, j) for i in range(n) for j in adj[i] if i < j])
    k = 1.6 / np.sqrt(n)
    t = 0.12
    for _ in range(iters):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.linalg.norm(delta, axis=-1) + 1e-6
        disp = (delta / dist[..., None] * (k * k / dist)[..., None]).sum(1)
        d = pos[edges[:, 0]] - pos[edges[:, 1]]
        l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
        f = d / l * (l * l / k)
        np.add.at(disp, edges[:, 0], -f)
        np.add.at(disp, edges[:, 1], f)
        disp -= pos * 0.05  # weak gravity keeps components together
        ln = np.linalg.norm(disp, axis=1, keepdims=True) + 1e-6
        pos += disp / ln * np.minimum(ln, t)
        t *= 0.99
    return pos


def circle(n):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[np.cos(a), np.sin(a)]


graphs = [
    ("Erdős–Rényi (ER)", "random ties, Poisson degrees",
     erdos_renyi(N, 6, random.Random(11)), "spring"),
    ("Watts–Strogatz (WS)", "ring lattice k = 6, 10% rewired",
     watts_strogatz(N, 6, 0.10, random.Random(12)), "circle"),
    ("Barabási–Albert (BA)", "preferential attachment, m = 3",
     barabasi_albert(N, 3, random.Random(13)), "spring"),
]

fig, axes = plt.subplots(1, 3, figsize=(12, 4.3), dpi=220)
for ax, (title, sub, g, layout) in zip(axes, graphs):
    adj = [set(nb) for nb in g.out_neighbors]
    deg = np.array([len(a) for a in adj])
    pos = circle(N) if layout == "circle" else spring(adj, 3)
    order = np.argsort(-deg, kind="stable")
    hub = set(order[: N // 4])
    peri = set(order[-N // 4:])
    for i in range(N):
        for j in adj[i]:
            if i < j:
                ax.plot(*pos[[i, j]].T, color=EDGE, lw=0.45, alpha=0.55, zorder=1)
    col = [HUB if i in hub else PERI if i in peri else MID for i in range(N)]
    ax.scatter(pos[:, 0], pos[:, 1], s=8 + deg * 5.5, c=col, edgecolors="white", linewidths=0.8, zorder=2)
    ax.set_title(title, fontsize=15, fontweight="bold", color="#1F2933", pad=6)
    ax.text(0.5, -0.04, f"{sub}\nmax degree {deg.max()}", transform=ax.transAxes, ha="center", va="top",
            fontsize=11, color="#52606D")
    ax.set_aspect("equal")
    ax.axis("off")
fig.tight_layout(w_pad=2)
out = ROOT / "presentation" / "figures"
out.mkdir(exist_ok=True)
fig.savefig(out / "topologies.png", transparent=True, bbox_inches="tight")
print("wrote", out / "topologies.png")
