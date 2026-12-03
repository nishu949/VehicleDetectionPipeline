"""
color_classifier.py
-------------------
Secondary classification step: decides the colour of a vehicle from its
CROPPED bounding box (as the assignment requires).

Method (simple HSV heuristic, runs on CPU):
  1. Keep only the car body (skip roof/windshield and the road edge).
  2. If enough pixels are strongly coloured, name the most common hue.
  3. Otherwise the car is neutral, so decide Black / Grey / White by the
     median brightness.
"""

import cv2
import numpy as np

# ---- Tunable thresholds (OpenCV HSV: H 0-179, S 0-255, V 0-255) ----
MIN_SATURATION = 90       # a pixel counts as "colourful" above this
MIN_VALUE = 70            # ...and must not be too dark
COLOURFUL_SHARE = 0.25    # share of colourful pixels needed to name a colour
BLACK_BELOW = 70          # median brightness below this -> Black
WHITE_ABOVE = 170         # median brightness above this -> White

# Hue ranges checked in order (upper limit is exclusive)
HUE_NAMES = [
    ("Orange", 25),
    ("Yellow", 35),
    ("Green", 85),
    ("Blue", 130),
]


def _name_from_hue(hue_values):
    """Return the most common colour name among the given hue values."""
    conditions = [(hue_values < 10) | (hue_values > 170)]
    names = ["Red"]

    lower = 10
    for name, upper in HUE_NAMES:
        conditions.append((hue_values >= lower) & (hue_values < upper))
        names.append(name)
        lower = upper

    labels = np.select(conditions, names, default="Other")
    values, counts = np.unique(labels, return_counts=True)
    return str(values[counts.argmax()])


def classify_color(vehicle_image):
    """Return a colour name for a cropped vehicle image (BGR)."""
    if vehicle_image is None or vehicle_image.size == 0:
        return "Unknown"

    h, w = vehicle_image.shape[:2]

    # Step 1: keep only the car body
    body = vehicle_image[int(h * 0.30): int(h * 0.80),
                         int(w * 0.15): int(w * 0.85)]
    if body.size == 0:
        return "Unknown"

    hsv = cv2.cvtColor(body, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    hue, sat, val = hsv[:, 0], hsv[:, 1], hsv[:, 2]

    # Step 2: strongly coloured pixels decide the colour
    colourful = (sat > MIN_SATURATION) & (val > MIN_VALUE)
    if colourful.mean() > COLOURFUL_SHARE:
        return _name_from_hue(hue[colourful])

    # Step 3: neutral car -> decide by median brightness
    brightness = np.median(val)
    if brightness < BLACK_BELOW:
        return "Black"
    if brightness > WHITE_ABOVE:
        return "White"
    return "Grey"