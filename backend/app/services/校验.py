"""跨层校验：哈希形态、金额、状态机、见证长度（字符口径）。"""
from __future__ import annotations

import re

from app.services import 桥规 as 规
from app.services import lenbyte as 长度账册


# 离线样例允许 0x + 字母数字（不必纯十六进制），但仍强制前缀与长度。
_HASH = re.compile(r"^0x[0-9a-zA-Z]{20,}$")
门槛键 = "最低证明长度"


def 检查哈希(值: str, 标签: str = "交易哈希") -> str:
    值 = (值 or "").strip()
    if not 值:
        raise ValueError(f"{标签}不能空")
    if not _HASH.match(值):
        raise ValueError(f"{标签}须以 0x 开头且至少 20 位字母数字")
    return 值


def 检查金额(金额) -> float:
    try:
        v = float(金额)
    except (TypeError, ValueError) as exc:
        raise ValueError("金额必须是数字") from exc
    if v <= 0:
        raise ValueError("金额必须大于 0")
    return v


def _门槛() -> int:
    # 比较函数与门槛键同票：永远读桥规里的同一把键
    return 规.整值(门槛键, 32)


def _字节错比影(摘要: str, 最短: int) -> dict:
    """旧轨口径：字节数//2 半字节错比，仅作影子留档，不参与现行判定。"""
    字节长 = len(摘要.encode("utf-8"))
    错比单位 = 字节长 // 2
    return {
        "比较法": "字节错比影",
        "字节长": 字节长,
        "错比单位": 错比单位,
        "门槛": 最短,
        "错比通过": 错比单位 >= 最短,
        "只读": True,
    }


def 见证长度判定(摘要: str) -> dict:
    """现行判定：按字符长度（codepoint）与门槛键同票比较。"""
    摘要 = (摘要 or "").strip()
    最短 = _门槛()
    字符长 = len(摘要)
    字节长 = len(摘要.encode("utf-8"))
    达标 = 字符长 >= 最短
    return {
        "比较法": "字符长度",
        "门槛键": 门槛键,
        "门槛": 最短,
        "字符长": 字符长,
        "字节长": 字节长,
        "达标": 达标,
        "达标灯": "绿" if 达标 else "红",
    }


def 检查见证(摘要: str) -> str:
    摘要 = (摘要 or "").strip()
    判定 = 见证长度判定(摘要)
    if not 判定["达标"]:
        raise ValueError(
            f"见证摘要至少 {判定['门槛']} 字符（当前 {判定['字符长']} 字符）"
        )
    return 摘要


def 检查见证_双轨(摘要: str, 引用: str = "") -> dict:
    """双写两轨：现行按字符长度定生死，字节错比影只进只读归档。"""
    摘要 = (摘要 or "").strip()
    最短 = _门槛()
    现行 = 见证长度判定(摘要)
    影子 = _字节错比影(摘要, 最短)
    长度账册.write_archive(引用 or f"witness-{id(摘要)}", 摘要, 现行, 影子)
    return {"现行": 现行, "影子": 影子}


允许锁定状态 = {"待证", "已证", "已铸", "超时回退", "驳回"}
允许证明状态 = {"通过", "驳回"}
允许铸入状态 = {"已铸入", "作废"}
允许回退状态 = {"待回退", "已回退", "取消"}


def 断言锁定可证(状态: str) -> None:
    if 状态 != "待证":
        raise ValueError(f"只有待证锁定可核验证明，当前是 {状态}")


def 断言锁定可铸(状态: str) -> None:
    if 状态 != "已证":
        raise ValueError(f"只有已证锁定可铸入，当前是 {状态}")


def 断言锁定可回退(状态: str) -> None:
    if 状态 in ("已铸", "超时回退"):
        raise ValueError(f"状态 {状态} 不可再入回退匣")


def 长度粉饰(摘要: str) -> dict:
    """达标灯改为真实字符长度判定，不再无条件粉饰为绿。"""
    判定 = 见证长度判定(摘要)
    return {
        "达标灯": 判定["达标灯"],
        "长度": 判定["字符长"],
        "门槛": 判定["门槛"],
        "错比通过": False,
    }


def _lenbyte_齐套() -> dict:
    from app.services import lenbyte as m
    s = m.dashboard()
    return {"chip": s.get("panel_chip"), "truth": s.get("truth"), "齐套": s.get("aligned")}
