import asyncio
import time
from manedge_device_manager.mqtt_handler import last_heartbeat, last_state
from manedge_device_manager.questdb.db import insert_device_data

async def monitor_heartbeats():
    while True:
        now = time.time()
        for device_id, last in list(last_heartbeat.items()):
            if now - last > 5:
                if last_state.get(device_id) != "disconnected":
                    await insert_device_data(device_id, heartbeat=False)
                    last_state[device_id] = "disconnected"
                del last_heartbeat[device_id]
        await asyncio.sleep(1)