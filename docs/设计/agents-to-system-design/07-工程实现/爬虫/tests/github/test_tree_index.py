# -*- coding: utf-8 -*-
from arw_github.tree_index import build_tree


def test_build_nested_tree():
    tree = build_tree(
        [
            {"path": "README.md", "type": "blob", "size": 10, "sha": "a"},
            {"path": "src", "type": "tree", "size": 0, "sha": "b"},
            {"path": "src/main.py", "type": "blob", "size": 20, "sha": "c"},
            {"path": "node_modules/x.js", "type": "blob", "size": 1, "sha": "d"},
        ]
    )
    assert tree["file_count"] == 2
    names = {n["name"] for n in tree["root"]}
    assert "README.md" in names
    assert "src" in names
    src = next(n for n in tree["root"] if n["name"] == "src")
    assert src["children"][0]["path"] == "src/main.py"
