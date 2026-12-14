# TrueSide AI V5 — CIFAKE training + GenImage independent test

This add-on fine-tunes the existing Mirage-Photo-Classifier on **CIFAKE only** and evaluates the saved checkpoint on **GenImage only**. GenImage is not used for training, validation, threshold tuning, or model selection in this workflow.

## Prepare datasets

Download CIFAKE and GenImage from their official dataset pages or approved repositories and follow their licenses and terms. Extract them locally; the scripts do not silently download large datasets.

Expected CIFAKE structure: `dataset/CIFAKE/train/REAL`, `train/FAKE`, `test/REAL`, and `test/FAKE`. For GenImage, keep class folders named `nature`/`real` or `ai`/`fake`.

## Install dependencies

```bash
pip install -r requirements.txt
```

A CUDA-enabled PyTorch build is recommended. CPU mode works but is much slower. On a 4 GB GPU start with batch size 1 or 2.

## Train on CIFAKE

```bash
python training/train_cifake.py --data dataset/CIFAKE --epochs 2 --batch-size 2 --grad-accum 4
```

## Independent GenImage test

```bash
python training/evaluate_genimage.py --data dataset/GenImage --model training/checkpoints/trueside-cifake-mirage --batch-size 2
```

The result is saved to `training/results/genimage_independent_test.json` with accuracy, per-class precision/recall/F1, macro-F1 and confusion matrix. Report only measured metrics from the generated JSON; do not invent accuracy values.

The model is a research aid, not proof of authenticity. Compression, editing, unknown generators and dataset bias can affect results.
