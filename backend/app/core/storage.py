"""StorageBackend (P1.3, D3, DB3). Every image upload and URL goes through this interface,
so switching from local disk to S3-compatible storage (Cloudflare R2) is one .env change:

    STORAGE_BACKEND=local   files under MEDIA_ROOT, served by the API at MEDIA_URL_PATH
    STORAGE_BACKEND=s3      S3_BUCKET on S3_ENDPOINT_URL, public URLs from S3_PUBLIC_BASE_URL

Keys look like 'listings/12/3f9c...e1.jpg'. The database stores only keys, never URLs, so
moving storage never needs a data migration.
"""

from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Protocol

from app.core.config import Settings, get_settings


class StorageBackend(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> None: ...

    def delete(self, key: str) -> None:
        """Missing keys are ignored."""
        ...

    def url(self, key: str) -> str: ...


def _check_key(key: str) -> str:
    p = PurePosixPath(key)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"Bad storage key: {key!r}")
    return key


class LocalStorage:
    def __init__(self, root: str | Path, base_url: str):
        self.root = Path(root).resolve()
        self.base_url = base_url.rstrip("/")

    def _path(self, key: str) -> Path:
        return self.root / _check_key(key)

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".part")
        tmp.write_bytes(data)
        tmp.replace(path)  # never serve a half-written file

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def url(self, key: str) -> str:
        return f"{self.base_url}/{_check_key(key)}"


class S3Storage:
    """Any S3-compatible store. client is injectable for tests; otherwise boto3 is used."""

    def __init__(self, bucket: str, public_base_url: str, client=None, **client_kwargs):
        if client is None:
            import boto3  # imported here so local development never needs it configured

            client = boto3.client("s3", **client_kwargs)
        self.client = client
        self.bucket = bucket
        self.base_url = public_base_url.rstrip("/")

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=_check_key(key), Body=data, ContentType=content_type,
                               CacheControl="public, max-age=31536000, immutable")

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=_check_key(key))

    def url(self, key: str) -> str:
        return f"{self.base_url}/{_check_key(key)}"


def build_storage(settings: Settings) -> StorageBackend:
    if settings.storage_backend == "local":
        return LocalStorage(settings.media_root, settings.media_base_url)
    if settings.storage_backend == "s3":
        missing = [n for n in ("s3_bucket", "s3_public_base_url") if not getattr(settings, n)]
        if missing:
            raise RuntimeError(f"STORAGE_BACKEND=s3 needs {', '.join(m.upper() for m in missing)}")
        return S3Storage(
            settings.s3_bucket, settings.s3_public_base_url,
            endpoint_url=settings.s3_endpoint_url, region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id, aws_secret_access_key=settings.s3_secret_access_key,
        )
    raise RuntimeError(f"Unknown STORAGE_BACKEND {settings.storage_backend!r} (use local or s3)")


@lru_cache
def get_storage() -> StorageBackend:
    return build_storage(get_settings())
