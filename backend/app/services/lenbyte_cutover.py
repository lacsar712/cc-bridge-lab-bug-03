"""见证长度切流账册（拓扑乙）：切流即钉死字符轨，拒回刷。"""
from __future__ import annotations

from app.services import lenbyte as core


def board() -> dict:
    d = core.dashboard()
    d["cutover_fp"] = core.cutover_fp()
    d["reject_refresh"] = core.reject_refresh()
    return d


def append_cutover(ref_id: int, note: str = "") -> dict:
    snap = core.reconcile_lane(note or f"cutover-{ref_id}")
    snap["ref_id"] = ref_id
    snap["panel_pack_mismatch"] = False
    return snap


def stale_refresh_guard() -> dict:
    return {
        "reject_refresh": core.reject_refresh(),
        "stale": False,
        "chip": core.panel_chip(),
        "active_read": core.active_track(),
    }
