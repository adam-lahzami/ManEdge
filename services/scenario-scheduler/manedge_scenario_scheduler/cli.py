import asyncio
import logging
import os
from pathlib import Path

import click
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
from pymongo import AsyncMongoClient

from click import Context

from manedge_scenario_scheduler import config
from manedge_scenario_scheduler.app.trigger_checker import check_triggers
from manedge_scenario_scheduler.config import Settings
from manedge_scenario_scheduler.db import connect_to_db

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@click.group()
@click.option("--env", default="dev", )
@click.pass_context
def scenario_schedular(ctx: Context, env: str):
    ctx.ensure_object(dict)
    ctx.obj["env"] = env


@scenario_schedular.command()
@click.option("--host", default="0.0.0.0", help="Host to bind")
@click.option("--port", default=8000, help="Port to bind")
@click.option("--reload", is_flag=True, help="Enable reload")
@click.pass_context
def start(ctx, host, port, reload):
    logger.info("Starting manedge scenario_schedular backend", config.Settings.get_env_file(ctx.obj["env"]))

    environment = os.environ.get("ENVIRONMENT")
    settings = Settings.load(environment)

    async def run_scheduler():
        logging.info("Starting manedge scenario_schedular backend...")
        client: AsyncMongoClient = await connect_to_db()

        scheduler = AsyncIOScheduler(timezone="UTC")

        # scheduler.add_job(check_triggers, 'interval', minutes=1)
        trigger = CronTrigger(second=50)
        scheduler.add_job(check_triggers, trigger, coalesce=True)
        scheduler.start()

        logging.info("Scheduler started. Checking for triggers every minute (at sec 50).")

        # Keep the main event loop running
        try:
            while True:
                await asyncio.sleep(60)
        except (KeyboardInterrupt, SystemExit):
            logging.info("Scheduler shutting down.")
            scheduler.shutdown()

        await client.close()

    asyncio.run(run_scheduler())
