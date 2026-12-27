# Pilot 94 segmentation labels

Source: Roboflow `fabric-defect-seg`, version 1, exported 2026-12-27 (YOLOv11 export, `fabric-defect-seg-v1-yolov11-94.zip`).

- 94 images / 120 masks
- 100% train; no augmentation
- Per-class image counts: Vertical 20, hole 19, horizontal 18, lines 20, stain 17
- Per-class mask rows: Vertical 23, hole 19, horizontal 18, lines 31, stain 29

## Excluded exceptions

Six exception images were excluded from this pilot set and are held for redraw:
hole__13, horizontal__21, horizontal__24, stain__267, stain__320, stain__92.

## Known raw-export quirk: four 5-value bbox rows

Four tiny masks are stored as 5-value bbox rows (`class cx cy w h`) in the raw export:
hole__15, hole__40, lines__line_2018-10-10-11_28_45-435211, stain__301.
Label files were not edited; the raw export is preserved as-is.

## Layout and images

- `labels/` - 94 raw YOLO segmentation `.txt` label files
- `data.yaml` - raw Roboflow v1 dataset YAML for the 5 classes

Images live in Roboflow/dataset, not git; no images are committed in this directory.
