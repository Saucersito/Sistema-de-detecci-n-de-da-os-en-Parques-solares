from ensemble_boxes import weighted_boxes_fusion


def apply_wbf(boxes, width, height):

    if len(boxes) == 0:
        return []

    boxes_norm = []
    scores = []
    labels = []

    for x1,y1,x2,y2 in boxes:

        boxes_norm.append([
            x1/width,
            y1/height,
            x2/width,
            y2/height
        ])

        scores.append(1.0)
        labels.append(0)

    boxes_wbf, scores, labels = weighted_boxes_fusion(
        [boxes_norm],
        [scores],
        [labels],
        iou_thr=0.55,
        skip_box_thr=0.0
    )

    final_boxes = []

    for box in boxes_wbf:

        x1 = int(box[0] * width)
        y1 = int(box[1] * height)
        x2 = int(box[2] * width)
        y2 = int(box[3] * height)

        final_boxes.append((x1,y1,x2,y2))

    return final_boxes