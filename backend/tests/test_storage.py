"""StorageBackend (P1.3): upload and fetch work through the interface only."""

import pytest

from app.core.config import Settings
from app.core.storage import LocalStorage, S3Storage, build_storage


def test_local_put_url_delete(tmp_path):
    s = LocalStorage(tmp_path, "http://cdn.test/media/")
    s.put("listings/1/a.jpg", b"abc", "image/jpeg")
    assert (tmp_path / "listings/1/a.jpg").read_bytes() == b"abc"
    assert s.url("listings/1/a.jpg") == "http://cdn.test/media/listings/1/a.jpg"
    s.delete("listings/1/a.jpg")
    s.delete("listings/1/a.jpg")  # missing keys are ignored
    assert not (tmp_path / "listings/1/a.jpg").exists()


@pytest.mark.parametrize("key", ["../x.jpg", "/etc/passwd", "a/../../b", ""])
def test_keys_cannot_escape(tmp_path, key):
    with pytest.raises(ValueError):
        LocalStorage(tmp_path, "http://x").put(key, b"1", "image/jpeg")


class FakeS3:
    def __init__(self):
        self.objects, self.deleted = {}, []

    def put_object(self, **kw):
        self.objects[kw["Key"]] = kw

    def delete_object(self, **kw):
        self.deleted.append(kw["Key"])


def test_s3_backend_uses_client():
    fake = FakeS3()
    s = S3Storage("bucket", "https://media.example.com/", client=fake)
    s.put("products/2/b.jpg", b"img", "image/jpeg")
    put = fake.objects["products/2/b.jpg"]
    assert put["Bucket"] == "bucket" and put["Body"] == b"img" and put["ContentType"] == "image/jpeg"
    assert s.url("products/2/b.jpg") == "https://media.example.com/products/2/b.jpg"
    s.delete("products/2/b.jpg")
    assert fake.deleted == ["products/2/b.jpg"]


def test_backend_chosen_by_settings(tmp_path):
    base = dict(database_url="postgresql+psycopg://x@y/z", jwt_secret_key="k")
    assert isinstance(build_storage(Settings(**base, media_root=str(tmp_path))), LocalStorage)
    with pytest.raises(RuntimeError, match="S3_BUCKET"):
        build_storage(Settings(**base, storage_backend="s3"))
    with pytest.raises(RuntimeError, match="Unknown"):
        build_storage(Settings(**base, storage_backend="ftp"))
