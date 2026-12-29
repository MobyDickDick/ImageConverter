"""Prepared transport checks; no subprocess, renderer, sleep or timeout probe."""
from types import SimpleNamespace

import pytest

from src import imageConverterNativeEvaluation as evaluation


def immediate_transport(monkeypatch, respond):
    """Deliver ordinary completed replies without threads or worker processes."""
    class ImmediateThread:
        def __init__(self, *, target, args, daemon):
            self.target, self.args = target, args

        def start(self):
            self.target(*self.args)

    monkeypatch.setattr(evaluation, 'threading', SimpleNamespace(Thread=ImmediateThread))
    monkeypatch.setattr(evaluation, 'time', SimpleNamespace(monotonic=lambda: 1.))
    monkeypatch.setattr(evaluation, '_exchange', respond)


@pytest.mark.parametrize('status', ['ok', 'invalid', 'error'])
def test_completed_replies_remain_bound_to_their_request(monkeypatch, status):
    requests, starts = [], []
    process = object()
    context = dict(width=40, height=80, description='Ein Rechteck.')
    worker = evaluation.EvaluationWorker(context)

    def start():
        starts.append(True)
        worker.process = process

    def respond(actual_process, request, responses):
        assert actual_process is process
        requests.append(dict(request))
        responses.put(dict(id=request['id'], status=status, svg=request['svg']))

    monkeypatch.setattr(worker, '_start', start)
    immediate_transport(monkeypatch, respond)
    first = worker.evaluate('<svg id="first"/>', deadline=10.)
    second = worker.evaluate('<svg id="second"/>', deadline=10.)

    assert starts == [True]
    assert requests == [dict(id=1, svg='<svg id="first"/>', context=context),
                        dict(id=2, svg='<svg id="second"/>')]
    assert first == dict(id=1, status=status, svg='<svg id="first"/>')
    assert second == dict(id=2, status=status, svg='<svg id="second"/>')


def test_reply_for_another_request_is_rejected_and_worker_closed(monkeypatch):
    worker = evaluation.EvaluationWorker({})
    worker.process = object()
    closed = []
    monkeypatch.setattr(worker, 'close', lambda: closed.append(True))

    def respond(process, request, responses):
        responses.put(dict(id=request['id'] + 1, status='ok', svg='<svg/>'))

    immediate_transport(monkeypatch, respond)
    assert worker.evaluate('<svg/>', deadline=10.) == dict(status='error')
    assert closed == [True]


def test_unavailable_worker_is_an_error_and_does_not_publish_svg(monkeypatch):
    worker = evaluation.EvaluationWorker({})
    closed = []

    def unavailable():
        raise OSError('worker unavailable')

    monkeypatch.setattr(worker, '_start', unavailable)
    monkeypatch.setattr(worker, 'close', lambda: closed.append(True))
    monkeypatch.setattr(evaluation, 'time', SimpleNamespace(monotonic=lambda: 1.))
    assert worker.evaluate('<svg/>', deadline=10.) == dict(status='error')
    assert closed == [True]


def test_closing_job_owned_worker_releases_tree_once(monkeypatch):
    process = object()
    worker = evaluation.EvaluationWorker({})
    worker.process = process
    events = []
    worker.close_job = lambda: events.append('job closed')
    monkeypatch.setattr(evaluation, '_reap', lambda actual: events.append(('reaped', actual)))
    immediate_transport(monkeypatch, lambda *args: None)

    worker.close()
    worker.close()

    assert events == ['job closed', ('reaped', process)]
    assert worker.process is None and worker.close_job is None
