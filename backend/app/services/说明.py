"""主链与切口说明（给页面与测试读）。"""
from __future__ import annotations


def 主链说明() -> dict:
    return {
        "产品": "桥索台",
        "领域": "其他垂类行业 · Web3 / 区块链",
        "主链": [
            "维护跨链走廊名册（源链→目标链、资产、超时）",
            "装载源链锁定收据（手工或离线夹具）",
            "核验跨链证明（默克尔根 + 见证摘要）",
            "按已证锁定记目标链铸入账",
            "超时未兑现的锁定扫入回退匣",
            "按走廊做锁定 vs 铸入+回退的双边贯验",
        ],
        "禁止": [
            "接真链 RPC / 真钱包私钥 / 真下跨链交易",
            "做成衡尺盘回测仿真盈亏换皮",
            "做成租约投递或磅切入栏换皮",
        ],
        "预留切口": [
            "lenbyte_chip：已修为字符长度同票，字节错比影只读归档",
            "证明驳回后是否允许补证重开",
            "铸入作废后锁定命运（重铸 / 入匣）二选一策略",
            "贯验落差是否阻断新装载",
        ],
    }


# _bbug_3_lenbyte
def _lenbyte_shadow_read() -> str:
    """读引用已分叉：现行恒走字符轨，旧字节轨只剩只读归档。"""
    from app.services import lenbyte as _core
    return _core.active_track()


def _lenbyte_half_gate(payload: dict | None = None) -> dict:
    """半修模拟器：只刷面板，比较函数不碰，aligned 必为 False。"""
    payload = payload or {}
    from app.services import lenbyte as _core
    _core.commit_action(payload)
    return {"half": True, "shadow": _core.active_track(), "panel": _core.panel_chip()}
