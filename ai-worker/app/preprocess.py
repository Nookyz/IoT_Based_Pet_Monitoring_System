"""Turn a camera frame into the small blurred grayscale image the detector compares."""

import cv2
import numpy as np


def prepare(frame: np.ndarray, width: int, blur_kernel: int) -> np.ndarray:
    """Scale a BGR or grayscale frame down to `width`, make it gray and blur it. A narrower frame is not enlarged."""
    if frame.shape[1] > width:
        height = max(1, round(frame.shape[0] * width / frame.shape[1]))
        frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    if frame.ndim == 3:
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(frame, (blur_kernel, blur_kernel), 0)
