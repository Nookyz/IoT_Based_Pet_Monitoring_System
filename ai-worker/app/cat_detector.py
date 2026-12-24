"""Finds cats with RF-DETR Nano on OpenCV. The choice is explained in docs/architecture/decisions/0002-cat-detection-model.md."""

import threading

import cv2
import numpy as np

from app.config import CatConfig, ConfigError

INPUT_SIZE = 384
# Index of "cat" among the COCO category ids, which are the outputs of this model.
_CAT = 17
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
# More threads make one look faster but take the CPU from the other services.
_THREADS = 2


def to_input(frame: np.ndarray) -> np.ndarray:
    """Turn a BGR frame into the model input: RGB, stretched to a square, normalized, channels first."""
    rgb = cv2.cvtColor(cv2.resize(frame, (INPUT_SIZE, INPUT_SIZE)), cv2.COLOR_BGR2RGB)
    normalized = (rgb.astype(np.float32) / 255 - _MEAN) / _STD
    return normalized.transpose(2, 0, 1)[None]


def cat_score(logits: np.ndarray) -> float:
    """Return the best cat score (0..1) over all boxes. The shape of logits is (1, boxes, classes)."""
    return float(1 / (1 + np.exp(-logits[0, :, _CAT].max())))


class CatDetector:
    """One model shared by all cameras. It takes one frame at a time, which also limits the CPU load."""

    def __init__(self, config: CatConfig) -> None:
        self._threshold = config.threshold
        self._lock = threading.Lock()
        cv2.setNumThreads(_THREADS)
        try:
            self._net = cv2.dnn.readNetFromONNX(config.model_path)
        except cv2.error:
            raise ConfigError(f"CAT_MODEL_PATH: cannot load a model from {config.model_path!r}") from None

    def find(self, frame: np.ndarray) -> float | None:
        """Return the score of the most certain cat, or None if there is no cat."""
        image = to_input(frame)
        with self._lock:
            self._net.setInput(image)
            score = cat_score(self._net.forward("logits"))
        return score if score >= self._threshold else None
