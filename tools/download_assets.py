"""Download MediaPipe task models and licensed backplate images for VisionFX."""

from __future__ import annotations

import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
IMAGES = ROOT / "assets" / "images"
MODELS.mkdir(parents=True, exist_ok=True)
IMAGES.mkdir(parents=True, exist_ok=True)

DOWNLOADS = {
    "hand_landmarker.task": [
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
        "https://github.com/sanderdesnaijer/mediapipe-model-mirrors/releases/download/v1/hand_landmarker.task",
    ],
    "face_landmarker.task": [
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
        "https://github.com/sanderdesnaijer/mediapipe-model-mirrors/releases/download/v1/face_landmarker.task",
    ],
    "pose_landmarker_lite.task": [
        "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
    ],
}

# Unsplash-hosted photograph used as a blue atmospheric backplate.
# Photo page: https://unsplash.com/photos/a-person-standing-in-the-dark-with-a-flashlight-6a27CkTmYoE
# Photographer: Zanyar Ibrahim. Free under the Unsplash License.
IMAGE_DOWNLOADS = {
    "blue_silhouette.jpg": "https://images.unsplash.com/photo-1708445634891-fcb73d2c1338?fm=jpg&fit=crop&w=1400&q=85",
    "abstract_blue.jpg": "https://images.unsplash.com/photo-1750047158713-5a53fbed78a0?fm=jpg&fit=crop&w=1400&q=85",
    "glitch_texture.jpg": "https://images.unsplash.com/photo-1765410850770-7d7bc8928f17?fm=jpg&fit=crop&w=1400&q=85",
}


def download(url: str, destination: Path, min_bytes: int = 100_000) -> bool:
    temporary = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "VisionFX-Project-Setup/1.0", "Accept": "*/*"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as output:
            total = response.headers.get("Content-Length")
            total_size = int(total) if total and total.isdigit() else None
            received = 0
            while True:
                chunk = response.read(1024 * 256)
                if not chunk:
                    break
                output.write(chunk)
                received += len(chunk)
                if total_size:
                    pct = min(100, int(received * 100 / total_size))
                    print(f"\r    {pct:3d}% ({received // 1024} KB)", end="", flush=True)
        print()
        if temporary.stat().st_size < min_bytes:
            raise ValueError(f"download too small ({temporary.stat().st_size} bytes)")
        temporary.replace(destination)
        return True
    except Exception as exc:
        print(f"\n    Download failed: {exc}")
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def main() -> int:
    failed = []
    print("\nVISIONFX - downloading MediaPipe models")
    for filename, urls in DOWNLOADS.items():
        target = MODELS / filename
        if target.is_file() and target.stat().st_size > 100_000:
            print(f"  [OK] {filename} already exists ({target.stat().st_size // 1024} KB)")
            continue
        success = False
        for url in urls:
            print(f"  [GET] {filename}\n    {url}")
            if download(url, target, min_bytes=500_000):
                print(f"  [OK] Saved {filename} ({target.stat().st_size // (1024 * 1024)} MB)")
                success = True
                break
        if not success:
            failed.append(filename)

    print("\nVISIONFX - downloading image backplate")
    for filename, url in IMAGE_DOWNLOADS.items():
        target = IMAGES / filename
        if target.is_file() and target.stat().st_size > 20_000:
            print(f"  [OK] {filename} already exists")
            continue
        print(f"  [GET] {filename}\n    {url}")
        if download(url, target, min_bytes=20_000):
            print(f"  [OK] Saved {filename}")
        else:
            print("  [NOTICE] The photo was not downloaded. VisionFX will use its built-in generated background instead.")

    if failed:
        print("\nERROR: These models could not be downloaded:")
        for filename in failed:
            print(" -", filename)
        print("Check your internet connection and rerun setup_only.bat or `python tools\\download_assets.py`.")
        return 1

    print("\nAll required MediaPipe models are ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
