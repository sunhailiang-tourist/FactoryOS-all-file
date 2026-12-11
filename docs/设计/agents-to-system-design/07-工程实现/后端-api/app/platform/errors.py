"""
业务异常。

作用：Service 抛出、Controller 映射为信封码（禁止自造码）。
关联：状态码.yaml · API-MUST。
"""

from __future__ import annotations


class ArwError(Exception):
    """携带 ARW_* 业务码的受控失败。"""

    def __init__(self, code: str, message: str, data=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data
