"""Seeded exploration: one independent proposal in five on average."""
import random


class SearchCycle:
    def __init__(self, *, rng=None):
        self.rng = rng if rng is not None else random.Random(0)
        self.phase = 'free'
        self.proposals = 0
        self.switches = 0

    def next(self, *, has_incumbent):
        phase = 'free' if not has_incumbent or self.rng.random() < .2 else 'local'
        if phase != self.phase:
            self.switches += 1
        self.phase = phase
        self.proposals += 1
        return self.phase
