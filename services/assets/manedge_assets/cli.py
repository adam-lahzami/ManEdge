from pathlib import Path

import click
from loguru import logger

from manedge_assets import config
import uvicorn
from click import Context


@click.group()
@click.option("--env", default="dev", )
@click.pass_context
def assets(ctx: Context, env: str):
    ctx.ensure_object(dict)
    ctx.obj["env"] = env


@assets.command()
@click.option("--host", default="0.0.0.0", help="Host to bind")
@click.option("--port", default=8000, help="Port to bind")
@click.option("--reload", is_flag=True, help="Enable reload")
@click.pass_context
def start(ctx, host, port, reload):
    logger.info("Starting manedge backend", config.Settings.get_env_file(ctx.obj["env"]))
    uvicorn.run("manedge_assets.app:create_app", host=host, port=port, reload=True,
                app_dir=str(Path(__file__).parent),
                env_file=config.Settings.get_env_file(ctx.obj["env"])
                )
