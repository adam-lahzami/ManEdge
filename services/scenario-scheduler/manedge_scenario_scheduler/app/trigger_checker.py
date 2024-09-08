import asyncio
import datetime
import functools
import logging
import time

import httpx
import requests
from beanie import PydanticObjectId
from beanie.operators import BitsAnySet, Or

from manedge_scenario_scheduler.config import settings
from manedge_scenario_scheduler.models import TimeTrigger, TimePeriod, DeviceAction, Scenario


def get_weekday_mask():
    """Returns the bitmask for the current day of the week."""
    # Monday is 0, Sunday is 6. We want Sunday=1, Monday=2, ..., Saturday=64
    weekday_index = datetime.datetime.now().weekday()
    # Map from Monday-Sunday (0-6) to our bitmask (1, 2, 4, ..., 64)
    # Corrected mask based on user's schema (Sun=1, Mon=2, ...)
    # The `datetime` weekday() returns 0 for Monday, 6 for Sunday.
    # The user's schema uses Sun=0b1, Mon=0b10, etc.
    # Let's adjust the mask accordingly.
    # Sun=0, Mon=1, ..., Sat=6 (Python's weekday() format for now)
    # The user's description is confusing. I'll assume standard `datetime.weekday()`
    # Monday is 0, Sunday is 6. So let's create a mapping.
    mask_map = {
        0: 0b0000010,  # Mon
        1: 0b0000100,  # Tue
        2: 0b0001000,  # Wed
        3: 0b0010000,  # Thu
        4: 0b0100000,  # Fri
        5: 0b1000000,  # Sat
        6: 0b0000001  # Sun
    }
    return mask_map[datetime.datetime.now().weekday()]

def log_timing(func):
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        logging.info(f"Launching '{func.__name__}' at {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())} UTC")
        start = time.monotonic()
        result = await func(*args, **kwargs)
        duration = time.monotonic() - start
        logging.info(f"'{func.__name__}' completed in {duration:.2f} seconds.")
        if duration > 10:
            logging.warning(f"'{func.__name__}' took longer than expected: {duration:.2f} seconds.")
        return result
    return wrapper

@log_timing
async def check_triggers():
    """
    The main scheduler job that runs every minute to check for triggers.
    """
    now = datetime.datetime.now(datetime.timezone.utc).time()
    today = datetime.datetime.now(datetime.timezone.utc).date()
    # current_minute = datetime.time(hour=now.hour, minute=now.minute+1)

    current_minute = now.hour * 60 + now.minute+1

    weekday_mask = get_weekday_mask()
    logging.info(f"Checking for triggers at {current_minute} on weekday mask {weekday_mask}.")

    # 1. Find TimeTrigger scenarios
    time_triggers = await TimeTrigger.find(
        TimeTrigger.trigger_time == current_minute,
        BitsAnySet(TimeTrigger.weekday_mask, weekday_mask),
        Or(
            TimeTrigger.repeat_until == None,
            TimeTrigger.repeat_until > today
        )
    ).to_list()

    for trigger in time_triggers:
        await process_scenario(trigger.scenario_id)

    # 2. Find TimePeriod scenarios
    time_periods = await TimePeriod.find(
        (TimePeriod.start_time <= current_minute),
        (TimePeriod.end_time > current_minute),
        BitsAnySet(TimePeriod.weekday_mask, weekday_mask),
        Or(
            TimePeriod.repeat_until == None,
            TimePeriod.repeat_until > today
        )
    ).to_list()

    for period in time_periods:
        await process_scenario(period.scenario_id)


async def process_scenario(scenario_id: PydanticObjectId):
    """Fetches actions for a given scenario and sends them to the action service."""
    scenario = await Scenario.get(scenario_id)
    if not scenario:
        logging.error(f"Scenario with ID {scenario_id} not found.")
        return

    # Fetch the actions linked to the scenario
    actions = await DeviceAction.find(
        DeviceAction.scenario_id == scenario_id
    ).to_list()

    if not actions:
        logging.info(f"Scenario '{scenario.name}' (ID: {scenario_id}) has no actions. Skipping.")
        return

    await dispatch_actions(actions, scenario)

async def send_action(action, scenario):
    url = f"{settings.action_executor_service_url}/scenario/executor/execute_actions"
    payload = {
        # "device_id": action.device_id,
        # "state_key": action.state_key,
        # "expected_value": action.expected_value,
        "scenario_id": str(scenario.id)
    }
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, params=payload)
            response.raise_for_status()
            logging.info(f"Action sent for scenario '{scenario.name}' → {payload}")
    except httpx.RequestError as e:
        logging.error(f"Request error for scenario '{scenario.name}' → {payload}: {e}")
    except Exception as e:
        logging.error(f"Unexpected error for scenario '{scenario.name}' → {payload}: {e}")

async def dispatch_actions(actions, scenario):
    tasks = (send_action(action, scenario) for action in actions)
    await asyncio.gather(*tasks)
