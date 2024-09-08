import json
import ssl

import httpx
from fastapi_mqtt import MQTTConfig
from fastapi_mqtt.fastmqtt import FastMQTT
from fastapi import FastAPI
from loguru import logger

from config import settings
from manedge_device_manager.models import PublishedStatus, PublishedEnergy, PublishedHeartBeat
from manedge_device_manager.questdb.db import insert_device_data
import time

logger.info(f"{settings.mqtt_client_cert_path}")
logger.info(f"{settings.mqtt_client_cert}")
logger.info(f"{settings.mqtt_client_key_path}")
logger.info(f"{settings.mqtt_client_key}")
logger.info(f"{settings.mqtt_ca_cert_path}")
logger.info(f"{settings.mqtt_ca_cert}")

mqtt_client_tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
mqtt_client_tls_context.load_verify_locations(cafile=settings.mqtt_ca_cert_path)
mqtt_client_tls_context.load_cert_chain(
    certfile=settings.mqtt_client_cert_path,
    keyfile=settings.mqtt_client_key_path
)
mqtt_client_tls_context.check_hostname = False

mqtt_config = MQTTConfig(
    host=settings.mqtt_host,
    port=settings.mqtt_port,
    # username=settings.mqtt_username,
    # password=settings.mqtt_password,
    keepalive=60,
    ssl=mqtt_client_tls_context,
    client_id="fastapi-mqtt-client"
)

mqtt = FastMQTT(config=mqtt_config)

last_heartbeat = {}
last_local_ip = {}
last_state = {}

def extract_device_id(topic: str) -> str:
    return topic.split("/")[1]

@mqtt.on_connect()
def handle_connect(client, flags, rc, properties):
    logger.info(f"✅ MQTT {client} connected")
    logger.info(f"###################################################################################################")

@mqtt.subscribe("+/+/+/heartbeat")
async def on_heartbeat(client, topic, payload, qos, properties):
    # print("Received message to specific topic: ", topic, payload.decode(), qos, properties)
    logger.info(f"Received heartbeat {topic} "
                f"with payload {payload}, {payload.decode()}"
                f", of type {type(payload.decode())}")
    try:
        payload_dict = json.loads(payload.decode())
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to decode JSON from topic {topic}: {e}")
        return

    try:
        data = PublishedHeartBeat(**payload_dict)
    except Exception as e:
        logger.error("Invalid PublishedHeartBeat model")
        logger.error(e)
        return

    _, _,device_id, _ = topic.split("/")
    now = time.time()
    last_heartbeat[device_id] = now
    if last_state.get(device_id) != "connected":
        await insert_device_data(device_id, heartbeat=True)
        last_state[device_id] = "connected"

    value = data.ip_address
    if last_local_ip.get(device_id) != value:
        # update last known ip
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{settings.device_service_url}"
                f"/update/device/{device_id}/{value}"
            )
            logger.info(f"Status code: {response.status_code} {response.text}")

        last_local_ip[device_id] = value

@mqtt.subscribe("+/+/+/status")
async def on_status(client, topic, payload, qos, properties):
    # f"{owner_id}/{device_type}/{device_id}/status"
    logger.info(f"Received status {topic} with payload {payload.decode()}")
    try:
        payload_dict = json.loads(payload.decode())
        logger.info(f"Decoded")
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to decode JSON from topic {topic}: {e}")
        return
    try:
        data = PublishedStatus(**payload_dict)
    except Exception as e:
        logger.error("Invalid PublishedStatus model")
        logger.error(e)
        return
    owner, device_type, device_id, _ = topic.split("/")
    value = data.state
    energy = data.energy

    await insert_device_data(device_id, status=value, energy=energy)

@mqtt.subscribe("+/+/+/energy")
async def on_energy(client, topic, payload, qos, properties):
    # {owner_id}/{device_type}/{device_id}/energy
    logger.info(f"Received energy {topic} with payload {payload.decode()}")
    try:
        payload_dict = json.loads(payload.decode())
        logger.info(f"Decoded")
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to decode JSON from topic {topic}: {e}")
        return
    try:
        data = PublishedEnergy(**payload_dict)
    except Exception as e:
        logger.error("Invalid PublishedEnergy model")
        logger.error(e)
        return

    owner, device_type, device_id, _ = topic.split("/")
    value = data.energy_kwh

    await insert_device_data(device_id, energy=float(value))

@mqtt.on_message()
async def handle_mqtt(client, topic, payload, qos, properties):
    logger.info(f"Received message {topic}")

async def init_mqtt(app: FastAPI):
    logger.info("Initializing MQTT")
    mqtt.init_app(app)
    return mqtt
