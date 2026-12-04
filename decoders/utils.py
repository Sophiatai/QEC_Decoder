"""Shared OSD ordering: full precision, no rounding or tolerance."""
import numpy as np


def get_osd_order(llr, osd_sort='llr'):
    llr = np.asarray(llr, dtype=np.float64)
    if llr.ndim != 1 or not np.isfinite(llr).all():
        raise ValueError('Invalid LLR')
    if osd_sort == 'llr':
        score = llr
    elif osd_sort == 'abs':
        score = -np.abs(llr)
    else:
        raise ValueError('Unknown OSD sorting method')
    return np.argsort(score, kind='stable').astype(np.int64)
