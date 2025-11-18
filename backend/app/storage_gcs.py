# backend/app/storage_gcs.py
from google.cloud import storage

BUCKET_NAME = "zks-poc-files"
client = storage.Client()


def upload_chunk_to_gcs(file_id: str, index: int, data: bytes) -> str:
    bucket = client.bucket(BUCKET_NAME)
    blob_name = f"files/{file_id}/chunk_{index}"
    blob = bucket.blob(blob_name)
    blob.upload_from_string(data)
    return blob_name


def download_chunk_from_gcs(path: str) -> bytes:
    bucket = client.bucket(BUCKET_NAME)
    blob = bucket.blob(path)
    return blob.download_as_bytes()
