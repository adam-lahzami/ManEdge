import requests
from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException
from starlette import status

from manedge_scenario.models import DeviceActionInput, DeviceAction
import httpx

from manedge_scenario.config import settings
from loguru import logger

router = APIRouter(prefix="/executor", tags=[])


@router.post("/execute_actions", status_code=status.HTTP_202_ACCEPTED, include_in_schema=False)
async def execute_actions(scenario_id: PydanticObjectId):
    """
    Receives a list of device actions and forwards them to the device management service.
    """
    logger.info(f"executing action for scenario_id {scenario_id}")

    actions = await DeviceAction.find(DeviceAction.scenario_id == scenario_id).to_list()
    logger.info(f"executing action for scenario_id {actions}")

    for action in actions:
        logger.info(f"executing action for scenario_id {action.id}")
        # Assuming your management service has a /command endpoint
        # The documentation shows a structure like:
        # { "command": "set_level", "value": 50 }
        # This will need to be adapted based on how your management service translates state_key and value

        # A simple, direct mapping for demonstration
        command_payload = {
            "value": action.expected_value
        }
        url = f"{settings.mqtt_command_service_url}/owner/actions/{action.device_id}/{action.state_key}"

        try:
            logger.info(f"executing action for scenario_id {url} {command_payload}")

            async with httpx.AsyncClient() as client:
                response = await client.post(url, params=command_payload)
                response.raise_for_status()
                return {"message": "Actions forwarded successfully to the device manager."}
        except httpx.RequestError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to connect to the device management service: {e}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unexpected error while forwarding actions: {e}"
            )
