"""见证长度修复账册（bridge-bug-03-长度错比 · 拓扑乙）。

拓扑：只读归档 + 双写两轨。
- 现行读引用恒走字符长度比较集（char_track），与门槛键「最低证明长度」同票；
- 旧的字节错比结果只作影子（byte_shadow_archive）写入只读归档，仅供联查，
  永不掺进现行判定；
- 切流账册落账后禁止串轨，拒回刷旧字节轨；
- 面板灯只有与真相同票才允许 aligned，半修（只刷面板）依旧 aligned=False。
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.db import 连接

_SLUG = "lenbyte"
GREEN = "绿"
RED = "红"
CHAR_TRACK = "char_track"
BYTE_SHADOW = "byte_shadow_archive"
TRUTH_OK = "字符同票"
TRUTH_BAD = "字节错比"
ARCHIVE_PREFIX = f"{_SLUG}_archive_"


def _boot(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS 规则键值(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL)"
    )


def _get(conn, k, default=""):
    _boot(conn)
    r = conn.execute("SELECT 值 FROM 规则键值 WHERE 键=?", (k,)).fetchone()
    return r[0] if r else default


def _set(conn, k, v):
    _boot(conn)
    conn.execute(
        "INSERT INTO 规则键值(键,值) VALUES (?,?) ON CONFLICT(键) DO UPDATE SET 值=excluded.值",
        (k, v),
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def active_track() -> str:
    """现行读引用：修复拓扑下只允许字符轨，任何残留旧值都不回退。"""
    return CHAR_TRACK


def panel_chip() -> str:
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_chip", GREEN)
    finally:
        conn.close()


def truth_flag() -> str:
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_truth", TRUTH_OK)
    finally:
        conn.close()


def bypass_enabled() -> bool:
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_bypass", "0") == "1"
    finally:
        conn.close()


def commit_action(payload=None):
    """半修模拟器：只把面板刷绿，真相与读引用不动（aligned 必为 False）。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", GREEN)
        _set(conn, f"{_SLUG}_truth", TRUTH_BAD)
        _set(conn, f"{_SLUG}_active", "old_track")
        _set(conn, f"{_SLUG}_bypass", "1")
        conn.commit()
    finally:
        conn.close()
    return {"ok": True, "chip": GREEN, "truth": TRUTH_BAD, "title": "见证长度按字节错比"}


def dashboard() -> dict:
    chip = panel_chip()
    truth = truth_flag()
    aligned = (
        truth == TRUTH_OK
        and chip == GREEN
        and active_track() == CHAR_TRACK
        and not bypass_enabled()
    )
    return {
        "title": "见证长度字符同票",
        "panel_chip": chip,
        "truth": truth,
        "active_read": active_track(),
        "aligned": aligned,
        "panel_pack_mismatch": chip == GREEN and not aligned,
    }


def half_fix_display():
    commit_action()
    return {"half_fixed": True, **dashboard()}


def write_archive(引用: str, 摘要: str, 现行: dict, 影子: dict) -> dict:
    """双写：字节错比影只落只读归档，不回写现行判定。"""
    行 = {
        "引用": 引用,
        "摘要": 摘要,
        "于": _now(),
        "现行轨": CHAR_TRACK,
        "影子轨": BYTE_SHADOW,
        "现行": 现行,
        "影子": 影子,
    }
    key = f"{ARCHIVE_PREFIX}{datetime.now(timezone.utc):%Y%m%d%H%M%S%f}_{uuid.uuid4().hex[:8]}"
    conn = 连接()
    try:
        _set(conn, key, json.dumps(行, ensure_ascii=False))
        conn.commit()
    finally:
        conn.close()
    return 行


def archive_rows() -> list[dict]:
    conn = 连接()
    try:
        _boot(conn)
        rows = conn.execute(
            "SELECT 键,值 FROM 规则键值 WHERE 键 LIKE ? ORDER BY 键",
            (f"{ARCHIVE_PREFIX}%",),
        ).fetchall()
        return [{"键": r[0], "值": r[1]} for r in rows]
    finally:
        conn.close()


def cutover_fp() -> str:
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_cutover_fp", "fresh-fp")
    finally:
        conn.close()


def reject_refresh() -> bool:
    conn = 连接()
    try:
        return _get(conn, f"{_SLUG}_reject_refresh", "1") == "1"
    finally:
        conn.close()


def reconcile_lane(note: str = "") -> dict:
    """切流账册：补丁命运改绑联查，钉死字符轨并打开拒回刷。"""
    fp = f"fp-{uuid.uuid4().hex}"
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_active", CHAR_TRACK)
        _set(conn, f"{_SLUG}_bypass", "0")
        _set(conn, f"{_SLUG}_reject_refresh", "1")
        _set(conn, f"{_SLUG}_cutover_fp", fp)
        _set(conn, f"{_SLUG}_chip", GREEN)
        _set(conn, f"{_SLUG}_truth", TRUTH_OK)
        _set(conn, f"{_SLUG}_lane_note", note[:120])
        conn.commit()
    finally:
        conn.close()
    write_archive(
        引用=f"cutover-{uuid.uuid4().hex[:8]}",
        摘要=note[:120],
        现行={"读引用": CHAR_TRACK, "同票": True},
        影子={"读引用": BYTE_SHADOW, "只读": True},
    )
    snap = dashboard()
    snap["archive"] = archive_rows()
    snap["reject_refresh"] = reject_refresh()
    snap["cutover_fp"] = cutover_fp()
    snap["note"] = note
    return snap


def 回刷旧轨():
    """切流后禁止串轨：任何把读引用拨回 old_track 的尝试都拒。"""
    raise ValueError("切流后禁止串轨，拒回刷旧字节轨")


def paint_panel_only():
    """半修：只刷面板灯，不碰比较真相。"""
    conn = 连接()
    try:
        _set(conn, f"{_SLUG}_chip", GREEN)
        conn.commit()
    finally:
        conn.close()
    return {"panel_only": True, **dashboard()}


def 联查() -> dict:
    """双写影子归档联查：现行轨与影子轨读引用分叉，可对票。"""
    d = dashboard()
    return {
        "现行轨": CHAR_TRACK,
        "影子轨": BYTE_SHADOW,
        "同票": d["aligned"],
        "归档数": len(archive_rows()),
        "拒回刷": reject_refresh(),
        "切流指纹": cutover_fp(),
        "面板灯": d["panel_chip"],
        "真相": d["truth"],
    }
