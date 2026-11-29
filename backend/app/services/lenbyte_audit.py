"""见证长度修复审计汇总：现行字符轨、切流账册、双写影子同屏对票。"""
from __future__ import annotations

from app.services import lenbyte as core
from app.services import lenbyte_cutover as cut
from app.services import lenbyte_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "联查": core.联查(),
    }
