"""
叶盘路径规范化。

作用：门禁/入库/索引共用稳定 leaf_dir，消除路径漂移。
业务关联：FD-BU-UPSTREAM M-Path · 策略 §9。
上游：qualify · explore_brief · reverse 门禁。
下游：叶盘读写。
关联文档：browser-use上游打通 FD-v1.0.2 §6.6。
"""

from __future__ import annotations

from pathlib import Path


def normalize_leaf_dir(path: str | Path) -> Path:
    """
    功能：规范化功能叶盘路径。

    业务含义：expanduser + resolve，消除重复段/相对路径漂移。
    参数：原始 leaf 路径（生产为工作区内叶盘；单测可为 tmp_path）。
    返回：resolved Path。
    """
    raw = Path(path).expanduser()
    try:
        return raw.resolve()
    except OSError:
        return raw.absolute()
