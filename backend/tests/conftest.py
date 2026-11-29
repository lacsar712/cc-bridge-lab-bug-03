import os
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "fixtures"


@pytest.fixture()
def 临时库(tmp_path, monkeypatch):
    """给不经过 HTTP 的同步服务测试一个隔离 SQLite 库。"""
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("数据目录", str(data))
    monkeypatch.setenv("夹具目录", str(FIX))
    import app.db as db
    db.数据目录 = data
    db.夹具目录 = FIX
    db.库路径 = data / "桥索.db"
    from app.seed import 确保种子
    确保种子()
    return data


@pytest.fixture()
def app_client(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("数据目录", str(data))
    monkeypatch.setenv("夹具目录", str(FIX))
    # reload db paths
    import app.db as db
    db.数据目录 = data
    db.夹具目录 = FIX
    db.库路径 = data / "桥索.db"
    from app.main import 创建应用
    from aiohttp.test_utils import TestClient, TestServer

    application = 创建应用()

    async def _make():
        server = TestServer(application)
        client = TestClient(server)
        await client.start_server()
        return client

    return _make
