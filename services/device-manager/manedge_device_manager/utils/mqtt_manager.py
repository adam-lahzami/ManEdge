import ssl
import json
from aiomqtt import Client
from aiomqtt import MqttError  # ✅ correct
from loguru import logger

from manedge_device_manager.config import settings


async def publish_toggle(mac_address: str, status: float):
    topic = f"device/{mac_address}/toggle"
    payload = json.dumps({
        "mac_address": mac_address,
        "status": status
    })

    tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    tls_context.load_verify_locations(cafile=settings.mqtt_ca_cert_path)
    tls_context.load_cert_chain(
        certfile=settings.mqtt_client_cert_path,
        keyfile=settings.mqtt_client_key_path
    )
    tls_context.check_hostname = False

    logger.info("connecting to mqtt broker")
    logger.info(f"{settings.mqtt_client_cert_path}")
    logger.info(f"{settings.mqtt_client_cert}")
    logger.info(f"{settings.mqtt_client_key_path}")
    logger.info(f"{settings.mqtt_client_key}")
    logger.info(f"{settings.mqtt_ca_cert_path}")
    logger.info(f"{settings.mqtt_ca_cert}")

    try:
        async with Client(
            hostname=settings.mqtt_host,
            port=settings.mqtt_port,
            tls_context=tls_context
        ) as client:
            await client.publish(topic, payload, qos=1)
    except MqttError as e:
        print(f"❌ MQTT publish failed: {e}")


#
# def publish_toggle_sync(mac_address: str, status: float):
#     topic = f"device/{mac_address}/toggle"
#     payload = json.dumps({
#         "mac_address": mac_address,
#         "status": status
#     })
#
#     client = mqtt.Client()
#
#     if settings.mqtt_username and settings.mqtt_password:
#         client.username_pw_set(settings.mqtt_username, settings.mqtt_password)
#
#     if settings.mqtt_tls:
#         client.tls_set()  # You can pass certs here if needed
#
#     try:
#         client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=60)
#         client.loop_start()
#         result = client.publish(topic, payload, qos=1)
#         result.wait_for_publish()
#         client.loop_stop()
#         client.disconnect()
#     except Exception as e:
#         # You can log this or raise a custom exception
#         print(f"MQTT publish failed: {e}")
#
#
# async def publish_toggle(mac_address: str, status: float):
#     topic = f"device/{mac_address}/toggle"
#     payload = json.dumps({
#         "mac_address": mac_address,
#         "status": status
#     })
#     tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
#     tls_context.load_verify_locations(settings.mqtt_ca_cert_path)
#     tls_context.load_cert_chain(
#         certfile=settings.mqtt_client_cert_path,
#         keyfile=settings.mqtt_client_key_path
#     )
#
#     try:
#         async with Client(
#                 hostname=settings.mqtt_host,
#                 port=settings.mqtt_port,
#                 username=None,
#                 password=None,
#                 tls_context=tls_context  # You can pass a full SSLContext here
#         ) as client:
#             await client.publish(topic, payload, qos=1)
#     except MqttError as e:
#         print(f"❌ MQTT publish failed: {e}")
