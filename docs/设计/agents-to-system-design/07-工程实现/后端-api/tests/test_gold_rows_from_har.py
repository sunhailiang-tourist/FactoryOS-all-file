"""黄金样例须来自 HAR 真实响应；禁止编造行。"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.rea import (
    enrich_auto_gold_rows_from_har,
    extract_gold_rows_from_har,
    gold_from_har_observation,
)


def _har_with_response(tmp_path: Path, *, form_id: str, result_rows: list) -> Path:
    body_req = json.dumps({"FormId": form_id, "FieldKeys": "FNumber,FName"}, ensure_ascii=False)
    body_resp = json.dumps({"Result": result_rows}, ensure_ascii=False)
    har = {
        "log": {
            "version": "1.2",
            "creator": {"name": "t", "version": "1"},
            "entries": [
                {
                    "startedDateTime": "2026-10-23T10:00:00.000Z",
                    "time": 0,
                    "request": {
                        "method": "POST",
                        "url": "http://h/k3cloud/DynamicFormService.ExecuteBillQuery.common.kdsvc",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": len(body_req),
                        "postData": {"mimeType": "application/json", "text": body_req},
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {
                            "size": len(body_resp),
                            "mimeType": "application/json",
                            "text": body_resp,
                        },
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": len(body_resp),
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            ],
        }
    }
    path = tmp_path / "x.har"
    path.write_text(json.dumps(har, ensure_ascii=False), encoding="utf-8")
    return path


def test_extract_rows_from_execute_bill_query_shape(tmp_path):
    har = _har_with_response(
        tmp_path,
        form_id="BD_OPERATOR",
        result_rows=[["A001", "张三"], ["A002", "李四"], ["A003", "王五"]],
    )
    rows = extract_gold_rows_from_har(har, form_id="BD_OPERATOR", field_keys="FNumber,FName")
    assert len(rows) == 3
    assert rows[0]["raw"] == ["A001", "张三"]
    assert rows[0]["source"] == "har_response"


def test_no_response_text_yields_empty_rows(tmp_path):
    har = _har_with_response(tmp_path, form_id="BD_OPERATOR", result_rows=[])
    # 空 Result → 无样例
    path = tmp_path / "empty.har"
    raw = json.loads(har.read_text(encoding="utf-8"))
    raw["log"]["entries"][0]["response"]["content"]["text"] = ""
    path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    assert extract_gold_rows_from_har(path, form_id="BD_OPERATOR") == []


def test_gold_from_har_observation_fills_rows(tmp_path):
    har = _har_with_response(
        tmp_path,
        form_id="BD_OPERATOR",
        result_rows=[["A001", "张三"], ["A002", "李四"], ["A003", "王五"]],
    )
    draft = gold_from_har_observation(har, "BD_OPERATOR")
    assert draft is not None
    assert len(draft["rows"]) == 3
    assert draft["source"] == "auto_from_har_response"


def test_extract_rows_from_execute_bill_query_plain_array(tmp_path):
    """ExecuteBillQuery 常直接返回二维数组。"""
    body_req = json.dumps(
        {
            "FormId": "BD_OPERATOR",
            "FieldKeys": "FNumber,FName",
            "_arw_match": "execute_bill_query",
        },
        ensure_ascii=False,
    )
    body_resp = json.dumps([["A001", "张三"], ["A002", "李四"]], ensure_ascii=False)
    har = {
        "log": {
            "version": "1.2",
            "creator": {"name": "t", "version": "1"},
            "entries": [
                {
                    "startedDateTime": "2026-10-23T10:00:00.000Z",
                    "time": 0,
                    "request": {
                        "method": "POST",
                        "url": "http://h/k3cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.ExecuteBillQuery.common.kdsvc",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": len(body_req),
                        "postData": {"mimeType": "application/json", "text": body_req},
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {
                            "size": len(body_resp),
                            "mimeType": "application/json",
                            "text": body_resp,
                        },
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": len(body_resp),
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            ],
        }
    }
    path = tmp_path / "eq.har"
    path.write_text(json.dumps(har, ensure_ascii=False), encoding="utf-8")
    rows = extract_gold_rows_from_har(path, form_id="BD_OPERATOR")
    assert len(rows) == 2
    assert rows[0]["raw"] == ["A001", "张三"]


def test_extract_rows_from_gzip_base64_response(tmp_path):
    import base64
    import gzip

    rows = [["A001", "张三"], ["A002", "李四"], ["A003", "王五"]]
    plain = json.dumps({"Result": rows}, ensure_ascii=False).encode("utf-8")
    compressed = base64.b64encode(gzip.compress(plain)).decode("ascii")
    body_req = json.dumps({"FormId": "BD_OPERATOR", "FieldKeys": "FNumber,FName"}, ensure_ascii=False)
    har = {
        "log": {
            "version": "1.2",
            "creator": {"name": "t", "version": "1"},
            "entries": [
                {
                    "startedDateTime": "2026-10-23T10:00:00.000Z",
                    "time": 0,
                    "request": {
                        "method": "POST",
                        "url": "http://h/k3cloud/x.kdsvc",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": len(body_req),
                        "postData": {"mimeType": "application/json", "text": body_req},
                    },
                    "response": {
                        "status": 200,
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {"size": len(compressed), "mimeType": "text/plain", "text": compressed},
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": len(compressed),
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            ],
        }
    }
    path = tmp_path / "gz.har"
    path.write_text(json.dumps(har, ensure_ascii=False), encoding="utf-8")
    got = extract_gold_rows_from_har(path, form_id="BD_OPERATOR")
    assert len(got) == 3
    assert got[0]["raw"] == ["A001", "张三"]


def test_enrich_does_not_fabricate_when_har_has_no_table(tmp_path):
    har = _har_with_response(tmp_path, form_id="BD_OPERATOR", result_rows=[])
    raw = json.loads(har.read_text(encoding="utf-8"))
    raw["log"]["entries"][0]["response"]["content"]["text"] = json.dumps({"ok": True})
    har.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    gold_path = tmp_path / "g.json"
    gold_path.write_text(
        json.dumps(
            {
                "formId": "BD_OPERATOR",
                "endpoint": "/x",
                "fieldKeys": "FNumber,FName",
                "rows": [],
                "source": "auto_from_har",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    out = enrich_auto_gold_rows_from_har(gold_path, har, form_id="BD_OPERATOR")
    assert out is not None
    assert out["rows"] == []


def test_extract_drops_ui_dict_and_keeps_scalar_rows(tmp_path):
    """A-T1：二维标量 + UI dict 同 HAR → 只要标量行。"""
    har = _har_with_response(
        tmp_path,
        form_id="BD_OPERATOR",
        result_rows=[
            ["A001", "张三"],
            {"Service.aspx": True, "store": {"id": 1}},
            ["A002", "李四"],
        ],
    )
    rows = extract_gold_rows_from_har(har, form_id="BD_OPERATOR", field_keys="FNumber,FName")
    assert [r["raw"] for r in rows] == [["A001", "张三"], ["A002", "李四"]]


def test_extract_drops_store_dict_only(tmp_path):
    """A-T2：store dict → 不入 out。"""
    har = _har_with_response(
        tmp_path,
        form_id="BD_OPERATOR",
        result_rows=[{"store": {"a": 1}}, {"x": {"y": 2}}],
    )
    assert extract_gold_rows_from_har(har, form_id="BD_OPERATOR", field_keys="FNumber,FName") == []


def test_extract_drops_length_mismatch(tmp_path):
    """A-T3：keys 长度不匹配 → 丢。"""
    har = _har_with_response(
        tmp_path,
        form_id="BD_OPERATOR",
        result_rows=[["A001"], ["A002", "李四", "extra"]],
    )
    assert extract_gold_rows_from_har(har, form_id="BD_OPERATOR", field_keys="FNumber,FName") == []
