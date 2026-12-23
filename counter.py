import numpy as np

DIRECTIONS = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}


class LineCounter:
    def __init__(self, p1, p2, in_dir="down", margin=8, min_age=3, confirm=3):
        self.p1 = np.array(p1, dtype=float)
        self.p2 = np.array(p2, dtype=float)
        d = self.p2 - self.p1
        self.length = float(np.linalg.norm(d))
        self.unit = d / self.length
        self.normal = np.array([-self.unit[1], self.unit[0]])
        self.in_sign = 1 if np.dot(self.normal, DIRECTIONS[in_dir]) > 0 else -1
        self.margin = margin
        self.min_age = min_age
        self.confirm = confirm
        self.n_in = 0
        self.n_out = 0
        self.side = {}
        self.pending = {}
        self.events = []

    # cizgiye isaretli uzaklik, isareti hangi tarafta oldugunu soyluyor
    def signed_distance(self, pt):
        v = np.asarray(pt, dtype=float) - self.p1
        return float(self.unit[0] * v[1] - self.unit[1] * v[0])

    def within_segment(self, pt):
        t = float(np.dot(np.asarray(pt, dtype=float) - self.p1, self.unit))
        return -self.margin <= t <= self.length + self.margin

    def update(self, tracks, frame_idx):
        happened = []
        for tid, t in tracks.items():
            d = self.signed_distance(t.centroid)
            if d > self.margin:
                s = 1
            elif d < -self.margin:
                s = -1
            else:
                continue  # cizgiye cok yakin, karar verme

            prev = self.side.get(tid)
            if prev is None:
                self.side[tid] = s
                continue
            if not t.moved:  # daha yol almadi, ilk tarafini unutma ama sayma
                continue
            if prev == s:
                self.pending.pop(tid, None)
                continue

            # taraf degisti ama birkac kare bekle, kutu ziplamis olabilir
            n = self.pending.get(tid, 0) + 1
            if n < self.confirm:
                self.pending[tid] = n
                continue
            self.pending.pop(tid, None)
            self.side[tid] = s

            if t.age < self.min_age or not self.within_segment(t.centroid):
                continue
            kind = "IN" if s == self.in_sign else "OUT"
            if kind == "IN":
                self.n_in += 1
            else:
                self.n_out += 1
            self.events.append((frame_idx, tid, kind))
            happened.append((tid, kind))
        return happened

    def forget_dead(self, alive_ids):
        for tid in list(self.side):
            if tid not in alive_ids:
                del self.side[tid]
                self.pending.pop(tid, None)
