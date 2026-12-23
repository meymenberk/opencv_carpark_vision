import argparse
import json
import os
import time

import cv2

from counter import DIRECTIONS, LineCounter
from detector import MotionDetector
from tracker import CentroidTracker

GREEN, RED, YELLOW, WHITE, BLACK, CYAN = (0, 200, 0), (0, 0, 255), (0, 220, 255), (255, 255, 255), (0, 0, 0), (255, 200, 0)


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="0", help="video yolu ya da kamera no")
    ap.add_argument("--line", action="append", default=[],
                    help="x1,y1,x2,y2,yon  birden fazla yazilabilir (verilmezse ortada yatay)")
    ap.add_argument("--select-line", action="store_true", help="cizgileri fareyle sec")
    ap.add_argument("--in-dir", default="down", choices=["down", "up", "left", "right"])
    ap.add_argument("--min-area", type=int, default=400)
    ap.add_argument("--var-threshold", type=float, default=50, help="buyudukce hassasiyet azalir")
    ap.add_argument("--min-move", type=float, default=60, help="bu kadar yol almayan nesne sayilmaz (piksel)")
    ap.add_argument("--max-distance", type=float, default=80)
    ap.add_argument("--margin", type=int, default=8)
    ap.add_argument("--confirm", type=int, default=3)
    ap.add_argument("--merge-gap", type=int, default=5)
    ap.add_argument("--initial", type=int, default=0)
    ap.add_argument("--stabilize", action="store_true", help="kamera kayiyorsa goruntuyu sabitle")
    ap.add_argument("--output", default=None)
    ap.add_argument("--no-display", action="store_true")
    ap.add_argument("--show-mask", action="store_true")
    ap.add_argument("--snap", type=int, nargs="*", default=[])
    ap.add_argument("--snap-dir", default="snapshots")
    return ap.parse_args()


def parse_line(text, default_dir):
    parts = text.split(",")
    yon = parts[4].strip() if len(parts) == 5 else default_dir
    if len(parts) not in (4, 5) or yon not in DIRECTIONS:
        raise SystemExit(f"Hatali cizgi: {text}  (ornek: 0,295,1280,295,up)")
    return tuple(int(v) for v in parts[:4]), yon


# alanin icindeki noktaya gore giris yonu
def find_dir(p1, p2, inside):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    side = dx * (inside[1] - p1[1]) - dy * (inside[0] - p1[0])
    if abs(dx) >= abs(dy):
        return "down" if (side > 0) == (dx > 0) else "up"
    return "left" if (side > 0) == (dy > 0) else "right"


# her cizgi icin 3 tik: iki uc + sayilacak alanin icinden bir nokta
def select_lines(frame):
    pts = []

    def click(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            pts.append((x, y))

    win = "2 tik cizgi + 1 tik alanin ici (r: sifirla, enter: tamam, q: cik)"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, click)
    while True:
        img = frame.copy()
        for i in range(0, len(pts), 3):
            g = pts[i:i + 3]
            for p in g[:2]:
                cv2.circle(img, p, 5, RED, -1)
            if len(g) >= 2:
                cv2.line(img, g[0], g[1], YELLOW, 2)
            if len(g) == 3:
                cv2.circle(img, g[2], 7, GREEN, -1)
        cv2.imshow(win, img)
        key = cv2.waitKey(20) & 0xFF
        if key == ord("r"):
            pts.clear()
        elif key == ord("q"):
            raise SystemExit("Cizgi secilmedi")
        elif key in (10, 13) and pts and len(pts) % 3 == 0:
            break
    cv2.destroyWindow(win)
    return [((*pts[i], *pts[i + 1]), find_dir(*pts[i:i + 3]))
            for i in range(0, len(pts), 3) if pts[i] != pts[i + 1]]


