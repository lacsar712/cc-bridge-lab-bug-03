"""争用失败测：双核验互盖错比结果——双轨/并发/联查/半修（bridge-bug-03-长度错比）。

两路并发核验不得互相覆盖长度判定；双写影子只进只读归档，联查能把
现行字符轨与字节错比影分开；半修（只刷面板/只改提示）直接判失败。
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from app.services import 校验 as 校
from app.services import lenbyte
from app.services import lenbyte_cutover as 切流
from app.services import lenbyte_dualwrite as 双写

ROOT = Path(__file__).resolve().parents[2]
边界夹具 = ROOT / "fixtures" / "见证边界长度.json"
五页 = ["回退匣.html", "桥规.html", "index.html", "证明核验.html", "铸入账.html"]


def _用例(前缀: str) -> dict:
    data = json.loads(边界夹具.read_text(encoding="utf-8"))
    return next(w for w in data["见证边界"] if w["名"].startswith(前缀))


async def _登录(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200


async def _新装两锁定(client) -> list[str]:
    r = await client.post("/api/locks/fixture", json={
        "走廊编号": "CR-ETH-BSC",
        "夹具名": "见证边界长度.json",
    })
    assert r.status == 200, await r.text()
    return (await r.json())["新建"][:2]


@pytest.mark.asyncio
async def test_两路并发核验互不覆盖(app_client):
    短 = _用例("中文短")
    合格 = _用例("ascii边界")
    client = await app_client()
    try:
        await _登录(client)
        锁甲, 锁乙 = await _新装两锁定(client)

        async def 核验(锁定编号, 摘要):
            return await client.post("/api/proofs/verify", json={
                "锁定编号": 锁定编号,
                "默克尔根": "0xlenrootconcurrencyabcdefabcdefabcd",
                "见证摘要": 摘要,
                "通过": True,
            })

        果甲, 果乙 = await asyncio.gather(
            核验(锁甲, 短["摘要"]),
            核验(锁乙, 合格["摘要"]),
        )
        # 短摘要必须红，合格必须绿，两轨结果不许互盖
        assert 果甲.status == 400, await 果甲.text()
        assert 果乙.status == 200, await 果乙.text()
        锁表 = await (await client.get("/api/locks")).json()
        状态 = {x["编号"]: x["状态"] for x in 锁表["列表"]}
        assert 状态[锁甲] == "待证"
        assert 状态[锁乙] == "已证"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_并发双写影子归档与现行分得开():
    短 = _用例("中文短")
    合格 = _用例("ascii边界")

    async def 双轨(引用, 摘要):
        return 校.检查见证_双轨(摘要, 引用=引用)

    r1, r2 = await asyncio.gather(
        双轨("contest-shadow-1", 短["摘要"]),
        双轨("contest-live-2", 合格["摘要"]),
    )
    # 现行字符轨
    assert r1["现行"]["达标"] is False
    assert r2["现行"]["达标"] is True
    # 字节错比影（旧轨口径）只作为影子存在
    assert r1["影子"]["比较法"] == "字节错比影"
    归档 = lenbyte.archive_rows()
    引用集 = {json.loads(r["值"]).get("引用") for r in 归档 if r["值"].startswith("{")}
    assert {"contest-shadow-1", "contest-live-2"} <= 引用集
    看板 = lenbyte.dashboard()
    assert 看板["active_read"] == "char_track"
    assert 看板["aligned"] is True


def test_切流账册拒回刷且读引用分叉():
    快照 = 切流.append_cutover(9527, "cutover-lenbyte")
    # 切流后禁止串轨：现行读字符集，旧字节轨只读归档
    assert 快照["active_read"] == "char_track"
    assert lenbyte.reject_refresh() is True
    guard = 切流.stale_refresh_guard()
    assert guard["reject_refresh"] is True
    # 回刷旧轨被拒，不允许把读引用拨回 old_track
    with pytest.raises(ValueError):
        lenbyte.回刷旧轨()


def test_双写联查两轨不混():
    out = 双写.apply_dualwrite("dual-lenbyte")
    assert out["truth"] == "字符同票"
    assert out["archive_count"] >= 1
    镜像 = 双写.mirror_live_flag("char_track")
    assert 镜像["mismatch"] is False
    联 = lenbyte.联查()
    assert 联["现行轨"] == "char_track"
    assert 联["影子轨"] == "byte_shadow_archive"
    assert 联["同票"] is True


@pytest.mark.asyncio
async def test_半修只改提示文案验收必败(app_client):
    client = await app_client()
    try:
        await _登录(client)
        # 半修动作：只把面板刷绿，比较函数不碰
        r = await client.post("/api/lenbyte/动作", json={"half": True})
        assert r.status == 200
        短 = _用例("中文短")
        锁甲, _ = await _新装两锁定(client)
        r = await client.post("/api/proofs/verify", json={
            "锁定编号": 锁甲,
            "默克尔根": "0xlenroot half fix abcdefabcdefabcd",
            "见证摘要": 短["摘要"],
            "通过": True,
        })
        assert r.status == 400, await r.text()
        看板 = await (await client.get("/api/lenbyte/看板")).json()
        assert 看板["aligned"] is False
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_五页翻页无假绿且证明详情可见长度比较(app_client):
    client = await app_client()
    try:
        await _登录(client)
        for 页 in 五页:
            路径 = "/" if 页 == "index.html" else f"/p/{页}"
            res = await client.get(路径)
            assert res.status == 200, (页, res.status)
            text = await res.text()
            assert "长度已亮" not in text
        # 证明核验页脚本不再含假绿渲染
        js = await client.get("/static/js/pages/proofs.js")
        text = await js.text()
        assert "renderLenbyteChip" not in text
        assert "长度明细" in text
    finally:
        await client.close()
