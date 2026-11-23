"""Skin-weight repairs shared by the actors (numpy)."""
import numpy as np


def graph(P, I):
    """Welded vertex groups and the undirected edge list between them."""
    _, g = np.unique(np.asarray(P).round(5), axis=0, return_inverse=True)
    g = g.ravel()
    e = g[np.asarray(I).reshape(-1, 3)]
    a = np.concatenate([e[:, 0], e[:, 1], e[:, 2]])
    b = np.concatenate([e[:, 1], e[:, 2], e[:, 0]])
    keep = a != b
    return g, np.concatenate([a[keep], b[keep]]), np.concatenate([b[keep], a[keep]])


def relax_seams(P, I, W, names, pair, rings=2, iters=10, strength=.55):
    """Where neighbouring vertices are owned by bones that do not bend together (left and right legs at the groin, a
    leg and the spine at the chest), the skin tears in a stride. Mark those seams, widen by `rings`, and smooth the
    weights there. `pair(a, b)` says whether two bone names make such a seam. Returns new weights and the count."""
    g, a, b = graph(P, I)
    n = g.max() + 1
    w = np.zeros((n, W.shape[1]), np.float32)
    np.add.at(w, g, W)
    w /= np.maximum(np.bincount(g, minlength=n), 1)[:, None]
    dom = w.argmax(1)
    cache = {}
    bad = np.array([cache.setdefault((x, y), pair(names[x], names[y])) if x != y else False for x, y in zip(dom[a], dom[b])])
    mark = np.zeros(n, bool)
    mark[a[bad]] = True
    for _ in range(rings):
        grow = mark.copy()
        grow[b[mark[a]]] = True
        mark = grow
    count = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    k = (mark * strength).astype(np.float32)[:, None]
    for _ in range(iters):
        s = np.zeros_like(w)
        np.add.at(s, a, w[b])
        w += (s / count - w) * k
    w /= w.sum(1, keepdims=True) + 1e-12
    out = W.copy()
    hit = mark[g]
    out[hit] = w[g[hit]]
    return out, int(mark.sum())


def side_pair(x, y):
    """Left against right of the same limb (groin, sternum, the back of the neck)."""
    for s, o in (('Left', 'Right'), ('Right', 'Left')):
        if x.startswith(s) and y.startswith(o):
            return True
    return False


def relax_zone(P, I, W, zone, iters=8, strength=.5):
    """Smooths weights inside a region given per vertex (0..1), e.g. a bag on the hip that hangs between three bones."""
    g, a, b = graph(P, I)
    n = g.max() + 1
    w = np.zeros((n, W.shape[1]), np.float32)
    np.add.at(w, g, W)
    w /= np.maximum(np.bincount(g, minlength=n), 1)[:, None]
    k = np.zeros(n, np.float32)
    np.maximum.at(k, g, np.asarray(zone, np.float32))
    count = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    for _ in range(iters):
        s = np.zeros_like(w)
        np.add.at(s, a, w[b])
        w += (s / count - w) * (k * strength)[:, None]
    w /= w.sum(1, keepdims=True) + 1e-12
    out = W.copy()
    hit = np.asarray(zone) > 0
    out[hit] = w[g[hit]]
    return out
