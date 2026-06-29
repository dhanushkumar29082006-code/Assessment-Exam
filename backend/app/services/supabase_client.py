from supabase import create_client
from ..core.config import settings
try:
    from storage3.exceptions import StorageApiError
except Exception:
    StorageApiError = Exception
import mimetypes


class SupabaseClient:
    def __init__(self):
        self.client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

    def ensure_bucket(self, bucket: str = None):
        bucket = bucket or settings.SUPABASE_STORAGE_BUCKET
        try:
            return self.client.storage.get_bucket(bucket)
        except StorageApiError as exc:
            if getattr(exc, "message", "") != "Bucket not found":
                raise
            return self.client.storage.create_bucket(bucket)

    def upload_file(self, path: str, content: bytes, bucket: str = None):
        bucket = bucket or settings.SUPABASE_STORAGE_BUCKET
        self.ensure_bucket(bucket)
        content_type, _ = mimetypes.guess_type(path)
        options = {"content-type": content_type, "upsert": "true"} if content_type else {"upsert": "true"}
        return self.client.storage.from_(bucket).upload(path, content, options)

    def get_public_url(self, path: str, bucket: str = None):
        bucket = bucket or settings.SUPABASE_STORAGE_BUCKET
        return self.client.storage.from_(bucket).get_public_url(path)

