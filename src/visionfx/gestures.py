"""Simple gesture classification from MediaPipe 21-point hand landmarks."""

from typing import Sequence


def _finger_is_up(points: Sequence, tip: int, pip: int) -> bool:
    # In image coordinates, y becomes smaller toward the top of the frame.
    return float(points[tip].y) < float(points[pip].y) - 0.015


def classify_gesture(points: Sequence) -> str:
    """Return OPEN PALM, PEACE, FIST, THUMBS UP, POINT, or UNKNOWN.

    `points` is one MediaPipe hand landmark list. This intentionally uses
    broad geometric rules rather than an ML gesture classifier, so it stays
    lightweight and easy to modify.
    """
    if points is None or len(points) < 21:
        return "UNKNOWN"

    index_up = _finger_is_up(points, 8, 6)
    middle_up = _finger_is_up(points, 12, 10)
    ring_up = _finger_is_up(points, 16, 14)
    pinky_up = _finger_is_up(points, 20, 18)

    thumb_tip = points[4]
    thumb_ip = points[3]
    thumb_mcp = points[2]
    thumb_up = (
        float(thumb_tip.y) < float(thumb_ip.y) - 0.025
        and abs(float(thumb_tip.x) - float(thumb_mcp.x)) > 0.035
    )

    extended = (index_up, middle_up, ring_up, pinky_up)

    if all(extended) and thumb_up:
        return "OPEN PALM"
    if index_up and middle_up and not ring_up and not pinky_up:
        return "PEACE"
    if thumb_up and not any(extended):
        return "THUMBS UP"
    if index_up and not middle_up and not ring_up and not pinky_up:
        return "POINT"
    if not any(extended) and not thumb_up:
        return "FIST"
    return "UNKNOWN"
