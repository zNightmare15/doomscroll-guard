import argparse
import subprocess
import sys
import time
from pathlib import Path

import cv2

from detector import PhoneDetector
from tracker import FocusTracker

POPUP = Path(__file__).with_name("alert_popup.py")


def draw_hud(frame, phones, state, elapsed, threshold):
    for (x1, y1, x2, y2), score in phones:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 140, 255), 2)
        cv2.putText(
            frame,
            f"phone {score:.2f}",
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 140, 255),
            2,
        )

    if state == "focused":
        text, color = "FOCUSED", (60, 180, 75)
    elif state == "distracted":
        text = f"PHONE DETECTED ({elapsed:.1f}s / {threshold:.0f}s)"
        color = (0, 180, 255)
    else:
        text = f"PUT THE PHONE DOWN ({elapsed:.1f}s)"
        color = (0, 0, 230)

    cv2.putText(frame, text, (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.85, color, 2)


def kill_popup(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()


def parse_args():
    p = argparse.ArgumentParser(description="Webcam anti-doomscroll guard")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--threshold", type=float, default=2.0)
    p.add_argument("--cooldown", type=float, default=5.0)
    p.add_argument("--grace", type=float, default=1.2)
    p.add_argument("--confirm-frames", type=int, default=4)
    p.add_argument("--conf", type=float, default=0.40)
    return p.parse_args()


def main():
    args = parse_args()
    detector = PhoneDetector(conf=args.conf)
    tracker = FocusTracker(
        threshold=args.threshold,
        cooldown=args.cooldown,
        grace=args.grace,
        confirm_frames=args.confirm_frames,
    )

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open webcam {args.camera}")

    popup_proc = None
    print("Watching webcam. Press 'q' to quit.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            phones = detector.find_phones(frame)
            state, elapsed, should_alert = tracker.update(bool(phones), time.monotonic())

            # run popup in another process so the camera window doesnt freeze
            if should_alert and (popup_proc is None or popup_proc.poll() is not None):
                popup_proc = subprocess.Popen([sys.executable, str(POPUP)])
            elif state == "focused":
                kill_popup(popup_proc)
                popup_proc = None

            draw_hud(frame, phones, state, elapsed, args.threshold)
            cv2.imshow("Doomscroll Guard", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        kill_popup(popup_proc)
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
