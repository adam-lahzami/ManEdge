from pathlib import Path

import click
from loguru import logger

import uvicorn
from click import Context

from manedge_firmware import config


@click.group()
@click.option("--env", default="dev", )
@click.pass_context
def firmware(ctx: Context, env: str):
    ctx.ensure_object(dict)
    ctx.obj["env"] = env

@firmware.command()
@click.option("--host", default="0.0.0.0")
@click.option("--port", default=8000)
@click.pass_context
def start(ctx, host, port):
    logger.info("Starting manedge backend", config.Settings.get_env_file(ctx.obj["env"]))

    uvicorn.run("manedge_firmware.app:create_app", host=host, port=port, reload=True,
                app_dir=str(Path(__file__).parent),
                env_file=config.Settings.get_env_file(ctx.obj["env"])
                )

