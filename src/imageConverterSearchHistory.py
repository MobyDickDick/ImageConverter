"""All measured parameter vectors participate in subsequent proposals.

The append-only history is separate from the deliverable incumbent. Selection
weights favour lower loss without deleting unsuccessful trials or giving any
record zero probability. Weighted moments include every recorded observation.
"""
from bisect import bisect_right

import numpy as np


class SearchHistory:
    def __init__(self):
        self.rows = []
        self.weights = []
        self.total_weight = 0.
        self.weighted_sum = None

    def add(self, parameters, loss):
        values = np.asarray(parameters, dtype=float).copy()
        if (not np.isfinite(values).all() or not np.isfinite(loss) or loss < 0
                or (self.rows and values.shape != self.rows[0].shape)):
            raise ValueError('Invalid search observation')
        weight = 1. / (.01 + max(0., float(loss))) ** 2
        self.rows.append(values)
        self.total_weight += weight
        self.weights.append(self.total_weight)
        contribution = weight * values
        self.weighted_sum = contribution if self.weighted_sum is None else self.weighted_sum + contribution

    def draw(self, rng):
        index = min(len(self.rows)-1, bisect_right(self.weights, rng.random()*self.total_weight))
        return self.rows[index].copy()

    def proposal(self, rng):
        """Recombine observations with the quality-weighted complete history."""
        parent = self.draw(rng)
        donor = self.draw(rng)
        mean = self.weighted_sum / self.total_weight
        # The small aggregate step uses every trial, including poor branches;
        # stochastic donors retain access to individual historical solutions.
        return parent + .02*(mean-parent) + .05*(donor-parent)

    def __len__(self):
        return len(self.rows)
