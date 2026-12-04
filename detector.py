import cv2
import numpy as np
from ultralytics import YOLO

# 67 is cell phone in coco
PHONE_CLASS_ID = 67


class PhoneDetector:
    def __init__(self, model_path="yolo11s.pt", conf=0.26):
        self.model = YOLO(model_path)
        self.conf = conf
        self.clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        # lookup table to brighten dark rooms a bit
        self.gamma_lut = np.array(
            [((i / 255.0) ** 0.70) * 255 for i in range(256)], dtype=np.uint8
        )

    def _prep_frame(self, frame):
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        # only boost brightness when the room is actually dim
        if l.mean() < 110:
            l = cv2.LUT(l, self.gamma_lut)
        l = self.clahe.apply(l)
        return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)

    def find_phones(self, frame):
        h, w = frame.shape[:2]
        max_area = 0.35 * w * h

        prepped = self._prep_frame(frame)
        results = self.model.predict(
            prepped,
            classes=[PHONE_CLASS_ID],
            conf=self.conf,
            imgsz=512,
            verbose=False,
        )
        found = []
        for r in results:
            if r.boxes is None:
                continue
            for b in r.boxes:
                x1, y1, x2, y2 = (int(x) for x in b.xyxy[0].tolist())
                # skip giant boxes so shirts or monitors dont count as a phone
                if (x2 - x1) * (y2 - y1) > max_area:
                    continue
                score = float(b.conf[0].item())
                found.append(((x1, y1, x2, y2), score))
        return found
