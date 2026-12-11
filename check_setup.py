from pathlib import Path
import cv2
import mediapipe as mp
import numpy as np

ROOT = Path(__file__).resolve().parent

print("=" * 42)
print("VISIONFX ENVIRONMENT CHECK")
print("=" * 42)
print("OpenCV:", cv2.__version__)
print("MediaPipe:", mp.__version__)
print("NumPy:", np.__version__)

models = [
    ROOT / "models" / "hand_landmarker.task",
    ROOT / "models" / "face_landmarker.task",
    ROOT / "models" / "pose_landmarker_lite.task",
]
missing = []
for model in models:
    status = "READY" if model.is_file() and model.stat().st_size > 500_000 else "MISSING"
    print(f"{status:7} {model.name}")
    if status != "READY":
        missing.append(model.name)

if missing:
    print("\nSetup incomplete. Run setup_only.bat to download the required models.")
    raise SystemExit(1)

print("\nSetup ready. Launch run.bat or run: python main.py")
