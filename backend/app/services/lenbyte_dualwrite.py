"""见证长度双写两轨（拓扑乙）：现行字符轨 + 字节错比影只读归档。"""
from __future__ import annotations

from app.services import lenbyte as core


def dual_board() -> dict:
    d = core.dashboard()
    d["dual_chip"] = d["panel_chip"]
    d["archive_count"] = len(core.archive_rows())
    return d


def apply_dualwrite(note: str = "") -> dict:
    # 切流账册先钉死读引用，再双写一笔影子归档
    core.reconcile_lane(note or "dualwrite")
    out = dual_board()
    out["truth"] = core.truth_flag()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    live = live or core.active_track()
    同票 = live == core.active_track()
    return {
        "live_flag": live,
        "dual_chip": core.panel_chip(),
        "mismatch": not 同票,
    }
