"""Seeded 20% exploration and 80% refinement once an incumbent exists."""
import random


class SearchCycle:
    def __init__(self, *, rng=None):
        self.rng = rng if rng is not None else random.Random(0)
        self.phase = 'free'
        self.proposals = 0
        self.switches = 0
        self.local_streak = 0

    def next(self, *, has_incumbent, template=False):
        phase = 'free' if (not has_incumbent or self.rng.random() < .2) else 'local'
        if phase != self.phase:
            self.switches += 1
        self.phase = phase
        self.local_streak = self.local_streak+1 if phase == 'local' else 0
        self.proposals += 1
        return self.phase
