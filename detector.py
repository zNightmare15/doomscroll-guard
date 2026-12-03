from ultralytics import YOLO

# 67 is cell phone in coco
PHONE_CLASS_ID = 67


class PhoneDetector:
    def __init__(self, model_path="yolov8n.pt", conf=0.40):
        self.model = YOLO(model_path)
        self.conf = conf

    def find_phones(self, frame):
        results = self.model.predict(
            frame,
            classes=[PHONE_CLASS_ID],
            conf=self.conf,
            verbose=False,
        )
        found = []
        for r in results:
            if r.boxes is None:
                continue
            for b in r.boxes:
                coords = tuple(int(x) for x in b.xyxy[0].tolist())
                score = float(b.conf[0].item())
                found.append((coords, score))
        return found
