"""Visual presets inspired by the supplied reference clip.

All editorial frames are original compositions drawn in code. The optional
photographic backplates are downloaded from Unsplash by tools/download_assets.py.
"""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

from .gestures import classify_gesture

EFFECT_NAMES = [
    "LIVE TRACK",
    "RED PIXEL WINDOW",
    "PURPLE TEXTURE",
    "EDITORIAL COVER",
    "BLUE SILHOUETTE",
    "GLITCH STUDY",
    "LAYERED COLLAGE",
]

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
]

# Stable landmark indices used for a light face-mesh decoration.
FACE_DOTS = [10, 33, 61, 93, 127, 133, 152, 234, 263, 291, 323, 362, 454]
FACE_OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288,
             397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136,
             172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


def _cover(image: np.ndarray, width: int, height: int) -> np.ndarray:
    if image is None or image.size == 0:
        return np.zeros((height, width, 3), dtype=np.uint8)
    ih, iw = image.shape[:2]
    scale = max(width / max(iw, 1), height / max(ih, 1))
    # Round up so integer truncation never leaves a resized dimension one
    # pixel short of the requested crop (which breaks direct frame slicing).
    nw = max(width, math.ceil(iw * scale))
    nh = max(height, math.ceil(ih * scale))
    resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    x = max(0, (nw - width) // 2)
    y = max(0, (nh - height) // 2)
    return resized[y:y + height, x:x + width].copy()


def _pixelate(image: np.ndarray, blocks: int = 18) -> np.ndarray:
    h, w = image.shape[:2]
    small_w = max(8, blocks)
    small_h = max(8, int(blocks * h / max(w, 1)))
    tiny = cv2.resize(image, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(tiny, (w, h), interpolation=cv2.INTER_NEAREST)


def _alpha_blend(base: np.ndarray, overlay: np.ndarray, x: int, y: int, alpha: float = 1.0):
    h, w = base.shape[:2]
    oh, ow = overlay.shape[:2]
    x1, y1 = max(0, x), max(0, y)
    x2, y2 = min(w, x + ow), min(h, y + oh)
    if x1 >= x2 or y1 >= y2:
        return
    src = overlay[y1 - y:y2 - y, x1 - x:x2 - x]
    dst = base[y1:y2, x1:x2]
    cv2.addWeighted(src, alpha, dst, 1.0 - alpha, 0, dst)


def _face_box(face_result, width: int, height: int):
    if not face_result or not getattr(face_result, "face_landmarks", None):
        return None
    pts = face_result.face_landmarks[0]
    xs = [float(p.x) * width for p in pts]
    ys = [float(p.y) * height for p in pts]
    pad_x = int((max(xs) - min(xs)) * 0.10)
    pad_y = int((max(ys) - min(ys)) * 0.12)
    x1 = max(0, int(min(xs)) - pad_x)
    y1 = max(0, int(min(ys)) - pad_y)
    x2 = min(width - 1, int(max(xs)) + pad_x)
    y2 = min(height - 1, int(max(ys)) + pad_y)
    if x2 <= x1 or y2 <= y1:
        return None
    return x1, y1, x2, y2


def _face_crop(frame: np.ndarray, face_box):
    h, w = frame.shape[:2]
    if face_box:
        x1, y1, x2, y2 = face_box
        pad_x = max(14, int((x2 - x1) * 0.30))
        pad_y = max(18, int((y2 - y1) * 0.35))
        x1, y1 = max(0, x1 - pad_x), max(0, y1 - pad_y)
        x2, y2 = min(w, x2 + pad_x), min(h, y2 + pad_y)
        crop = frame[y1:y2, x1:x2]
        if crop.size:
            return crop.copy()
    # A useful fallback while the face tracker is still finding a face.
    return frame[h // 8: h * 7 // 8, w // 4: w * 3 // 4].copy()


def _text(img, text, x, y, scale=0.55, color=(245, 245, 245), thickness=1):
    cv2.putText(img, text, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX,
                scale, color, thickness, cv2.LINE_AA)


def _brackets(img, box, color=(80, 255, 90), thickness=2, length=24):
    if not box:
        return
    x1, y1, x2, y2 = box
    # Four corner brackets instead of a heavy rectangle.
    for x, y, sx, sy in ((x1, y1, 1, 1), (x2, y1, -1, 1),
                         (x1, y2, 1, -1), (x2, y2, -1, -1)):
        cv2.line(img, (x, y), (x + sx * length, y), color, thickness, cv2.LINE_AA)
        cv2.line(img, (x, y), (x, y + sy * length), color, thickness, cv2.LINE_AA)


class EffectRenderer:
    def __init__(self, images_dir: Path):
        self.mode = 0
        self.show_tracking = True
        self.show_help = True
        self.auto_cycle = False
        self._start_time = 0.0
        self._blue = self._load(images_dir / "blue_silhouette.jpg")
        self._abstract = self._load(images_dir / "abstract_blue.jpg")
        self._glitch_texture = self._load(images_dir / "glitch_texture.jpg")
        self._purple = self._make_purple_texture(720, 500)
        self.last_gesture = "NO HAND"

    @staticmethod
    def _load(path: Path):
        if path.is_file():
            return cv2.imread(str(path), cv2.IMREAD_COLOR)
        return None

    @staticmethod
    def _make_purple_texture(width: int, height: int):
        y, x = np.mgrid[0:height, 0:width]
        glow = np.exp(-(((x - width * 0.70) / (width * 0.58)) ** 2 +
                        ((y - height * 0.48) / (height * 0.72)) ** 2))
        base = np.zeros((height, width, 3), dtype=np.float32)
        base[:, :, 0] = 55 + 48 * glow
        base[:, :, 1] = 26 + 24 * glow
        base[:, :, 2] = 62 + 112 * glow
        rng = np.random.default_rng(13)
        noise = rng.normal(0, 7.0, (height, width, 1))
        base += noise
        return np.clip(base, 0, 255).astype(np.uint8)

    def set_mode(self, mode: int):
        self.mode = int(mode) % len(EFFECT_NAMES)

    def next_mode(self, amount: int = 1):
        self.set_mode(self.mode + amount)

    def render(self, frame, hand_result=None, face_result=None, pose_result=None):
        h, w = frame.shape[:2]
        box = _face_box(face_result, w, h)
        hands = getattr(hand_result, "hand_landmarks", []) if hand_result else []
        gestures = [classify_gesture(hand) for hand in hands]
        self.last_gesture = gestures[0] if gestures else "NO HAND"

        if self.mode == 0:
            output = frame.copy()
        elif self.mode == 1:
            output = self._red_pixel_window(frame, box)
        elif self.mode == 2:
            output = self._purple_texture(frame, box)
        elif self.mode == 3:
            output = self._editorial_cover(frame, box)
        elif self.mode == 4:
            output = self._blue_silhouette(frame, pose_result, box)
        elif self.mode == 5:
            output = self._glitch_study(frame, box)
        else:
            output = self._layered_collage(frame, box, pose_result)

        if self.show_tracking:
            self._draw_tracking(output, hand_result, face_result, pose_result)

        self._draw_hud(output, self.last_gesture)
        return output

    def _red_pixel_window(self, frame, face_box):
        out = frame.copy()
        h, w = out.shape[:2]
        crop = _pixelate(_face_crop(frame, face_box), 18)
        card_w, card_h = int(w * 0.44), int(h * 0.48)
        x = int(w * 0.49)
        y = int(h * 0.15)
        x = min(max(12, x), w - card_w - 12)
        y = min(max(12, y), h - card_h - 12)
        cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (30, 28, 230), -1)
        cv2.rectangle(out, (x + 8, y + 8), (x + card_w - 8, y + card_h - 8), (45, 45, 245), 2)
        inner_w, inner_h = int(card_w * 0.37), int(card_h * 0.66)
        crop = _cover(crop, inner_w, inner_h)
        ix, iy = x + (card_w - inner_w) // 2, y + 40
        out[iy:iy + inner_h, ix:ix + inner_w] = crop
        cv2.rectangle(out, (ix - 2, iy - 2), (ix + inner_w + 2, iy + inner_h + 2), (70, 210, 245), 2)
        _text(out, "PIXEL SCAN / 01", x + 18, y + card_h - 16, 0.48, (250, 245, 225), 1)
        _text(out, "VISIONFX", x + card_w - 110, y + card_h - 16, 0.42, (245, 245, 245), 1)
        return out

    def _purple_texture(self, frame, face_box):
        out = frame.copy()
        h, w = out.shape[:2]
        card_w, card_h = int(w * 0.39), int(h * 0.57)
        x, y = int(w * 0.57), int(h * 0.10)
        x = min(x, w - card_w - 10)
        y = min(y, h - card_h - 10)
        background = self._purple
        if self._abstract is not None:
            back = _cover(self._abstract, card_w, card_h)
            # Violet tint over the forest photograph for the purple-panel look.
            tint = np.full_like(back, (105, 35, 125))
            background = cv2.addWeighted(back, 0.60, tint, 0.40, 0)
        else:
            background = _cover(self._purple, card_w, card_h)
        out[y:y + card_h, x:x + card_w] = background
        cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (190, 135, 235), 2)
        crop = _cover(_face_crop(frame, face_box), int(card_w * 0.64), int(card_h * 0.72))
        ix, iy = x + (card_w - crop.shape[1]) // 2, y + int(card_h * 0.13)
        _alpha_blend(out, crop, ix, iy, 0.78)
        _text(out, "CHROMA / STUDY 02", x + 14, y + card_h - 16, 0.46, (245, 235, 255), 1)
        return out

    def _editorial_cover(self, frame, face_box):
        out = frame.copy()
        h, w = out.shape[:2]
        # Red paper layer behind the white cover echoes the moving stack in the clip.
        red_w, red_h = int(w * 0.39), int(h * 0.62)
        rx, ry = int(w * 0.08), int(h * 0.17)
        cv2.rectangle(out, (rx, ry), (rx + red_w, ry + red_h), (30, 25, 220), -1)

        cw, ch = int(w * 0.37), int(h * 0.70)
        x, y = int(w * 0.17), int(h * 0.09)
        x, y = min(x, w - cw - 8), min(y, h - ch - 8)
        cv2.rectangle(out, (x, y), (x + cw, y + ch), (246, 246, 241), -1)
        cv2.rectangle(out, (x, y), (x + cw, y + ch), (25, 25, 25), 1)
        _text(out, "VISIONFX", x + 16, y + 32, 0.78, (15, 15, 15), 2)
        _text(out, "LIVE PORTRAIT / VOL. 01", x + 17, y + 52, 0.31, (70, 70, 70), 1)
        iw, ih = int(cw * 0.69), int(ch * 0.60)
        crop = _cover(frame, iw, ih)
        ix, iy = x + (cw - iw) // 2, y + 72
        out[iy:iy + ih, ix:ix + iw] = crop
        cv2.rectangle(out, (ix, iy), (ix + iw, iy + ih), (25, 25, 25), 1)
        # Barcode and edition marks.
        bx, by = x + 17, y + ch - 39
        for i in range(27):
            bw = 1 if i % 3 else 3
            cv2.line(out, (bx, by), (bx, by + 20), (15, 15, 15), bw)
            bx += 4
        _text(out, "INTERACTIVE IMAGE / 2026", x + 140, y + ch - 17, 0.30, (25, 25, 25), 1)
        return out

    def _blue_silhouette(self, frame, pose_result, face_box):
        h, w = frame.shape[:2]
        if self._blue is not None:
            background = _cover(self._blue, w, h)
        else:
            background = _cover(self._purple, w, h)
            background = cv2.applyColorMap(background, cv2.COLORMAP_OCEAN)
        # Darken the photograph into a deep blue editorial backdrop.
        background = cv2.convertScaleAbs(background, alpha=0.78, beta=-12)
        masks = getattr(pose_result, "segmentation_masks", None) if pose_result else None
        if masks:
            # MediaPipe may expose a single-channel mask as HxWx1. Normalize
            # it to HxW before adding the color-channel dimension for blending.
            mask = np.asarray(masks[0].numpy_view(), dtype=np.float32).squeeze()
            if mask.shape[:2] != (h, w):
                mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_LINEAR)
            mask = np.clip(mask, 0.0, 1.0)
            # Keep the person as a clean near-black silhouette over the blue photo.
            silhouette = np.zeros_like(frame)
            silhouette[:] = (6, 7, 10)
            alpha = np.expand_dims(np.clip((mask - 0.22) / 0.55, 0, 1), axis=2)
            out = (silhouette * alpha + background * (1 - alpha)).astype(np.uint8)
        else:
            # Fallback is the photographic backplate; no fake segmentation is claimed.
            out = background
            _text(out, "POSE MODEL NOT READY", 30, h - 34, 0.55, (220, 230, 240), 1)
        # A small live inset keeps the camera subject visible while the silhouette renders.
        inset_w, inset_h = int(w * 0.23), int(h * 0.25)
        inset = _cover(frame, inset_w, inset_h)
        x, y = w - inset_w - 22, 22
        out[y:y + inset_h, x:x + inset_w] = inset
        cv2.rectangle(out, (x, y), (x + inset_w, y + inset_h), (90, 205, 245), 2)
        _text(out, "AFTERIMAGE / 04", 24, 42, 0.62, (230, 240, 250), 1)
        return out

    def _glitch_study(self, frame, face_box):
        h, w = frame.shape[:2]
        b, g, r = cv2.split(frame)
        shift = max(3, w // 100)
        r = np.roll(r, shift, axis=1)
        b = np.roll(b, -shift, axis=0)
        out = cv2.merge((b, g, r))
        # Horizontal digital scan lines and a subtle dark vignette.
        out[::5] = (out[::5].astype(np.float32) * 0.70).astype(np.uint8)
        crop = _pixelate(_face_crop(frame, face_box), 28)
        card_w, card_h = int(w * 0.34), int(h * 0.42)
        x, y = int(w * 0.57), int(h * 0.28)
        crop = _cover(crop, card_w - 16, card_h - 42)
        if self._glitch_texture is not None:
            texture = _cover(self._glitch_texture, card_w, card_h)
            out[y:y + card_h, x:x + card_w] = cv2.addWeighted(texture, 0.35, out[y:y + card_h, x:x + card_w], 0.65, 0)
        else:
            cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (10, 10, 20), -1)
        out[y + 30:y + 30 + crop.shape[0], x + 8:x + 8 + crop.shape[1]] = crop
        cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (0, 235, 255), 2)
        _text(out, "SIGNAL ERROR / 05", x + 12, y + 20, 0.44, (0, 235, 255), 1)
        return out

    def _layered_collage(self, frame, face_box, pose_result):
        out = self._red_pixel_window(frame, face_box)
        # Purple tile, offset so all three layers remain visible.
        h, w = out.shape[:2]
        tile_w, tile_h = int(w * 0.28), int(h * 0.35)
        tile = _cover(self._purple, tile_w, tile_h)
        _alpha_blend(out, tile, int(w * 0.68), int(h * 0.08), 0.88)
        cv2.rectangle(out, (int(w * 0.68), int(h * 0.08)),
                      (int(w * 0.68) + tile_w, int(h * 0.08) + tile_h), (205, 155, 255), 2)
        # Editorial card sits in front, as a layered poster stack.
        card_w, card_h = int(w * 0.25), int(h * 0.47)
        x, y = int(w * 0.10), int(h * 0.39)
        cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (245, 245, 239), -1)
        crop = _cover(frame, card_w - 22, card_h - 88)
        out[y + 48:y + 48 + crop.shape[0], x + 11:x + 11 + crop.shape[1]] = crop
        cv2.rectangle(out, (x, y), (x + card_w, y + card_h), (20, 20, 20), 1)
        _text(out, "VISION / 07", x + 12, y + 28, 0.42, (15, 15, 15), 1)
        return out

    def _draw_tracking(self, out, hand_result, face_result, pose_result):
        h, w = out.shape[:2]
        box = _face_box(face_result, w, h)
        _brackets(out, box, (80, 255, 95), 2, 24)
        if face_result and getattr(face_result, "face_landmarks", None):
            points = face_result.face_landmarks[0]
            for idx in FACE_DOTS:
                if idx < len(points):
                    p = points[idx]
                    cv2.circle(out, (int(p.x * w), int(p.y * h)), 3, (30, 190, 255), -1, cv2.LINE_AA)
            oval = []
            for idx in FACE_OVAL:
                if idx < len(points):
                    p = points[idx]
                    oval.append((int(p.x * w), int(p.y * h)))
            if len(oval) > 2:
                cv2.polylines(out, [np.asarray(oval, dtype=np.int32)], True, (40, 190, 255), 1, cv2.LINE_AA)
        hands = getattr(hand_result, "hand_landmarks", []) if hand_result else []
        for hand in hands:
            coords = [(int(p.x * w), int(p.y * h)) for p in hand]
            xs, ys = [p[0] for p in coords], [p[1] for p in coords]
            hand_box = (max(0, min(xs) - 8), max(0, min(ys) - 8),
                        min(w - 1, max(xs) + 8), min(h - 1, max(ys) + 8))
            _brackets(out, hand_box, (70, 245, 110), 1, 13)
            for a, b in HAND_CONNECTIONS:
                cv2.line(out, coords[a], coords[b], (70, 245, 160), 2, cv2.LINE_AA)
            for px, py in coords:
                cv2.circle(out, (px, py), 3, (30, 240, 255), -1, cv2.LINE_AA)
        # Pose skeleton is only a small accent, not a full noisy stick figure.
        if pose_result and getattr(pose_result, "pose_landmarks", None):
            landmarks = pose_result.pose_landmarks[0]
            for idx in (11, 12, 13, 14, 15, 16, 23, 24):
                if idx < len(landmarks) and landmarks[idx].visibility > 0.5:
                    p = landmarks[idx]
                    cv2.circle(out, (int(p.x * w), int(p.y * h)), 4, (255, 210, 80), -1, cv2.LINE_AA)

    def _draw_hud(self, out, gesture):
        h, w = out.shape[:2]
        # Top-left label and a slim bottom information bar.
        cv2.rectangle(out, (12, 12), (min(w - 12, 286), 66), (8, 10, 16), -1)
        cv2.rectangle(out, (12, 12), (min(w - 12, 286), 66), (70, 180, 225), 1)
        _text(out, "VISIONFX  /  LIVE VISUALS", 24, 34, 0.48, (245, 245, 245), 1)
        _text(out, f"PRESET {self.mode + 1:02d}  -  {EFFECT_NAMES[self.mode]}", 24, 54, 0.37, (155, 220, 245), 1)
        bar_y = h - 34
        cv2.rectangle(out, (0, bar_y), (w, h), (8, 10, 16), -1)
        _text(out, f"HAND: {gesture}", 14, h - 12, 0.40, (100, 240, 150), 1)
        _text(out, "1-7 PRESETS   N NEXT   P PREV   A AUTO   T TRACK   H HELP   S SAVE   Q QUIT",
              190, h - 12, 0.38, (225, 225, 225), 1)
        if self.auto_cycle:
            _text(out, "AUTO", w - 75, 30, 0.55, (0, 230, 255), 2)
        if self.show_help:
            panel_w, panel_h = min(310, w - 24), 118
            x, y = w - panel_w - 14, 78
            panel = out[y:y + panel_h, x:x + panel_w]
            if panel.shape[:2] == (panel_h, panel_w):
                shade = np.full_like(panel, (14, 16, 22))
                cv2.addWeighted(shade, 0.76, panel, 0.24, 0, panel)
                cv2.rectangle(out, (x, y), (x + panel_w, y + panel_h), (80, 100, 120), 1)
                _text(out, "GESTURE SHORTCUTS", x + 12, y + 22, 0.43, (220, 235, 245), 1)
                _text(out, "OPEN PALM  -  NEXT PRESET", x + 12, y + 46, 0.36, (180, 230, 190), 1)
                _text(out, "PEACE      -  PREVIOUS", x + 12, y + 66, 0.36, (180, 230, 190), 1)
                _text(out, "FIST       -  LIVE TRACK", x + 12, y + 86, 0.36, (180, 230, 190), 1)
                _text(out, "THUMBS UP  -  AUTO CYCLE", x + 12, y + 106, 0.36, (180, 230, 190), 1)
