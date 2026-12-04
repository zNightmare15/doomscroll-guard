import ctypes
import sys
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageSequence, ImageTk

APP_DIR = Path(__file__).resolve().parent
_mci_active = False


# check for alert.wav / alert.gif first, otherwise grab whatever matches in the folder
def pick_file(stem, exts):
    for ext in exts:
        exact = APP_DIR / f"{stem}{ext}"
        if exact.exists():
            return exact
    for ext in exts:
        matches = sorted(APP_DIR.glob(f"*{ext}"))
        if matches:
            return matches[0]
    return None


def _mci(cmd):
    ctypes.windll.winmm.mciSendStringW(cmd, None, 0, 0)


def start_sound():
    global _mci_active
    if sys.platform != "win32":
        return

    import winsound

    audio = pick_file("alert", (".wav", ".mp3"))
    if audio and audio.suffix.lower() == ".wav":
        winsound.PlaySound(
            str(audio),
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP,
        )
    elif audio and audio.suffix.lower() == ".mp3":
        # windows needs winmm for mp3s
        _mci(f'open "{audio}" type mpegvideo alias doom_sound')
        _mci("play doom_sound repeat")
        _mci_active = True
    else:
        # fallback beep if there is no audio file
        winsound.Beep(2600, 350)


def stop_sound():
    global _mci_active
    if sys.platform != "win32":
        return

    import winsound

    winsound.PlaySound(None, 0)
    if _mci_active:
        _mci("stop doom_sound")
        _mci("close doom_sound")
        _mci_active = False


def load_gif(path):
    frames = []
    with Image.open(path) as img:
        size = img.size
        for frame in ImageSequence.Iterator(img):
            delay = max(20, int(frame.info.get("duration", 80)))
            frames.append((ImageTk.PhotoImage(frame.convert("RGBA")), delay))
    return frames, size


def main():
    bg_dark = "#161618"
    root = tk.Tk()
    root.title("Doomscroll Guard")
    root.configure(bg=bg_dark)
    root.attributes("-topmost", True)
    root.resizable(False, False)

    gif_path = pick_file("alert", (".gif",))
    frames, size = load_gif(gif_path) if gif_path else ([], (480, 300))

    w = max(460, size[0] + 24)
    h = size[1] + 96
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{y}")

    tk.Label(
        root,
        text="CAUGHT YOU DOOMSCROLLING",
        font=("Segoe UI", 13, "bold"),
        bg=bg_dark,
        fg="#f87171",
        pady=8,
    ).pack(fill="x")

    display = tk.Label(root, font=("Segoe UI", 22, "bold"), bg=bg_dark)
    display.pack(fill="both", expand=True, padx=12)

    tk.Button(
        root,
        text="I put the phone down",
        font=("Segoe UI", 11, "bold"),
        bg="#dc2626",
        fg="#ffffff",
        activebackground="#b91c1c",
        activeforeground="#ffffff",
        relief="flat",
        cursor="hand2",
        command=root.destroy,
        pady=8,
    ).pack(fill="x", padx=12, pady=10)

    i = 0
    colors = [("#ff1e1e", "#ffffff"), ("#ffd400", "#111111")]

    def tick():
        nonlocal i
        if frames:
            photo, delay = frames[i % len(frames)]
            display.config(image=photo, text="")
        else:
            bg, fg = colors[i % len(colors)]
            display.config(text="PUT THE PHONE DOWN", bg=bg, fg=fg)
            delay = 140
        i += 1
        root.after(delay, tick)

    start_sound()
    tick()
    try:
        root.mainloop()
    finally:
        stop_sound()


if __name__ == "__main__":
    main()
