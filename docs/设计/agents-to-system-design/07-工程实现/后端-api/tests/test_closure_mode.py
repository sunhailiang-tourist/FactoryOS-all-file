# -*- coding: utf-8 -*-
"""R5 closure_mode 单测（FD-CORR T-CORR-D0/D1 + 兼容旧 T-C*）。"""
from __future__ import annotations

import os

from app.features.projects.closure import (
    filter_units_for_closure,
    resolve_closure_mode,
    suggested_closure_from_ledger,
)


def test_t_corr_d1_default_slice() -> None:
    os.environ.pop("ARW_CLOSURE_DEFAULT", None)
    assert resolve_closure_mode(request_body=None, job_payload=None) == "slice"
    assert resolve_closure_mode(request_body={}, job_payload={"closure_mode": "nope"}) == "slice"


def test_t_corr_d0_progressive_alias() -> None:
    assert (
        resolve_closure_mode(
            request_body={"closure_mode": "progressive"},
            job_payload=None,
        )
        == "slice"
    )


def test_t_corr_d2_explicit_full() -> None:
    assert resolve_closure_mode(request_body={"closure_mode": "full"}, job_payload=None) == "full"


def test_env_closure_default_full_emergency() -> None:
    os.environ["ARW_CLOSURE_DEFAULT"] = "full"
    try:
        assert resolve_closure_mode(request_body=None, job_payload=None) == "full"
    finally:
        os.environ.pop("ARW_CLOSURE_DEFAULT", None)


def test_t_c2_request_overrides_payload() -> None:
    assert (
        resolve_closure_mode(
            request_body={"closure_mode": "slice"},
            job_payload={"closure_mode": "full"},
        )
        == "slice"
    )


def test_t_c3_slice_filter_verified_non_noop() -> None:
    units = [
        {"unit_id": "u1", "op_id": "View", "status": "unit_verified", "evidence": {"api_binding": {"mode": "local_replay"}}},
        {"unit_id": "u2", "op_id": "noop", "status": "unit_verified", "evidence": {"api_binding": {"mode": "noop"}}},
        {"unit_id": "u3", "op_id": "Save", "status": "unit_blocked", "evidence": {}},
    ]
    scoped = filter_units_for_closure(units, closure_mode="slice", slice_unit_ids=None)
    ids = {u["unit_id"] for u in scoped}
    assert ids == {"u1"}
    scoped2 = filter_units_for_closure(units, closure_mode="slice", slice_unit_ids=["u3"])
    assert [u["unit_id"] for u in scoped2] == ["u3"]


def test_suggested_closure() -> None:
    assert suggested_closure_from_ledger({"summary": {"suggested_closure": "slice"}}) == "slice"
    assert suggested_closure_from_ledger(None) == "unknown"
