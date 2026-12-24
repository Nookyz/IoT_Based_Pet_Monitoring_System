FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY requirements.txt .
# Cat detection model, Apache-2.0: docs/architecture/decisions/0002-cat-detection-model.md
# The directory is created first: --chmod would also apply to it and make it unreadable.
RUN mkdir /models
ADD --chmod=644 --checksum=sha256:9cbac6b11ce34a03034e4d5a24cfac5f18632fd6761d1311dd640232088d7fee \
    https://huggingface.co/onnx-community/rfdetr_nano-ONNX/resolve/eae21cee0687a91bcf9fa071605c48d7705d2d91/onnx/model.onnx \
    /models/rfdetr_nano.onnx
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
USER nobody
CMD ["python", "-m", "app.main"]
