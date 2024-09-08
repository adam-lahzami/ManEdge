# from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
# from sqlalchemy import text, event
from loguru import logger

from manedge_device_manager.config import settings
#
#
# engine = create_async_engine(settings.questdb_uri, future=True, echo=False)
#
# @event.listens_for(engine.sync_engine, "connect")
# def disable_json_codec(dbapi_connection, connection_record):
#     async def noop_json_codec(conn):
#         pass
#     a=0
#     dbapi_connection._setup_json_codec = noop_json_codec
#
# async def insert_device_data(device_id: str, energy=None, status=None, heartbeat=None):
#     async with AsyncSession(engine) as session:
#         await session.execute(text("""
#             INSERT INTO device_data (device_id, timestamp, energy, status, heartbeat)
#             VALUES (:device_id, now(), :energy, :status, :heartbeat)
#         """), {
#             "device_id": device_id,
#             "energy": energy,
#             "status": status,
#             "heartbeat": heartbeat
#         })
#         await session.commit()

from questdb.ingress import Sender
from questdb.ingress import TimestampNanos
import os


async def insert_device_data(device_id: str, energy=None, status=None, heartbeat=None):
    with Sender.from_conf(settings.questdb_conf) as sender:
        row = sender.row(
            "device_data",
            symbols={"device_id": device_id},
            columns={
                "energy": energy,
                "status": status,
                "heartbeat": heartbeat
            },
            at=TimestampNanos.now()
        )
        sender.flush()
        logger.info(f"Inserted device {device_id}")
