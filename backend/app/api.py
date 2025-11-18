# backend/app/api.py
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import logging
from typing import List

from backend.app import metadata_store
from .logging_utils import LOGGER_NAME
from .models import (
    InitUploadRequest, InitUploadResponse,
    FinalizeRequest, FileMetaResponse
)
# from . import metadata_store, storage_gcs, utils_merkle
from .adk_client import get_file_insight
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import Response

logger = logging.getLogger(LOGGER_NAME)
router = APIRouter(prefix="")

import uuid
import datetime as dt


@router.post("/upload/init", response_model=InitUploadResponse)
async def init_upload(req: InitUploadRequest):
    file_id = f"file_{uuid.uuid4().hex}"
    chunk_size = 5 * 1024 * 1024  # 5MB POC chunk size

    metadata_store.create_file_meta(file_id, {
        "file_name": req.file_name,
        "file_type": req.file_type,
        "size_bytes": req.size_bytes,
        "chunk_size": chunk_size,
        "chunk_count": 0,
        "status": "UPLOADING",
        "created_at": dt.datetime.utcnow().isoformat()
    })

    logger.info("upload_init", extra={"file_id": file_id})

    return InitUploadResponse(file_id=file_id, chunk_size=chunk_size)


@router.post("/upload/{file_id}/chunk")
async def upload_chunk(
    file_id: str,
    index: int = Form(...),
    hash: str = Form(...),
    chunk: UploadFile = File(...)
):
    content = await chunk.read()

    # store encrypted chunk in GCS
    gcs_path = storage_gcs.upload_chunk_to_gcs(file_id, index, content)

    # write metadata
    metadata_store.add_chunk_meta(file_id, index, {
        "index": index,
        "hash": hash,
        "gcs_path": gcs_path
    })

    logger.info(
        "chunk_upload_ok",
        extra={"file_id": file_id, "index": index, "size_bytes": len(content)}
    )
    return {"status": "ok"}


@router.post("/upload/{file_id}/finalize")
async def finalize_upload(file_id: str, req: FinalizeRequest):
    chunks = metadata_store.get_all_chunk_meta(file_id)
    if not chunks:
        raise HTTPException(status_code=400, detail="No chunks uploaded")

    # build hash-array in order
    hashes = [c["hash"] for c in sorted(chunks, key=lambda x: x["index"])]

    computed_root = utils_merkle.build_merkle_root(hashes)

    if computed_root != req.merkle_root:
        metadata_store.update_file_meta(file_id, {
            "status": "FAILED",
            "chunk_count": req.chunk_count,
            "merkle_root": req.merkle_root,
        })

        logger.error(
            "merkle_mismatch",
            extra={"file_id": file_id, "expected": computed_root, "got": req.merkle_root}
        )
        raise HTTPException(status_code=400, detail="Merkle root mismatch")

    metadata_store.update_file_meta(file_id, {
        "status": "VERIFIED",
        "chunk_count": req.chunk_count,
        "merkle_root": req.merkle_root,
    })

    logger.info("file_verified", extra={"file_id": file_id})

    # === ADK agent integration ===
    file_meta = metadata_store.get_file_meta(file_id)
    issues = []  # Could be populated from logs for advanced insights

    insight = await get_file_insight(file_id, file_meta, issues)

    metadata_store.update_file_meta(file_id, {"insight": insight})

    return {"status": "VERIFIED", "insight": insight}


@router.get("/meta/{file_id}", response_model=FileMetaResponse)
async def file_meta(file_id: str):
    meta = metadata_store.get_file_meta(file_id)
    if not meta:
        raise HTTPException(status_code=404, detail="File not found")

    return FileMetaResponse(
        file_id=file_id,
        file_name=meta["file_name"],
        file_type=meta["file_type"],
        size_bytes=meta["size_bytes"],
        chunk_count=meta.get("chunk_count", 0),
        status=meta["status"],
        created_at=meta["created_at"]
    )


@router.get("/download/{file_id}")
async def download_info(file_id: str):
    meta = metadata_store.get_file_meta(file_id)
    if not meta:
        raise HTTPException(status_code=404, detail="File not found")

    chunks = metadata_store.get_all_chunk_meta(file_id)
    return {
        "file_meta": meta,
        "chunks": sorted(chunks, key=lambda x: x["index"]),
        "merkle_root": meta.get("merkle_root"),
    }

@router.get("/download/{file_id}/chunk/{index}")
async def download_chunk(file_id: str, index: int):
    """
    Return a single encrypted chunk as raw bytes so the client
    can reconstruct the full encrypted file and decrypt locally.
    """
    chunk_meta = metadata_store.get_chunk_meta(file_id, index)
    if not chunk_meta:
        raise HTTPException(status_code=404, detail="Chunk not found")

    gcs_path = chunk_meta["gcs_path"]
    content = storage_gcs.download_chunk_from_gcs(gcs_path)

    logger.info(
        "chunk_download",
        extra={"file_id": file_id, "index": index, "size_bytes": len(content)},
    )

    return Response(content, media_type="application/octet-stream")

