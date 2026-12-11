# VisionFX — Interactive Computer-Vision Visual Studio

VisionFX is a Python desktop app that uses a webcam, MediaPipe Tasks and OpenCV to combine live face, hand and body tracking with layered graphics.

> This is an original recreation of the visual approach, not a copy of the exact software used in the clip. The video does not conclusively identify its original application or all of its controls.

## What is included

### Seven live presets

1. **Live Track** — webcam feed with green tracking brackets, face landmarks and a hand skeleton.
2. **Red Pixel Window** — a red graphic panel with a live, pixelated face crop, matching the red scan frame in the reference.
3. **Purple Texture** — a purple/blue photographic panel with a live portrait layer.
4. **Editorial Cover** — an original white magazine-style frame, live portrait window and barcode-like detail.
5. **Blue Silhouette** — a dark blue backplate with a silhouette generated from the live pose segmentation mask.
6. **Glitch Study** — RGB offsets, scanlines, a textured card and a pixelated portrait.
7. **Layered Collage** — a stacked red, purple and white composition similar to the overlapping frames in the clip.

### Tracking and interaction

- Face Landmarker: face bounding box and facial landmark decoration.
- Hand Landmarker: tracks up to two hands and draws the hand skeleton.
- Pose Landmarker: body landmarks and a person segmentation mask for the silhouette preset.
- Gesture controls: open palm = next preset; peace sign = previous preset; fist = Live Track; thumbs up = toggle automatic preset cycling.
- Keyboard controls and screenshot saving.

## Requirements

- Windows 10 or Windows 11 (the included `.bat` launchers are for Windows).
- Python 3.12, 64-bit recommended. Python 3.14.5 was also verified with the current dependency bounds. The launcher tries Python 3.12 first, then falls back to the default `python` on `PATH`.
- A webcam.
- Internet access during first setup to install Python packages and download the MediaPipe models and optional image backplates.
- A reasonably modern CPU. The app uses CPU inference and may run slower on older laptops.

The supported dependency ranges are recorded in `requirements.txt`: MediaPipe 0.10.x, OpenCV contrib 4.10 or newer below 6, and NumPy 1.26.4 or newer below 3.

## Start VisionFX (first run)

1. Extract the ZIP to a normal folder, for example `Desktop\VisionFX`.
2. Install Python 3.12 (64-bit recommended) from https://www.python.org/downloads/ . During installation, enable **Add Python to PATH**.
3. From the project folder, double-click **`install_and_run.bat`** or run it in PowerShell:

   ```powershell
   .\install_and_run.bat
   ```

4. The launcher creates `.venv`, installs the requirements, downloads the three MediaPipe `.task` models and optional image backplates, checks the setup, then starts VisionFX. Allow camera access if Windows asks.

The first setup needs an internet connection. The model files are several megabytes each. Optional image backplates can be skipped; the app generates fallback textures. After setup, start VisionFX by double-clicking **`run.bat`** or running:

```powershell
.\run.bat
```

To install or repair packages and models without starting the app, use `setup_only.bat`. To choose another camera, pass its index to the launcher:

```powershell
.\run.bat --camera 1
```

Try camera index `0`, `1`, or `2` depending on the connected webcam. The default is `0`.

## Controls

| Control | Action |
|---|---|
| `1`–`7` | Select one of the seven presets |
| `N` | Next preset |
| `P` | Previous preset |
| `A` | Toggle automatic preset cycling (every 6 seconds) |
| `T` | Toggle face/hand/pose tracking decorations |
| `H` | Show/hide the help panel |
| `S` | Save the current frame in `screenshots/` |
| `Q` or `Esc` | Quit safely |
| Open palm | Next preset |
| Peace sign | Previous preset |
| Fist | Return to Live Track |
| Thumbs up | Toggle automatic cycling |

Gesture recognition is based on simple landmark geometry. Keep your hand visible, face the palm toward the camera, and hold the gesture briefly. It is not a universal sign-language recognizer.

