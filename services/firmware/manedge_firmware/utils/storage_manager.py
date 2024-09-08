from config import settings
from minio_client import minio_client


async def upload_file(data, file, new_filename):
    metadata = {"device_type": data.device_type,
                "version": data.version,
                "expected_file_extension": data.extension}
    # Upload to MinIO
    minio_client.put_object(
        settings.minio_bucket,
        new_filename,
        file.file,
        length=-1,
        metadata=metadata,
        part_size=10 * 1024 * 1024
    )
