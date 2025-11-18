# backend/app/metadata_store.py
from google.cloud import firestore

db = firestore.Client()
COLLECTION = "files"


def create_file_meta(file_id: str, payload: dict):
    db.collection(COLLECTION).document(file_id).set(payload)


def update_file_meta(file_id: str, payload: dict):
    db.collection(COLLECTION).document(file_id).update(payload)


def add_chunk_meta(file_id: str, idx: int, payload: dict):
    db.collection(COLLECTION).document(file_id) \
        .collection("chunks") \
        .document(str(idx)).set(payload)


def get_file_meta(file_id: str):
    doc = db.collection(COLLECTION).document(file_id).get()
    return doc.to_dict() if doc.exists else None


def get_all_chunk_meta(file_id: str):
    coll = db.collection(COLLECTION).document(file_id).collection("chunks")
    return [d.to_dict() for d in coll.stream()]

def get_chunk_meta(file_id: str, idx: int):
    """
    Return metadata for a specific chunk index, or None if not found.
    """
    doc = (
        db.collection(COLLECTION)
        .document(file_id)
        .collection("chunks")
        .document(str(idx))
        .get()
    )
    return doc.to_dict() if doc.exists else None