def draw(frame, tracks, counters, totals, fps, flashes):
    for c in counters:
        p1 = tuple(int(v) for v in c.p1)
        p2 = tuple(int(v) for v in c.p2)
        cv2.line(frame, p1, p2, YELLOW, 2)

        # giris yonu oku
        mid = (c.p1 + c.p2) / 2
        tip = mid + c.normal * c.in_sign * 35
        cv2.arrowedLine(frame, tuple(int(v) for v in mid), tuple(int(v) for v in tip), YELLOW, 2, tipLength=0.35)
        cv2.putText(frame, "GIRIS", tuple(int(v) for v in tip + [6, 4]), cv2.FONT_HERSHEY_SIMPLEX, 0.5, YELLOW, 1)

    for tid, t in tracks.items():
        if not t.moved:
            continue
        x, y, w, h = t.box
        color = GREEN
        if tid in flashes:
            color = CYAN if flashes[tid][0] == "IN" else RED
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(frame, f"ID {tid}", (x, max(12, y - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        pts = [tuple(int(v) for v in p) for p in t.trail]
        for a, b in zip(pts, pts[1:]):
            cv2.line(frame, a, b, color, 1)
        cv2.circle(frame, pts[-1], 3, color, -1)

    n_in, n_out, occupancy = totals
    cv2.rectangle(frame, (8, 8), (200, 102), BLACK, -1)
    cv2.putText(frame, f"Giris  : {n_in}", (16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, CYAN, 2)
    cv2.putText(frame, f"Cikis  : {n_out}", (16, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.6, RED, 2)
    cv2.putText(frame, f"Doluluk: {occupancy}", (16, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2)
    cv2.putText(frame, f"FPS: {fps:.1f}", (16, 97), cv2.FONT_HERSHEY_SIMPLEX, 0.45, YELLOW, 1)


def main():
    args = parse_args()
    src = int(args.video) if args.video.isdigit() else args.video
    cap = cv2.VideoCapture(src)
    ok, frame = cap.read()
    if not ok:
        raise SystemExit(f"Video acilamadi: {args.video}")
    H, W = frame.shape[:2]

    if args.select_line:
        lines = select_lines(frame)
        print("Secilen:", " ".join(f"--line {','.join(map(str, p))},{yon}" for p, yon in lines))
    elif args.line:
        lines = [parse_line(t, args.in_dir) for t in args.line]
    else:
        lines = [((0, H // 2, W, H // 2), args.in_dir)]

    detector = MotionDetector(min_area=args.min_area, var_threshold=args.var_threshold,
                              merge_gap=args.merge_gap, stabilize=args.stabilize)
    tracker = CentroidTracker(max_distance=args.max_distance, max_missed=15, min_move=args.min_move)
    counters = [LineCounter(p[:2], p[2:], in_dir=yon, margin=args.margin, confirm=args.confirm)
                for p, yon in lines]

    # butun cizgilerin toplami
    def totals():
        n_in = sum(c.n_in for c in counters)
        n_out = sum(c.n_out for c in counters)
        return n_in, n_out, max(0, args.initial + n_in - n_out)

    fps_in = cap.get(cv2.CAP_PROP_FPS) or 25
    delay = 1 if isinstance(src, int) else max(1, int(1000 / fps_in))  # videoyu kendi hizinda oynat

    writer = None
    if args.output:
        writer = cv2.VideoWriter(args.output, cv2.VideoWriter_fourcc(*"mp4v"), fps_in, (W, H))
    if args.snap:
        os.makedirs(args.snap_dir, exist_ok=True)

    frame_idx, fps, flashes = 0, 0.0, {}
    t_prev = time.perf_counter()
    while ok:
        frame_idx += 1
        boxes, raw_mask, clean_mask, frame = detector.detect(frame)
        tracks = tracker.update(boxes)
        for no, c in enumerate(counters, 1):
            c.forget_dead(tracker.tracks.keys())
            for tid, kind in c.update(tracks, frame_idx):
                flashes[tid] = (kind, 10)  # sayilan kutu 10 kare renkli kalsin
                n_in, n_out, occ = totals()
                print(f"[kare {frame_idx:5d}] cizgi {no}  ID {tid:3d} -> {kind}   giris={n_in} cikis={n_out} doluluk={occ}")
        flashes = {k: (v[0], v[1] - 1) for k, v in flashes.items() if v[1] > 1}

        now = time.perf_counter()
        fps = 0.9 * fps + 0.1 * (1.0 / max(now - t_prev, 1e-6)) if fps else 1.0 / max(now - t_prev, 1e-6)
        t_prev = now

        raw_frame = frame.copy() if frame_idx in args.snap else None
        draw(frame, tracks, counters, totals(), fps, flashes)

        if frame_idx in args.snap:
            base = os.path.join(args.snap_dir, f"kare{frame_idx}")
            cv2.imwrite(base + "_1_ham.png", raw_frame)
            cv2.imwrite(base + "_2_mog2.png", raw_mask)
            cv2.imwrite(base + "_3_temiz_maske.png", clean_mask)
            cv2.imwrite(base + "_4_sonuc.png", frame)
        if writer:
            writer.write(frame)
        if not args.no_display:
            cv2.imshow("Giris-Cikis Sayaci", frame)
            if args.show_mask:
                cv2.imshow("Temiz maske", clean_mask)
            if cv2.waitKey(delay) & 0xFF == ord("q"):
                break
        ok, frame = cap.read()

    cap.release()
    if writer:
        writer.release()
    cv2.destroyAllWindows()
    n_in, n_out, occ = totals()
    result = {"giris": n_in, "cikis": n_out, "doluluk": occ, "kare": frame_idx}
    print("SONUC:", json.dumps(result, ensure_ascii=False))
    return result


if __name__ == "__main__":
    main()
