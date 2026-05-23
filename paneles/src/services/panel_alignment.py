import numpy as np


def group_panels_by_column(paneles, x_threshold=80):

    columns = []

    for box in paneles:

        x_center = (box[0] + box[2]) / 2

        added = False

        for col in columns:

            col_center = np.mean([(b[0]+b[2])/2 for b in col])

            if abs(x_center - col_center) < x_threshold:

                col.append(box)
                added = True
                break

        if not added:
            columns.append([box])

    return columns


def align_column(column):

    column = sorted(column, key=lambda b: b[1])

    x1_mean = int(np.mean([b[0] for b in column]))
    x2_mean = int(np.mean([b[2] for b in column]))

    aligned = []

    for x1,y1,x2,y2 in column:

        aligned.append((x1_mean, y1, x2_mean, y2))

    return aligned


def align_panels(paneles):

    columns = group_panels_by_column(paneles)

    aligned = []

    for column in columns:

        aligned.extend(align_column(column))

    return aligned