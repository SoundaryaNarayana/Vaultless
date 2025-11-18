# frontend/streamlit_app.py

import streamlit as st
import requests
import math
import hashlib
from cryptography.fernet import Fernet

BACKEND_URL = "http://localhost:8000"   # Change to Cloud Run URL when deployed


# ========= ENCRYPTION HELPERS ========= #

def encrypt_bytes(data: bytes, key: bytes) -> bytes:
    """Encrypt using Fernet symmetric encryption."""
    f = Fernet(key)
    return f.encrypt(data)


def decrypt_bytes(token: bytes, key: bytes) -> bytes:
    f = Fernet(key)
    return f.decrypt(token)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ========= MERKLE TREE ========= #

def build_merkle_root(hashes_hex):
    """Build a Merkle Root from list of hex hashes (strings)."""
    if not hashes_hex:
        return ""
    level = hashes_hex
    while len(level) > 1:
        new_level = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            new_level.append(sha256_hex((left + right).encode()))
        level = new_level
    return level[0]


# ========= STREAMLIT UI ========= #

st.set_page_config(page_title="Zero-Knowledge Storage", layout="centered")
st.title("🔐 Zero-Knowledge Storage on GCP (POC)")
st.caption("Upload → Encrypt → Chunk → Store on GCP → Verify → AI Insight")

st.divider()

uploaded = st.file_uploader("Upload PDF / Excel / CSV", type=["pdf", "xlsx", "csv"])

if uploaded:
    file_bytes = uploaded.read()
    file_name = uploaded.name
    size_bytes = len(file_bytes)

    st.info(f"File selected: **{file_name}** ({size_bytes / (1024*1024):.2f} MB)")

    if st.button("🔒 Encrypt & Upload to GCP"):
        # --- Encrypt locally --- #
        with st.spinner("Encrypting file locally..."):
            key = Fernet.generate_key()   # Local key
            encrypted_bytes = encrypt_bytes(file_bytes, key)

        st.success("File encrypted locally. Backend & GCP never see plaintext.")
        st.code(f"🔑 SAVE THIS KEY: {key.decode()}", language="bash")
        st.warning("If you lose the key, the file cannot be decrypted.")

        # ---- INIT UPLOAD ---- #
        init_payload = {
            "file_name": file_name,
            "file_type": file_name.split(".")[-1],
            "size_bytes": len(encrypted_bytes),
        }
        resp = requests.post(f"{BACKEND_URL}/upload/init", json=init_payload)
        resp.raise_for_status()
        init_data = resp.json()
        file_id = init_data["file_id"]
        chunk_size = init_data["chunk_size"]

        st.write(f"📁 File ID: `{file_id}`")
        st.write(f"Chunk size: {chunk_size / (1024*1024):.2f} MB")

        # ---- SPLIT & UPLOAD CHUNKS ---- #
        total = len(encrypted_bytes)
        chunks_count = math.ceil(total / chunk_size)
        st.write(f"Total chunks to upload: **{chunks_count}**")

        chunk_hashes = []
        progress = st.progress(0)

        for idx in range(chunks_count):
            start = idx * chunk_size
            end = min(start + chunk_size, total)
            chunk = encrypted_bytes[start:end]

            h = sha256_hex(chunk)
            chunk_hashes.append(h)

            files = {"chunk": ("chunk", chunk, "application/octet-stream")}
            data = {"index": str(idx), "hash": h}

            r = requests.post(f"{BACKEND_URL}/upload/{file_id}/chunk", files=files, data=data)
            r.raise_for_status()

            progress.progress((idx + 1) / chunks_count)

        # ---- FINALIZE ---- #
        st.info("Computing Merkle Root…")
        merkle_root = build_merkle_root(chunk_hashes)

        final_payload = {"chunk_count": chunks_count, "merkle_root": merkle_root}
        r = requests.post(f"{BACKEND_URL}/upload/{file_id}/finalize", json=final_payload)
        r.raise_for_status()

        result = r.json()
        st.success("Upload verified ✔")
        st.json(result)

        # Store in session for quick reuse
        st.session_state["last_file_id"] = file_id
        st.session_state["last_key"] = key.decode()
        st.balloons()

st.divider()
st.header("⬇ Download & Decrypt")

default_file_id = st.session_state.get("last_file_id", "")
default_key = st.session_state.get("last_key", "")

file_id_input = st.text_input("Enter File ID", value=default_file_id)
enc_key_input = st.text_input("Enter Encryption Key", type="password", value=default_key)

if st.button("Download & Decrypt File"):
    if not file_id_input or not enc_key_input:
        st.error("Provide File ID and Encryption Key.")
    else:
        try:
            st.info("Fetching chunk info…")
            resp = requests.get(f"{BACKEND_URL}/download/{file_id_input}")
            resp.raise_for_status()
            data = resp.json()

            chunks = data["chunks"]
            meta = data["file_meta"]
            merkle_root_server = data.get("merkle_root")

            st.write(f"File: **{meta['file_name']}**")
            st.write(f"Chunks: **{len(chunks)}**")

            # Download each encrypted chunk
            output_encrypted = b""
            local_hashes = []
            bar = st.progress(0)

            for i, ch in enumerate(chunks):
                idx = ch["index"]
                chunk_resp = requests.get(
                    f"{BACKEND_URL}/download/{file_id_input}/chunk/{idx}"
                )
                chunk_resp.raise_for_status()
                chunk_bytes = chunk_resp.content

                output_encrypted += chunk_bytes
                local_hashes.append(sha256_hex(chunk_bytes))
                bar.progress((i + 1) / len(chunks))

            # Verify Merkle root locally
            st.info("Verifying Merkle Root locally…")
            local_merkle = build_merkle_root(local_hashes)

            if merkle_root_server and local_merkle != merkle_root_server:
                st.error("Merkle verification failed! Data may be corrupted.")
                st.stop()
            else:
                st.success("Merkle Root verified ✅")

            # Decrypt using provided key
            try:
                decrypted = decrypt_bytes(output_encrypted, enc_key_input.encode())
            except Exception as e:
                st.error(f"Decryption failed. Check your key. Details: {e}")
                st.stop()

            st.success("File decrypted successfully 🎉")

            # Offer download
            st.download_button(
                "⬇ Download Decrypted File",
                data=decrypted,
                file_name=meta["file_name"],
                mime="application/octet-stream",
            )

        except Exception as e:
            st.error(f"Download/decrypt failed: {e}")
