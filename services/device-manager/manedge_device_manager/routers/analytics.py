import httpx
from fastapi import APIRouter
from loguru import logger

from manedge_device_manager.config import settings
from manedge_device_manager.mqtt_handler import last_heartbeat

from manedge_device_manager.security import valid_user, valid_admin

router = APIRouter(prefix="/device", tags=[])

@router.get("/{device_id}/status")
async def get_status(device_id: str):
    query = f"""
        SELECT status FROM device_data
        WHERE device_id = '{device_id}' AND status IS NOT NULL
        ORDER BY timestamp DESC LIMIT 1
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(settings.questdb_api, params={"query": query})
        data = response.json()
        dataset = data.get("dataset")
        status = dataset[0][0] if dataset and len(dataset) > 0 and len(dataset[0]) > 0 else "unknown"
        return {"device_id": device_id, "status": status}

@router.get("/{device_id}/energy")
async def get_energy(device_id: str):
    query = f"""
        SELECT energy FROM device_data
        WHERE device_id = '{device_id}' AND energy IS NOT NULL
        ORDER BY timestamp DESC LIMIT 1
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(settings.questdb_api, params={"query": query})
        data = response.json()
        dataset = data.get("dataset")
        energy = dataset[0][0] if dataset and len(dataset) > 0 and len(dataset[0]) > 0 else "unknown"
        return {"device_id": device_id, "energy": energy}

@router.get("/{device_id}/info")
async def get_device_analytics(device_id: str):
    queries = {
        "energy": f"SELECT energy FROM device_data WHERE device_id = '{device_id}' AND energy IS NOT NULL ORDER BY timestamp DESC LIMIT 1",
        "status": f"SELECT status FROM device_data WHERE device_id = '{device_id}' AND status IS NOT NULL ORDER BY timestamp DESC LIMIT 1"
    }
    async with httpx.AsyncClient() as client:
        results = {}
        for key, query in queries.items():
            resp = await client.get(settings.questdb_api, params={"query": query})
            data = resp.json()
            dataset = data.get("dataset")

            # Safely extract value or fallback to None
            value = dataset[0][0] if dataset and len(dataset) > 0 and len(dataset[0]) > 0 else None
            results[key] = value
        logger.info(f"{results}")
        return {"connected": device_id in last_heartbeat, **results}


@router.get("/{device_id}/is_connected")
async def is_connected(device_id: str):
    return {"connected": device_id in last_heartbeat}

# @router.get("/{device_id}/uptime_percent")
# async def uptime_percent(device_id: str):
#     async with AsyncSession(engine) as session:
#         result = await session.execute(text("""
#             SELECT
#                 count(*) FILTER (WHERE heartbeat = true) AS connected,
#                 count(*) FILTER (WHERE heartbeat = false) AS disconnected
#             FROM device_data
#             WHERE device_id = :device_id
#         """), {"device_id": device_id})
#         row = result.fetchone()
#         total = row[0] + row[1]
#         percent = (row[0] / total * 100) if total > 0 else None
#         return {"device_id": device_id, "uptime_percent": percent}

# @router.get("/{device_id}/avg_energy")
# async def avg_energy(device_id: str):
#     async with AsyncSession(engine) as session:
#         result = await session.execute(text("""
#             SELECT avg(energy) FROM device_data
#             WHERE device_id = :device_id
#         """), {"device_id": device_id})
#         row = result.fetchone()
#         return {"device_id": device_id, "avg_energy": row[0]}
#
# @router.get("/{device_id}/status_counts")
# async def status_counts(device_id: str):
#     async with AsyncSession(engine) as session:
#         result = await session.execute(text("""
#             SELECT
#                 count(*) FILTER (WHERE status = 'on') AS on_count,
#                 count(*) FILTER (WHERE status = 'off') AS off_count
#             FROM device_data
#             WHERE device_id = :device_id
#         """), {"device_id": device_id})
#         row = result.fetchone()
#         return {
#             "device_id": device_id,
#             "on_count": row[0],
#             "off_count": row[1]
#         }
#
# @router.get("/{device_id}/last_seen")
# async def last_seen(device_id: str):
#     async with AsyncSession(engine) as session:
#         result = await session.execute(text("""
#             SELECT timestamp FROM device_data
#             WHERE device_id = :device_id
#             ORDER BY timestamp DESC LIMIT 1
#         """), {"device_id": device_id})
#         row = result.fetchone()
#         return {"device_id": device_id, "last_seen": row[0].isoformat() if row else None}
