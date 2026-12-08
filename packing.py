"""Penataan orang di dalam area lift (tanpa tumpang tindih)."""
import random


def pack(items, W, H, tries=220):
    """Place every person's bounding box (shoulder width x depth, 90-degree turns allowed) in the W x H
    floor with no overlap. Randomised bottom-left 'extreme point' heuristic with many restarts, so each
    call yields a fresh random arrangement. Returns None if they cannot all fit."""
    n = len(items)
    if n == 0:
        return []
    eps = 1e-9
    for _ in range(tries):
        order = sorted(range(n), key=lambda i: -(items[i].w * items[i].d * random.uniform(0.75, 1.35)))
        mx, my, tr = random.random() < .5, random.random() < .5, random.random() < .5
        placed, res = [], [None] * n
        cands = [(0.0, 0.0)]
        ok = True
        for i in order:
            it = items[i]
            opts = (0, 1) if random.random() < .5 else (1, 0)
            cands.sort(key=(lambda c: (c[0], c[1])) if tr else (lambda c: (c[1], c[0])))
            best = None
            for cx, cy in cands:
                for o in opts:
                    ex, ey = (it.d, it.w) if o else (it.w, it.d)
                    if cx + ex > W + eps or cy + ey > H + eps:
                        continue
                    if any(cx < r[0] + r[2] - eps and cx + ex > r[0] + eps and
                           cy < r[1] + r[3] - eps and cy + ey > r[1] + eps for r in placed):
                        continue
                    best = (cx, cy, ex, ey, o)
                    break
                if best:
                    break
            if not best:
                ok = False
                break
            placed.append(best)
            res[i] = best
            x, y, ex, ey, _o = best
            cands += [(x + ex, y), (x, y + ey), (x + ex, 0.0), (0.0, y + ey)]
        if ok:
            out = []
            for x, y, ex, ey, o in res:
                if mx:
                    x = W - x - ex
                if my:
                    y = H - y - ey
                rot = random.choice((1, 3)) if o else random.choice((0, 2))
                out.append((x, y, ex, ey, rot))
            return out
    return None
