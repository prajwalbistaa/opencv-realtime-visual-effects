"""Webcam application loop, keyboard controls and gesture-to-preset mapping."""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2

from .config import CAMERA_HEIGHT, CAMERA_WIDTH, IMAGES_DIR, MODEL_FILES, WINDOW_NAME
from .effects import EFFECT_NAMES, EffectRenderer
from .vision import VisionTrackers


class GestureController:
    """Debounce hand poses so a held gesture triggers once, not every frame."""

    ACTION_GESTURES = {"OPEN PALM", "PEACE", "FIST", "THUMBS UP"}

    def __init__(self):
        self.candidate = "NO HAND"
        self.candidate_since = time.monotonic()
        self.consumed = False
        self.last_action = 0.0

    def update(self, gesture: str):
        now = time.monotonic()
        if gesture != self.candidate:
            self.candidate = gesture
            self.candidate_since = now
            self.consumed = False
            return None
        if gesture not in self.ACTION_GESTURES:
            self.consumed = False
            return None
        if self.consumed or now - self.candidate_since < 0.42:
            return None
        if now - self.last_action < 0.85:
            return None
        self.consumed = True
        self.last_action = now
        return gesture


def open_camera(index: int):
    # CAP_DSHOW tends to start faster and behave more consistently on Windows.
    if hasattr(cv2, "CAP_DSHOW"):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            return cap
        cap.release()
    return cv2.VideoCapture(index)


def main(camera_index: int = 0):
    missing = [
        name for name, path in MODEL_FILES.items()
        if not path.is_file() or path.stat().st_size < 500_000
    ]
    if missing:
        names = ", ".join(missing)
        raise SystemExit(
            f"Required MediaPipe model(s) are missing or incomplete: {names}.\n"
            "Run setup_only.bat, or run `python tools\\download_assets.py`, then try again."
        )

    print("Starting VisionFX trackers...")
    trackers = VisionTrackers(MODEL_FILES)
    for message in trackers.messages:
        print("[NOTICE]", message)
    unavailable = [
        name for name in ("hand", "face", "pose")
        if getattr(trackers, name) is None
    ]
    if unavailable:
        trackers.close()
        details = "; ".join(trackers.messages)
        raise SystemExit(
            "Could not initialize required tracker(s): " + ", ".join(unavailable)
            + (f". {details}" if details else ". Check the installed MediaPipe version and model files.")
        )

    camera = open_camera(camera_index)
    if not camera.isOpened():
        trackers.close()
        raise RuntimeError(
            f"Could not open camera index {camera_index}. Close other camera apps, "
            "check Windows Camera permissions, or try: python main.py --camera 1"
        )

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    camera.set(cv2.CAP_PROP_FPS, 30)

    renderer = EffectRenderer(IMAGES_DIR)
    gesture_controller = GestureController()
    auto_interval = 6.0
    next_auto_change = time.monotonic() + auto_interval
    frame_counter = 0
    fps = 0.0
    fps_started = time.monotonic()
    screenshot_dir = Path(__file__).resolve().parents[2] / "screenshots"
    screenshot_dir.mkdir(exist_ok=True)

    print("\nVisionFX is running.")
    print("Keys: 1-7 preset | N next | P previous | A auto-cycle | T tracking | H help | S save | Q quit")
    print("Gestures: open palm = next | peace = previous | fist = live tracking | thumbs up = auto-cycle")

    try:
        cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                print("[WARN] Camera frame unavailable; retrying...")
                if cv2.waitKey(50) & 0xFF in (ord("q"), 27):
                    break
                continue

            frame = cv2.flip(frame, 1)
            # Keep processing responsive if a high-resolution camera is connected.
            h, w = frame.shape[:2]
            max_width = 1280
            if w > max_width:
                scale = max_width / w
                frame = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_AREA)

            try:
                hand_result, face_result, pose_result = trackers.process(frame)
            except Exception as exc:
                print(f"[WARN] Vision processing issue: {exc}")
                hand_result = face_result = pose_result = None

            rendered = renderer.render(frame, hand_result, face_result, pose_result)

            # Gesture control is always active; hand tracking is independent of the visual preset.
            action = gesture_controller.update(renderer.last_gesture)
            if action == "OPEN PALM":
                renderer.next_mode(1)
                print("Gesture: OPEN PALM -> next preset")
            elif action == "PEACE":
                renderer.next_mode(-1)
                print("Gesture: PEACE -> previous preset")
            elif action == "FIST":
                renderer.set_mode(0)
                print("Gesture: FIST -> live tracking")
            elif action == "THUMBS UP":
                renderer.auto_cycle = not renderer.auto_cycle
                next_auto_change = time.monotonic() + auto_interval
                print(f"Gesture: THUMBS UP -> auto-cycle {'ON' if renderer.auto_cycle else 'OFF'}")

            now = time.monotonic()
            if renderer.auto_cycle and now >= next_auto_change:
                renderer.next_mode()
                next_auto_change = now + auto_interval

            frame_counter += 1
            if now - fps_started >= 1.0:
                fps = frame_counter / (now - fps_started)
                frame_counter = 0
                fps_started = now
            cv2.putText(rendered, f"{fps:4.1f} FPS", (rendered.shape[1] - 130, 58),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220, 235, 245), 1, cv2.LINE_AA)
            cv2.imshow(WINDOW_NAME, rendered)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            elif ord("1") <= key <= ord("7"):
                renderer.set_mode(key - ord("1"))
            elif key in (ord("n"), ord("N")):
                renderer.next_mode()
            elif key in (ord("p"), ord("P")):
                renderer.next_mode(-1)
            elif key in (ord("a"), ord("A")):
                renderer.auto_cycle = not renderer.auto_cycle
                next_auto_change = time.monotonic() + auto_interval
            elif key in (ord("t"), ord("T")):
                renderer.show_tracking = not renderer.show_tracking
            elif key in (ord("h"), ord("H")):
                renderer.show_help = not renderer.show_help
            elif key in (ord("s"), ord("S")):
                filename = screenshot_dir / f"visionfx_{time.strftime('%Y%m%d_%H%M%S')}.png"
                cv2.imwrite(str(filename), rendered)
                print(f"Saved screenshot: {filename}")

    finally:
        camera.release()
        trackers.close()
        cv2.destroyAllWindows()
        print("VisionFX closed cleanly.")


def parse_args():
    parser = argparse.ArgumentParser(description="VisionFX interactive computer-vision effects studio")
    parser.add_argument("--camera", type=int, default=0, help="camera index (default: 0)")
    return parser.parse_args()
