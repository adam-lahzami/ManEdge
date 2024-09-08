import os

import httpx
from loguru import logger

from manedge_device_manager.config import settings


async def extract_client_certs():
    logger.info(f"Certs locations: {settings.mqtt_client_cert_path}||{settings.mqtt_client_key_path}")

    try:
        async with httpx.AsyncClient() as http_client:

            response = await http_client.post(
                f"{settings.admin_service_url}/device_registration/device_cert",
                params={"device_id": "backend-x"}
            )

        if response.status_code != 200:
            logger.error(f"❌ Failed to fetch device certificate: {response.text}")
        else:
            cert_data = response.json()
            os.makedirs(os.path.dirname(settings.mqtt_client_cert_path), exist_ok=True)
            with open(settings.mqtt_client_cert_path, "w") as cert_file:
                logger.info(f"cert_data['certificate']: {cert_data['certificate']}]")
                cert_file.write(cert_data["certificate"])

            with open(settings.mqtt_client_key_path, "w") as key_file:
                logger.info(f"cert_data['private_key']: {cert_data['private_key']}]")
                key_file.write(cert_data["private_key"])

            logger.info("✅ Device certificate and key saved for MQTT mTLS")
    except Exception as e:
        logger.error(f"❌ Error during certificate bootstrap: {e}")
