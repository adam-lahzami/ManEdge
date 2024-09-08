from datetime import timedelta

from .minio_client import minio_client

from manedge_user.config import settings


async def upload_file(file, new_filename):
    # Upload to MinIO
    minio_client.put_object(
        settings.minio_bucket,
        new_filename,
        file.file,
        length=-1,
        part_size=10 * 1024 * 1024
    )

def get_presigned_url(bucket: str, object_name: str, expiry_seconds: int = 3600) -> str:
    url = minio_client.presigned_get_object(
        bucket_name=bucket,
        object_name=object_name,
        expires=timedelta(seconds=expiry_seconds)
    )
    # Optional: replace internal hostname with public-facing one
    return url.replace("minio:9000", "your-domain.com")
