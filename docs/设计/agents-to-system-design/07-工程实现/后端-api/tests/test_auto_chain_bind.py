"""按 FormId 自动绑定主粮，人不手写 chain.json。"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.rea import ensure_chain_pack, observe_har_calls


def test_ensure_chain_pack_binds_har_and_writes_gold(tmp_path, monkeypatch):
    root = tmp_path / "rea"
    har_dir = root / "har"
    har_dir.mkdir(parents=True)
    har = har_dir / "demo.har"
    har.write_text(
        json.dumps(
            {
                "log": {
                    "entries": [
                        {
                            "request": {
                                "method": "POST",
                                "url": "http://host/k3cloud/DynamicFormService.ExecuteBillQuery.common.kdsvc",
                                "postData": {
                                    "text": json.dumps(
                                        {
                                            "data": {
                                                "FormId": "BD_Operator",
                                                "FieldKeys": "FNumber,FName",
                                            }
                                        }
                                    )
                                },
                            }
                        }
                    ]
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("ARW_REA_ROOT", str(root))
    pack = ensure_chain_pack("lookup_bd_operator", form_id="BD_Operator", banned_form_ids=[])
    assert pack is not None
    assert pack["har"].name == "demo.har"
    assert pack["gold"].is_file()
    assert (root / "lookup_bd_operator.chain.json").is_file()
    gold = json.loads(pack["gold"].read_text(encoding="utf-8"))
    assert gold["formId"] == "BD_Operator"
    assert "FNumber" in gold["fieldKeys"]
    observed = observe_har_calls(pack["har"])
    assert "BD_Operator" in observed["form_ids"]


def test_ensure_chain_pack_none_without_har(tmp_path, monkeypatch):
    root = tmp_path / "rea"
    (root / "har").mkdir(parents=True)
    monkeypatch.setenv("ARW_REA_ROOT", str(root))
    assert ensure_chain_pack("lookup_bd_operator", form_id="BD_Operator") is None
