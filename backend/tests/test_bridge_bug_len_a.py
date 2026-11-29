"""失败测甲：短摘要仍核验通过——见证比较层（bridge-bug-03-长度错比）。

复现路径：夹具键边界长度见证 → 装载锁定 → 证明核验。
旧实现 len(摘要.encode())//2 按半字节错比：
- 22 个中文字符（66 字节）被当成 33「单位」达标，短摘要混过核验；
- 32 字符 ASCII 边界反而被错杀。
本测在修复前必须红，且只改提示文案、不动比较函数的半修仍红。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.services import 校验 as 校
from app.services import lenbyte

ROOT = Path(__file__).resolve().parents[2]
边界夹具 = ROOT / "fixtures" / "见证边界长度.json"


def _边界用例() -> list[dict]:
    data = json.loads(边界夹具.read_text(encoding="utf-8"))
    return data["见证边界"]


async def _登录(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def _新装锁定(client) -> str:
    r = await client.post("/api/locks/fixture", json={
        "走廊编号": "CR-ETH-BSC",
        "夹具名": "见证边界长度.json",
    })
    assert r.status == 200, await r.text()
    编号 = (await r.json())["新建"][0]
    return 编号


@pytest.mark.asyncio
async def test_夹具边界四例字符长度判定(app_client):
    for 用例 in _边界用例():
        摘要 = 用例["摘要"]
        assert len(摘要) == 用例["字符长"]
        if 用例["期望"] == "拒":
            with pytest.raises(ValueError):
                校.检查见证(摘要)
        else:
            assert 校.检查见证(摘要) == 摘要.strip()


@pytest.mark.asyncio
async def test_短中文摘要字节错比混过核验(app_client):
    """66 字节但只有 22 字符：旧字节错比误放，修复后必须 400。"""
    短中文 = next(w for w in _边界用例() if w["名"].startswith("中文短"))
    assert 短中文["字符长"] < 32 and 短中文["字节长"] // 2 >= 32
    client = await app_client()
    try:
        await _登录(client)
        锁定编号 = await _新装锁定(client)
        r = await client.post("/api/proofs/verify", json={
            "锁定编号": 锁定编号,
            "默克尔根": "0xlenroot01abcdefabcdefabcdefabcdefabcd",
            "见证摘要": 短中文["摘要"],
            "通过": True,
        })
        assert r.status == 400, await r.text()
        locks = await (await client.get("/api/locks?状态=待证")).json()
        assert 锁定编号 in [x["编号"] for x in locks["列表"]]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_三十二字符ASCII边界应予放行(app_client):
    """32 字符 ASCII：旧错比 //2=16 误杀，修复后必须通过且详情可查长度比较。"""
    边界 = next(w for w in _边界用例() if w["名"].startswith("ascii边界"))
    assert len(边界["摘要"]) == 32
    client = await app_client()
    try:
        await _登录(client)
        锁定编号 = await _新装锁定(client)
        r = await client.post("/api/proofs/verify", json={
            "锁定编号": 锁定编号,
            "默克尔根": "0xlenroot02abcdefabcdefabcdefabcdefabcd",
            "见证摘要": 边界["摘要"],
            "通过": True,
        })
        assert r.status == 200, await r.text()
        证明 = await r.json()
        # 证明详情要看得出长度比较是否错：字符长、门槛、比较法齐套
        明细 = json.loads(证明["长度明细"])
        assert 明细["字符长"] == 32
        assert 明细["门槛"] == 32
        assert 明细["比较法"] == "字符长度"
        assert 明细["达标"] is True
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_半修只刷面板短摘要仍须拦下(app_client):
    """半修：只把页灯刷绿（paint panel），比较函数不动——短摘要照样得拒。"""
    短中文 = next(w for w in _边界用例() if w["名"].startswith("中文短"))
    lenbyte.half_fix_display()  # 半修动作：面板单独刷绿
    with pytest.raises(ValueError):
        校.检查见证(短中文["摘要"])
    看板 = lenbyte.dashboard()
    # 灯绿集合与实列集合不得同轨：面板绿不代表核验真相对齐
    assert 看板["aligned"] is False
