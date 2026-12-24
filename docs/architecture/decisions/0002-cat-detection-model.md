# 0002: Cat detection with RF-DETR Nano on OpenCV

Date: 2026-12-24. Status: accepted.

## Context

The AI worker reports motion only. The first goal is to detect cats, the later one to recognize the owner's own cat by
name. There is no GPU, the model must be replaceable and its license must not restrict the project.

## Decision

- Use RF-DETR Nano (Apache-2.0, 384x384 input), trained on COCO, which already has a `cat` class. No training is needed.
- Run it with the OpenCV DNN module that the worker already has. No new Python dependency.
- Run it only while there is motion, not on every frame.
- Keep it behind a small interface, so that another model can replace it.

## Measurements

COCO val2017: all 184 images with a cat, 100 with a dog and no cat, 200 with neither. A picture counts as "cat" when the
best cat score is at least 0.5. "Dark" is the same cat pictures made gray, half as bright and strongly compressed. It
only imitates a night camera. Time is one picture in the worker container limited to 2 CPUs, with 2 threads, on a
development PC.

| Model | License | Cats found | Dark | Dogs taken for cats | Time | File |
|---|---|---|---|---|---|---|
| YOLOX-Tiny | Apache-2.0 | 78% | 56% | 4 of 100 | 28 ms | 20 MB |
| YOLOX-S | Apache-2.0 | 88% | 57% | 3 of 100 | 109 ms | 36 MB |
| D-FINE-S | Apache-2.0 | 93% | 78% | 2 of 100 | 136 ms | 42 MB |
| **RF-DETR Nano** | Apache-2.0 | 92% | 84% | 2 of 100 | 132 ms | 108 MB |
| RF-DETR Small | Apache-2.0 | 93% | 86% | 1 of 100 | 253 ms | 115 MB |

YOLOX-Nano and D-FINE-N were also measured and found clearly fewer cats at this threshold (67% and 28%). None of the
models saw a cat in the 200 other pictures.

Accuracy of the D-FINE and RF-DETR models was measured with ONNX Runtime. For RF-DETR Nano, OpenCV gave the same scores
on 61 pictures (largest difference 0.00005). The RF-DETR Small time is from ONNX Runtime, the others from OpenCV.

## Why not Ultralytics YOLO

Ultralytics YOLO, including models trained with it, is AGPL-3.0: a project that uses it has to be published under
AGPL-3.0 or needs a paid license. It was not measured.

## Consequences

- The model file (108 MB) is not committed. The image build downloads a pinned revision and checks its SHA-256.
- Input must be normalized with the ImageNet mean and deviation, although the published preprocessor file says
  otherwise. Without it only 84% of the cats were found.
- One analysed frame costs about 130 ms on 2 CPUs. The speed on the real server and the accuracy on the real camera are
  unknown.
- COCO photos are not home camera video. The threshold must be tuned on real footage.

## Recognizing one's own cat

This is a separate, later step: the detector finds a cat and cuts it out, then a second small model compares the cut-out
with photos of known cats. The detector does not have to be trained again. Until then the
frontend shows the name of the pet in `cat` events when exactly one pet is registered.
