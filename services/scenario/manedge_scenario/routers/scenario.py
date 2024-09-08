from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import In
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from manedge_scenario.models import Scenario, ScenarioInput, TimeTriggerInput, TimeTrigger, TimePeriodInput, TimePeriod, \
    DeviceStateCondition, DeviceAction
from manedge_scenario.security import valid_user, valid_admin

router = APIRouter(prefix="/user", tags=[])


@router.get("/admin/all", response_model=list[Scenario])
async def get_all_scenarios(admin_id: PydanticObjectId = Depends(valid_admin)):
    return await Scenario.find_all().to_list()

@router.get("/all/{scenario_id}",
            response_model=list[Scenario])
async def get_user_scenario(owner_id: PydanticObjectId = Depends(valid_user)):
    scenario = await Scenario.find(Scenario.owner_id == owner_id, fetch_links=False).to_list()
    return scenario

@router.get("/{scenario_id}",
            response_model=Scenario)
async def get_scenario_by_id(scenario_id: PydanticObjectId,
                             owner_id: PydanticObjectId = Depends(valid_user)):
    scenario = await Scenario.find(Scenario.owner_id == owner_id, Scenario.id == scenario_id).first_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return scenario

@router.get("/{scenario_id}/full")
async def get_full_scenario_by_id(scenario_id: PydanticObjectId,
                             owner_id: PydanticObjectId = Depends(valid_user)):
    scenario = await Scenario.find(Scenario.owner_id == owner_id, Scenario.id == scenario_id).first_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")
    trigger_class = TimeTrigger if scenario.trigger_type == "TimeTrigger" else TimePeriod
    trigger = await trigger_class.find(trigger_class.id == scenario.trigger_id).first_or_none()
    conditions = await DeviceStateCondition.find(In(DeviceStateCondition.id, scenario.conditions)).to_list()
    actions = await DeviceAction.find(In(DeviceAction.id, scenario.actions)).to_list()

    scenario_data = scenario.model_dump()
    scenario_data["conditions"] = [a.model_dump() for a in conditions]
    scenario_data["actions"] = [a.model_dump() for a in actions]
    scenario_data["trigger"] = trigger.model_dump()

    return scenario_data

@router.post("/",
             response_model=Scenario,
             status_code=status.HTTP_201_CREATED)
async def create_scenario(scenario_input: ScenarioInput,
                          owner_id: PydanticObjectId = Depends(valid_user)):
    # check device is owned
    # ToDo when there is a decision about the device_id, leave open

    temp_scenario_doc = Scenario(name=scenario_input.name,
                                 trigger_type=scenario_input.trigger_type,
                                 trigger_id=None,
                                 owner_id=owner_id,
                                 conditions=[],
                                 actions=[],)

    temp_scenario_doc = await temp_scenario_doc.insert()

    scenario_id = temp_scenario_doc.id

    if isinstance(scenario_input.trigger, TimeTriggerInput):
        trigger_doc = TimeTrigger(**scenario_input.trigger.model_dump(), scenario_id=scenario_id)
    elif isinstance(scenario_input.trigger, TimePeriodInput):
        trigger_doc = TimePeriod(**scenario_input.trigger.model_dump(), scenario_id=scenario_id)

    await trigger_doc.insert()

    condition_ids: list[PydanticObjectId] = []
    for cond_input in scenario_input.conditions:
        cond_doc = DeviceStateCondition(**cond_input.model_dump(), scenario_id=scenario_id)
        await cond_doc.insert()
        condition_ids.append(cond_doc.id)

    action_ids: list[PydanticObjectId] = []
    for cond_input in scenario_input.actions:
        cond_doc = DeviceAction(**cond_input.model_dump(), scenario_id=scenario_id)
        await cond_doc.insert()
        action_ids.append(cond_doc.id)

    temp_scenario_doc.conditions = condition_ids
    temp_scenario_doc.actions = action_ids
    temp_scenario_doc.trigger_id = trigger_doc.id

    await temp_scenario_doc.save()

    return temp_scenario_doc


@router.put("/scenarios/{scenario_id}",
            response_model=Scenario,
            # status_code=status.HTTP_204_NO_CONTENT,
            )
async def update_scenario(scenario_id: PydanticObjectId,
                          updated_scenario: ScenarioInput,
                          owner_id: PydanticObjectId = Depends(valid_user)):
    scenario = await Scenario.find(Scenario.owner_id == owner_id,
                                   Scenario.id == scenario_id).first_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    # Delete the old associated documents
    await TimeTrigger.find({"scenario_id": scenario_id}).delete()
    await TimePeriod.find({"scenario_id": scenario_id}).delete()
    await DeviceStateCondition.find({"scenario_id": scenario_id}).delete()

    # Create and link the new primary trigger document
    trigger_data = updated_scenario.trigger

    if isinstance(trigger_data, TimeTriggerInput):
        trigger_doc = TimeTrigger(**trigger_data.model_dump(), scenario_id=scenario_id)
    elif isinstance(trigger_data, TimePeriodInput):
        trigger_doc = TimePeriod(**trigger_data.model_dump(), scenario_id=scenario_id)

    await trigger_doc.insert()

    # Create and link the new device state condition documents
    condition_ids: list[PydanticObjectId] = []
    for cond_input in updated_scenario.conditions:
        cond_doc = DeviceStateCondition(**cond_input.model_dump(), scenario_id=scenario_id)
        await cond_doc.insert()
        condition_ids.append(cond_doc.id)

    # Update the scenario document with the new data
    scenario.name = updated_scenario.name
    scenario.trigger_type = updated_scenario.trigger_type
    scenario.trigger_id = trigger_doc.id
    scenario.conditions = condition_ids
    await scenario.save()

    return scenario


@router.delete("/scenarios/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scenario(scenario_id: PydanticObjectId,
                          owner_id: PydanticObjectId = Depends(valid_user)):
    scenario = await Scenario.find(Scenario.owner_id == owner_id,
                                   Scenario.id == scenario_id).first_or_none()
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    # Delete all associated documents
    await TimeTrigger.find({"scenario_id": scenario_id}).delete()
    await TimePeriod.find({"scenario_id": scenario_id}).delete()
    await DeviceStateCondition.find({"scenario_id": scenario_id}).delete()
    await DeviceAction.find({"scenario_id": scenario_id}).delete()

    # Delete the scenario itself
    await scenario.delete()
