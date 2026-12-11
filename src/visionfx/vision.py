"""MediaPipe Tasks wrappers for live hand, face and pose tracking."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Optional

import cv2
import mediapipe as mp


class VisionTrackers:
    def __init__(self, model_paths: dict[str, Path]):
        self.hand = None
        self.face = None
        self.pose = None
        self.messages: list[str] = []
        self._last_timestamp_ms = 0

        BaseOptions = mp.tasks.BaseOptions
        RunningMode = mp.tasks.vision.RunningMode

        if model_paths["hand"].is_file():
            try:
                options = mp.tasks.vision.HandLandmarkerOptions(
                    base_options=BaseOptions(model_asset_path=str(model_paths["hand"])),
                    running_mode=RunningMode.VIDEO,
                    num_hands=2,
                    min_hand_detection_confidence=0.45,
                    min_hand_presence_confidence=0.45,
                    min_tracking_confidence=0.45,
                )
                self.hand = mp.tasks.vision.HandLandmarker.create_from_options(options)
            except Exception as exc:
                self.messages.append(f"Hand tracker unavailable: {exc}")
        else:
            self.messages.append("Hand model missing. Run setup_only.bat or tools/download_assets.py.")

        if model_paths["face"].is_file():
            try:
                options = mp.tasks.vision.FaceLandmarkerOptions(
                    base_options=BaseOptions(model_asset_path=str(model_paths["face"])),
                    running_mode=RunningMode.VIDEO,
                    num_faces=1,
                    min_face_detection_confidence=0.45,
                    min_face_presence_confidence=0.45,
                    min_tracking_confidence=0.45,
                    output_face_blendshapes=False,
                )
                self.face = mp.tasks.vision.FaceLandmarker.create_from_options(options)
            except Exception as exc:
                self.messages.append(f"Face tracker unavailable: {exc}")
        else:
            self.messages.append("Face model missing. Run setup_only.bat or tools/download_assets.py.")

        if model_paths["pose"].is_file():
            try:
                options = mp.tasks.vision.PoseLandmarkerOptions(
                    base_options=BaseOptions(model_asset_path=str(model_paths["pose"])),
                    running_mode=RunningMode.VIDEO,
                    num_poses=1,
                    min_pose_detection_confidence=0.45,
                    min_pose_presence_confidence=0.45,
                    min_tracking_confidence=0.45,
                    output_segmentation_masks=True,
                )
                self.pose = mp.tasks.vision.PoseLandmarker.create_from_options(options)
            except Exception as exc:
                self.messages.append(f"Pose tracker unavailable: {exc}")
        else:
            self.messages.append("Pose model missing. Run setup_only.bat or tools/download_assets.py.")

    def process(self, frame_bgr):
        """Run available trackers on a BGR OpenCV frame."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self._last_timestamp_ms = max(self._last_timestamp_ms + 1, int(time.perf_counter() * 1000))
        timestamp = self._last_timestamp_ms

        hand_result = self.hand.detect_for_video(mp_image, timestamp) if self.hand else None
        face_result = self.face.detect_for_video(mp_image, timestamp) if self.face else None
        pose_result = self.pose.detect_for_video(mp_image, timestamp) if self.pose else None
        return hand_result, face_result, pose_result

    def close(self):
        for task in (self.hand, self.face, self.pose):
            if task is not None:
                try:
                    task.close()
                except Exception:
                    pass
