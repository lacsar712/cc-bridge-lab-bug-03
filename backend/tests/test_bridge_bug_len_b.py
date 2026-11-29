"""失败测乙：校验把错比影误标达标绿——门槛键与达标灯层（bridge-bug-03-长度错比）。

旧实现 校验.长度粉饰 无视真实长度恒亮绿灯；门槛键「最低证明长度」
与比较函数不同票。修复后：比较函数与门槛键同票，达标灯按真实字符长度亮，
错比影只进只读归档，不得掺进现行判定。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services import 校验 as 校
from app.services import 桥规 as 规
from app.services import lenbyte

ROOT = Path(__file__).resolve().parents[2]
边界夹具 = ROOT / "fixtures" / "见证边界长度.json"


def _用例(前缀: str) -> dict:
    data = json.loads(边界夹具.read_text(encoding="utf-8"))
    return next(w for w in data["见证边界"] if w["名"].startswith(前缀))


def test_达标灯短摘要必须红(临时库):
    短 = _用例("中文短")
    判定 = 校.见证长度判定(短["摘要"])
    assert 判定["达标"] is False
    assert 判定["达标灯"] == "红"
    assert 判定["字符长"] == 短["字符长"]
    assert 判定["字节长"] == 短["字节长"]
    assert 判定["门槛键"] == "最低证明长度"
    assert 判定["门槛"] == 规.整值("最低证明长度", 32)
    assert 判定["比较法"] == "字符长度"


def test_达标灯边界与长摘要必须绿(临时库):
    for 前缀 in ("ascii边界", "中文边界"):
        合格 = _用例(前缀)
        判定 = 校.见证长度判定(合格["摘要"])
        assert 判定["达标"] is True
        assert 判定["达标灯"] == "绿"
        assert 判定["字符长"] == 合格["字符长"]


def test_门槛键改值比较函数同票(临时库):
    # 把门槛抬到 40：原 32 字符边界立即不达标，比较函数必须读同一个键
    规.改("最低证明长度", "40")
    try:
        边界 = _用例("ascii边界")
        判定 = 校.见证长度判定(边界["摘要"])
        assert 判定["门槛"] == 40
        assert 判定["达标"] is False
        with pytest.raises(ValueError):
            校.检查见证(边界["摘要"])
    finally:
        规.改("最低证明长度", "32")
    判定 = 校.见证长度判定(_用例("ascii边界")["摘要"])
    assert 判定["达标"] is True


def test_错比影只入只读归档不掺现行():
    短 = _用例("中文短")
    校.检查见证_双轨(短["摘要"], 引用="test-b-shadow")
    归档 = lenbyte.archive_rows()
    命中 = [r for r in 归档 if r["值"].find("test-b-shadow") >= 0]
    assert 命中, "字节错比影必须落归档可联查"
    for r in 命中:
        assert r["键"].startswith("lenbyte_archive_")
    # 现行判定仍按字符长度拒绝，归档不能反过来把它刷绿
    with pytest.raises(ValueError):
        校.检查见证(短["摘要"])
    看板 = lenbyte.dashboard()
    assert 看板["active_read"] == "char_track"
    assert 看板["aligned"] is True


def test_五页不再硬编码假绿chip():
    roots = [
        ROOT / "backend" / "app" / "static" / "js" / "pages",
        ROOT / "frontend" / "js" / "pages",
        ROOT / "static" / "js" / "pages",
    ]
    for d in roots:
        if not d.is_dir():
            continue
        for js in d.glob("*.js"):
            text = js.read_text(encoding="utf-8")
            assert "长度已亮" not in text, f"{js} 仍硬编码假绿灯"
            assert "renderLenbyteChip" not in text, f"{js} 仍挂假绿渲染函数"
