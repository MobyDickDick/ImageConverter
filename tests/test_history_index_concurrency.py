"""Foreground and background workers can open a new history together."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from src.imageConverterHistoryIndex import HistoryIndex


def test_concurrent_initialization_preserves_every_workers_observation(tmp_path):
    for attempt in range(3):
        path = tmp_path/f'history-{attempt}.sqlite'
        ready = Barrier(6)

        def publish(number):
            ready.wait(timeout=5)
            with HistoryIndex(path) as history:
                history.add('source', f'job-{number}', 1, dict(
                    svg=f'<svg width="20" height="20"><circle cx="10" cy="10" r="{number+1}"/></svg>'))

        with ThreadPoolExecutor(max_workers=6) as workers:
            list(workers.map(publish, range(6)))
        with HistoryIndex(path) as history:
            observations = list(history.observations('source'))
            assert {row['job_id'] for row in observations} == {f'job-{i}' for i in range(6)}
            assert len(observations) == 6
