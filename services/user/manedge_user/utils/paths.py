import os
from pathlib import Path

from fastapi import HTTPException


def safe_path(assets_dir, filename: str) -> Path:
    full_path = os.path.abspath(os.path.join(assets_dir, filename))
    if not full_path.startswith(assets_dir):
        raise HTTPException(status_code=400, detail="Invalid file path")
    return Path(full_path)
