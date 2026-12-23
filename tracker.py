from collections import deque
import numpy as np


def center(box):
    x, y, w, h = box
    return np.array([x + w / 2.0, y + h / 2.0])


class Track:
    def __init__(self, tid, box, min_move=0):
        self.id = tid
        self.box = box
        self.centroid = center(box)
        self.velocity = np.zeros(2)
        self.missed = 0
        self.age = 1
        self.start = self.centroid
        self.min_move = min_move
        self.moved = min_move <= 0
        self.trail = deque([self.centroid], maxlen=40)

    def predict(self):
        return self.centroid + self.velocity

    def update(self, box):
        c = center(box)
        self.velocity = 0.6 * self.velocity + 0.4 * (c - self.centroid)  # titremesin diye yumusattim
        self.centroid, self.box = c, box
        self.missed = 0
        self.age += 1
        self.trail.append(c)
        # yerinde sallanan seyler (agac vs) baslangictan uzaklasamaz
        if np.linalg.norm(c - self.start) >= self.min_move:
            self.moved = True


class CentroidTracker:
    def __init__(self, max_distance=80, max_missed=15, min_move=0):
        self.max_distance = max_distance
        self.max_missed = max_missed
        self.min_move = min_move
        self.tracks = {}
        self.next_id = 1

    def update(self, boxes):
        ids = list(self.tracks.keys())

        # tahmin edilen konum ile yeni kutular arasindaki mesafeler
        pairs = []
        for ti, tid in enumerate(ids):
            p = self.tracks[tid].predict()
            for di, b in enumerate(boxes):
                d = float(np.linalg.norm(p - center(b)))
                if d <= self.max_distance:
                    pairs.append((d, ti, di))
        pairs.sort()

        # en yakindan baslayarak esle
        used_t, used_d = set(), set()
        for d, ti, di in pairs:
            if ti in used_t or di in used_d:
                continue
            self.tracks[ids[ti]].update(boxes[di])
            used_t.add(ti)
            used_d.add(di)

        for ti, tid in enumerate(ids):
            if ti not in used_t:
                t = self.tracks[tid]
                t.missed += 1
                t.centroid = t.predict()
                if t.missed > self.max_missed:
                    del self.tracks[tid]

        for di, b in enumerate(boxes):
            if di not in used_d:
                self.tracks[self.next_id] = Track(self.next_id, b, self.min_move)
                self.next_id += 1

        return {tid: t for tid, t in self.tracks.items() if t.missed == 0}
