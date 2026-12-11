from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
FRAMES_DIR = ASSETS_DIR / "frames"
MODELS_DIR = PROJECT_ROOT / "models"

MODEL_FILES = {
    "hand": MODELS_DIR / "hand_landmarker.task",
    "face": MODELS_DIR / "face_landmarker.task",
    "pose": MODELS_DIR / "pose_landmarker_lite.task",
}

CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
WINDOW_NAME = "VisionFX | Interactive Visual Studio"
