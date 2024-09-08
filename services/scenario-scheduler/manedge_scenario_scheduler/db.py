import logging

from beanie import init_beanie
from pymongo import AsyncMongoClient

from manedge_scenario_scheduler.config import settings
from manedge_scenario_scheduler.models import TimeTrigger, TimePeriod, DeviceStateCondition, DeviceAction, Scenario


async def connect_to_db() -> AsyncMongoClient:
    """Initializes the database connection."""
    client = AsyncMongoClient(settings.mongo_uri)
    scenario_db = client[settings.mongo_scenario_db]

    await init_beanie(
        database=scenario_db,
        document_models=[
            TimeTrigger,
            TimePeriod,
            DeviceStateCondition,
            DeviceAction,
            Scenario,
        ]
    )
    logging.info("Database connection initialized successfully.")
    return client

