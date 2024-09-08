from pathlib import Path

import click
import uvicorn
from click import Context
from loguru import logger

from manedge_device import config


@click.group()
@click.option("--env", default="dev", )
@click.pass_context
def device(ctx: Context, env: str):
    ctx.ensure_object(dict)
    ctx.obj["env"] = env

@device.command()
@click.option("--host", default="0.0.0.0")
@click.option("--port", default=8000)
@click.pass_context
def start(ctx, host, port):
    logger.info("Starting manedge backend", config.Settings.get_env_file(ctx.obj["env"]))

    uvicorn.run("manedge_device.app:create_app", host=host, port=port, reload=True,
                app_dir=str(Path(__file__).parent),
                env_file=config.Settings.get_env_file(ctx.obj["env"])
                )

