"""Foreground overlap with a narrow transition for uncertain raster pixels."""
from __future__ import annotations


def foreground_overlap(reference_contrast, output_contrast, *, normalized_mse,
                       foreground_mse, edge_alignment):
    """Return effective and diagnostic binary IoU, without moving either image.

    JPEG noise and antialiasing make a hard cutoff at contrast 25 unstable:
    otherwise identical fills at 25 and 26 would have zero binary overlap.
    Only contrasts 15..35 receive partial membership; strong foreground and
    background stay 1 and 0. A squared-membership Jaccard score prevents
    two nearly identical uncertain intensities from dividing by a tiny
    membership. Strong binary masks retain ordinary IoU; missing objects
    and displacement still lose intersection without any spatial dilation.
    Contrast is the maximum channel distance from the *source's* background.
    Graded overlap can improve the binary score only when the pixel and edge
    checks already meet the existing preferred-quality targets. Ordinary
    candidates keep the binary score; a pale fill cannot hide structural loss.
    """
    import numpy as np

    a = np.clip((reference_contrast - 15.) / 20., 0., 1.)
    b = np.clip((output_contrast - 15.) / 20., 0., 1.)
    intersection = float((a*b).sum())
    union = float((a*a+b*b).sum())-intersection
    graded = intersection/union if union else 1.
    ma, mb = reference_contrast > 25, output_contrast > 25
    binary_union = int(np.count_nonzero(ma | mb))
    binary = float(np.count_nonzero(ma & mb) / binary_union) if binary_union else 1.
    close_raster_match = (normalized_mse <= .0005 and foreground_mse <= .005
                          and edge_alignment >= .90)
    return (max(graded, binary) if close_raster_match else binary), binary
