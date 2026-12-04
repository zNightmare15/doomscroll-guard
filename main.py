import argparse
import subprocess
import sys
import time
from pathlib import Path

import cv2

from detector import PhoneDetector
from tracker import FocusTracker

POPUP = Path(__file__).with_name("alert_popup.py")


def draw_hud(frame, phones, state, elapsed, threshold, alerts):
    h, w = frame.shape[:2]

    # phone bounding boxes + small label tag
    for (x1, y1, x2, y2), score in phones:
        box_color = (0, 70, 235) if state == "alert" else (0, 165, 255)
        cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)

        tag = f"phone {int(score * 100)}%"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_DUPLEX, 0.5, 1)
        ty = max(y1, th + 10)
        cv2.rectangle(frame, (x1, ty - th - 8), (x1 + tw + 10, ty), box_color, -1)
        cv2.putText(
            frame, tag, (x1 + 5, ty - 4),
            cv2.FONT_HERSHEY_DUPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA,
        )

    # semi-transparent top bar
    bar_h = 54
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, bar_h), (22, 22, 24), -1)
    cv2.addWeighted(overlay, 0.78, frame, 0.22, 0, frame)

    if state == "focused":
        text = "FOCUSED"
        accent = (80, 200, 100)
    elif state == "distracted":
        text = f"PHONE DETECTED  {elapsed:.1f}s / {threshold:.1f}s"
        accent = (0, 185, 255)
    else:
        text = f"PUT IT DOWN!  {elapsed:.1f}s"
        accent = (60, 60, 240)

    # status dot + text on the left, alert count on the right
    cv2.circle(frame, (22, 26), 6, accent, -1, cv2.LINE_AA)
    cv2.putText(
        frame, text, (38, 32),
        cv2.FONT_HERSHEY_DUPLEX, 0.65, (245, 245, 245), 1, cv2.LINE_AA,
    )

    right_text = f"alerts: {alerts}  |  q: quit"
    (rw, _), _ = cv2.getTextSize(right_text, cv2.FONT_HERSHEY_DUPLEX, 0.48, 1)
    cv2.putText(
        frame, right_text, (w - rw - 16, 31),
        cv2.FONT_HERSHEY_DUPLEX, 0.48, (180, 180, 185), 1, cv2.LINE_AA,
    )

    # progress bar along the bottom edge of the header
    if elapsed > 0:
        ratio = min(1.0, elapsed / threshold)
        cv2.rectangle(frame, (0, bar_h - 5), (int(w * ratio), bar_h), accent, -1)


def kill_popup(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()


def parse_args():
    p = argparse.ArgumentParser(description="Webcam anti-doomscroll guard")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--threshold", type=float, default=2.0)
    p.add_argument("--cooldown", type=float, default=5.0)
    p.add_argument("--grace", type=float, default=1.5)
    p.add_argument("--confirm-frames", type=int, default=3)
    p.add_argument("--conf", type=float, default=0.26)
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
    phones = []
    alerts = 0
    frame_idx = 0

    print("Watching webcam. Press 'q' to quit.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            # run yolo every 2nd frame so the camera feed stays smooth on cpu
            if frame_idx % 2 == 0:
                phones = detector.find_phones(frame)
                state, elapsed, should_alert = tracker.update(bool(phones), time.monotonic())

                # run popup in another process so the camera window doesnt freeze
                if should_alert and (popup_proc is None or popup_proc.poll() is not None):
                    popup_proc = subprocess.Popen([sys.executable, str(POPUP)])
                    alerts += 1
                elif state == "focused":
                    kill_popup(popup_proc)
                    popup_proc = None
            else:
                # keep timer ticking smoothly on skipped frames
                now = time.monotonic()
                elapsed = max(0.0, now - tracker.started_at) if tracker.started_at else 0.0
                if tracker.started_at is None:
                    state = "focused"
                elif elapsed < args.threshold:
                    state = "distracted"
                else:
                    state = "alert"

            frame_idx += 1
            draw_hud(frame, phones, state, elapsed, args.threshold, alerts)
            cv2.imshow("Doomscroll Guard", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        kill_popup(popup_proc)
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
