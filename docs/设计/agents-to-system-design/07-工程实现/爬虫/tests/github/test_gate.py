# -*- coding: utf-8 -*-
from arw_github.gate import evaluate_eligible


def test_gate_allows_aux():
    assert evaluate_eligible(kind="sdk", official_pending=False)["eligible"] is True


def test_gate_blocks_noise():
    r = evaluate_eligible(kind="noise")
    assert r["eligible"] is False
    assert r["skip_reason"] == "noise_forbidden"


def test_gate_blocks_official_pending():
    r = evaluate_eligible(official_pending=True)
    assert r["eligible"] is False
