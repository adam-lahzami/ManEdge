import pytest
from httpx import AsyncClient
from manedge_auth.app import create_app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(app=create_app(), base_url="http://test") as ac:
        r = await ac.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
