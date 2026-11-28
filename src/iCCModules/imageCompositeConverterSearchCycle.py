"""Bounded interleaving of exploration and incumbent refinement."""
import time


class SearchCycle:
    def __init__(self, *, clock=time.monotonic, seconds=.75, proposals=12):
        self.clock, self.seconds, self.limit = clock, seconds, proposals
        self.phase = 'free'
        self.started = clock()
        self.proposals = 0
        self.switches = 0

    def next(self, *, has_incumbent):
        now = self.clock()
        if has_incumbent and (self.proposals >= self.limit or now-self.started >= self.seconds):
            self.phase = 'local' if self.phase == 'free' else 'free'
            self.started = now
            self.proposals = 0
            self.switches += 1
        self.proposals += 1
        return self.phase