## Project layout

```text
VisionFX/
├── assets/
│   ├── frames/                 # Space for additional user frames
│   └── images/                 # Downloaded photo backplates
├── models/                     # Downloaded MediaPipe .task models
├── screenshots/                # Saved output frames (created automatically)
├── src/visionfx/
│   ├── app.py                  # Webcam loop, keyboard and gesture controls
│   ├── config.py               # Project paths and camera defaults
│   ├── effects.py              # Seven visual presets and tracking overlays
│   ├── gestures.py             # Hand-gesture heuristics
│   └── vision.py               # MediaPipe Tasks initialization/inference
├── tests/
├── tools/
│   └── download_assets.py      # Downloads models and optional image assets
├── check_setup.py
├── install_and_run.bat
├── main.py
├── requirements.txt
├── run.bat
└── setup_only.bat
```

## Add your own frames

Put a `.jpg` or `.png` backplate in `assets/images/`, then load it in `EffectRenderer.__init__` in `src/visionfx/effects.py`. The card layout is drawn in Python so it can respond to the live camera feed. Transparent overlays can be added in `assets/frames/` and alpha-composited with OpenCV.

## Troubleshooting

**`python` or `py` is not recognised**  
Install Python 3.12 (64-bit recommended) and enable **Add Python to PATH**, then reopen the terminal. The launcher uses the default `python` if the Python launcher cannot find 3.12.

**MediaPipe model download fails**  
Check your internet connection and run `setup_only.bat` again. The downloader tries the official Google-hosted model URL first and then a community mirror for the hand/face models. It does not use the mirror for the pose model. You can also run `python tools/download_assets.py` from the project folder.

**Camera window is black or cannot open**  
Close Zoom/Teams/Discord and other apps using the camera. Check Windows Settings → Privacy & security → Camera. Try another camera index, for example `.\run.bat --camera 1`.

**No face/hand tracking**  
Run `.\.venv\Scripts\python.exe check_setup.py` to check the required model files. If any are missing, run `setup_only.bat` from the project folder.

**Low frame rate**  
Close other camera applications, then lower `CAMERA_WIDTH` and `CAMERA_HEIGHT` in `src/visionfx/config.py` (for example, to 640 × 480). VisionFX runs all three trackers for its presets; `T` hides tracking decorations but does not disable inference. The blue silhouette preset also needs pose segmentation.

## Asset sources and acknowledgements

The app draws its red, purple, white editorial and glitch frames programmatically. They are original layouts, not downloaded album covers or branded artwork.

Optional photographic backplates are downloaded on first setup from Unsplash:

- **“Lost Man in a night fog”** — Zanyar Ibrahim, [Unsplash photo page](https://unsplash.com/photos/a-person-standing-in-the-dark-with-a-flashlight-6a27CkTmYoE). Used as the blue silhouette background.
- **“Abstract image with layered, blue and dark hues”** — Hassaan Here, [Unsplash photo page](https://unsplash.com/photos/abstract-image-with-layered-blue-and-dark-hues-GjgnraHZJcw). Used as the purple-panel texture.
- **“A glitchy abstract blue background with dark squares”** — Egor Komarov, [Unsplash photo page](https://unsplash.com/photos/a-glitchy-abstract-blue-background-with-dark-squares-vaEdoFQjqzQ). Used behind the glitch card.

These photographs are marked free to use under the [Unsplash License](https://unsplash.com/license). Credit is included here even though attribution is not generally required by that license. Any restrictions on recognizable people, logos or other third-party content still apply; the app uses the photos as visual backplates and does not present them as endorsements.

The hand, face and pose models are MediaPipe Tasks model bundles downloaded from Google's MediaPipe model hosting. See the [Hand Landmarker documentation](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker) and [Face Landmarker documentation](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker).

## Privacy

All camera processing happens locally on your computer. VisionFX does not upload camera frames or save video. It saves only a still PNG when you press `S`.
