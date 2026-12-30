"""User-requested deferral of complex flame image checks; no runtime policy."""
import os
import re

REASON = 'Flammensymbol auf Benutzerwunsch zurueckgestellt; keine bestandene Pruefung.'


def flame_tests_deferred():
    return os.environ.get('RUN_DEFERRED_FLAME_TESTS') != '1'


def partition_flame_cases(cases):
    active, deferred = [], []
    for case in cases:
        if flame_tests_deferred() and re.search(r'\b(?:flamm\w*|flame\w*)\b',case.get('description',''),re.I):
            deferred.append(dict(variant=case.get('variant',case.get('name','')),status='deferred',reason=REASON))
        else:
            active.append(case)
    return active,deferred
