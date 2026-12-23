import cv2
import numpy as np


class MotionDetector:
    def __init__(self, min_area=400, history=500, var_threshold=50,
                 blur=5, merge_gap=5, learning_rate=-1, warmup=30, stabilize=False):
        self.bg = cv2.createBackgroundSubtractorMOG2(
            history=history, varThreshold=var_threshold, detectShadows=True)
        self.min_area = min_area
        self.blur = blur
        self.merge_gap = merge_gap
        self.learning_rate = learning_rate
        self.warmup = warmup
        self.frame_idx = 0
        self.k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self.k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        self.stabilize = stabilize
        self.orb = cv2.ORB_create(1500)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        self.ref_kp, self.ref_des = None, None

    # kamera kayiyorsa (drone vs) kareyi ilk kareye hizala
    def align(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, None, fx=0.5, fy=0.5)  # hiz icin yarim boyutta
        kp, des = self.orb.detectAndCompute(gray, None)
        if self.ref_des is None:
            self.ref_kp, self.ref_des = kp, des
            return frame
        if des is None:
            return frame
        matches = self.matcher.match(des, self.ref_des)
        if len(matches) < 10:
            return frame
        src = np.float32([kp[m.queryIdx].pt for m in matches])
        dst = np.float32([self.ref_kp[m.trainIdx].pt for m in matches])
        M, _ = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC)  # hareketli arabalari ransac eliyor
        if M is None:
            return frame
        M[:, 2] *= 2  # yarim boyuttan tam boyuta
        h, w = frame.shape[:2]
        return cv2.warpAffine(frame, M, (w, h), borderMode=cv2.BORDER_REPLICATE)

    def mask(self, frame):
        img = frame
        if self.blur > 1:
            img = cv2.GaussianBlur(frame, (self.blur, self.blur), 0)
        raw = self.bg.apply(img, learningRate=self.learning_rate)
        _, fg = cv2.threshold(raw, 200, 255, cv2.THRESH_BINARY)  # golgeler 127, atiyoruz
        fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, self.k_open, iterations=1)
        fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, self.k_close, iterations=2)
        fg = cv2.dilate(fg, self.k_open, iterations=2)
        return raw, fg

    def detect(self, frame):
        self.frame_idx += 1
        if self.stabilize:
            frame = self.align(frame)
        raw, fg = self.mask(frame)
        if self.frame_idx <= self.warmup:  # model daha arka plani ogrenmedi
            return [], raw, fg, frame
        contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = [cv2.boundingRect(c) for c in contours if cv2.contourArea(c) >= self.min_area]
        boxes = merge_close_boxes(boxes, self.merge_gap)
        return boxes, raw, fg, frame


# ayni nesnenin parcalarini tek kutu yapar
def merge_close_boxes(boxes, gap):
    boxes = [list(b) for b in boxes]
    changed = True
    while changed and len(boxes) > 1:
        changed = False
        out = []
        while boxes:
            x, y, w, h = boxes.pop()
            i = 0
            while i < len(boxes):
                bx, by, bw, bh = boxes[i]
                if (x - gap < bx + bw and bx - gap < x + w and
                        y - gap < by + bh and by - gap < y + h):
                    nx, ny = min(x, bx), min(y, by)
                    w, h = max(x + w, bx + bw) - nx, max(y + h, by + bh) - ny
                    x, y = nx, ny
                    boxes.pop(i)
                    changed = True
                else:
                    i += 1
            out.append([x, y, w, h])
        boxes = out
    return [tuple(b) for b in boxes]
