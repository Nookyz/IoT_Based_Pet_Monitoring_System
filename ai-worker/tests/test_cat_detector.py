import numpy as np
import pytest

from app.cat_detector import INPUT_SIZE, CatDetector, cat_score, to_input
from app.config import CatConfig, ConfigError


def logits(cat: float, dog: float = -10.0) -> np.ndarray:
    values = np.full((1, 300, 91), -10.0, dtype=np.float32)
    values[0, 5, 17] = cat
    values[0, 6, 18] = dog
    return values


def test_input_is_a_normalized_rgb_square() -> None:
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[:, :, 2] = 255  # pure red in BGR

    image = to_input(frame)

    assert image.shape == (1, 3, INPUT_SIZE, INPUT_SIZE)
    assert image.dtype == np.float32
    assert image[0, :, 0, 0] == pytest.approx([(1 - 0.485) / 0.229, -0.456 / 0.224, -0.406 / 0.225], abs=1e-4)


def test_score_is_the_best_cat_and_ignores_other_animals() -> None:
    assert cat_score(logits(cat=0.0)) == pytest.approx(0.5)
    assert cat_score(logits(cat=-10.0, dog=10.0)) < 0.001


def test_threshold_decides_what_is_a_cat(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeNet:
        result = logits(cat=0.0)

        def setInput(self, image: np.ndarray) -> None:
            pass

        def forward(self, name: str) -> np.ndarray:
            assert name == "logits"
            return self.result

    monkeypatch.setattr("app.cat_detector.cv2.dnn.readNetFromONNX", lambda path: FakeNet())
    frame = np.zeros((48, 64, 3), dtype=np.uint8)

    assert CatDetector(CatConfig(threshold=0.4)).find(frame) == pytest.approx(0.5)
    assert CatDetector(CatConfig(threshold=0.6)).find(frame) is None


def test_a_missing_model_is_a_configuration_error() -> None:
    with pytest.raises(ConfigError, match="CAT_MODEL_PATH"):
        CatDetector(CatConfig(model_path="no-such-model.onnx"))
