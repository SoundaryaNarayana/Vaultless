# backend/app/models.py
from pydantic import BaseModel


class InitUploadRequest(BaseModel):
    file_name: str
    file_type: str
    size_bytes: int


class InitUploadResponse(BaseModel):
    file_id: str
    chunk_size: int


class FinalizeRequest(BaseModel):
    chunk_count: int
    merkle_root: str


class FileMetaResponse(BaseModel):
    file_id: str
    file_name: str
    file_type: str
    size_bytes: int
    chunk_count: int
    status: str
    created_at: str
