# doomscroll-guard

Small local webcam utility that detects when you hold your phone for too long at your desk and pops up an animated alert window with a loud alarm sound. Drop any `.gif` and `.wav`/`.mp3` into this folder (e.g. `alert.gif` and `alert.mp3`) to customize the alert. Everything runs locally on your machine with OpenCV and YOLOv8.

## Setup

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

```powershell
python main.py --threshold 2 --cooldown 5
```

Press `q` in the preview window to quit.

## Tests

```powershell
pytest
```
