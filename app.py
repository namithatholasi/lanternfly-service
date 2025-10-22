from flask import Flask, request, jsonify, render_template
from azure.storage.blob import BlobServiceClient, ContentSettings, PublicAccess
from werkzeug.utils import secure_filename
import os
from datetime import datetime

# --- Configuration ---
# Make sure you set this in your terminal before running:
# export AZURE_STORAGE_CONNECTION_STRING="your_connection_string_here"
CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = "lanternfly-images"

# --- Azure Blob Setup ---
bsc = BlobServiceClient.from_connection_string(CONNECTION_STRING)
cc = bsc.get_container_client(CONTAINER_NAME)

# Ensure the container exists and is public
try:
    cc.create_container(public_access=PublicAccess.Container)
except Exception:
    pass  # Container may already exist

# --- Flask App ---
app = Flask(__name__)

@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/v1/upload")
def upload():
    """Uploads an image to Azure Blob Storage."""
    if "file" not in request.files:
        return jsonify(ok=False, error="No file provided"), 400

    f = request.files["file"]

    if f.filename == "":
        return jsonify(ok=False, error="Empty filename"), 400

    # Sanitize and timestamp filename
    safe_name = secure_filename(f.filename)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    blob_name = f"{timestamp}-{safe_name}"

    try:
        # Upload to Azure Blob Storage
        cc.upload_blob(
            name=blob_name,
            data=f,
            overwrite=True,
            content_settings=ContentSettings(content_type=f.mimetype)
        )

        return jsonify(ok=True, url=f"{cc.url}/{blob_name}")

    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500


@app.get("/api/v1/gallery")
def gallery():
    """Lists all uploaded images."""
    try:
        blobs = [f"{cc.url}/{b.name}" for b in cc.list_blobs()]
        return jsonify(ok=True, gallery=blobs)
    except Exception as e:
        return jsonify(ok=False, error=str(e)), 500


@app.get("/api/v1/health")
def health():
    """Health check endpoint."""
    return jsonify(ok=True, status="healthy"), 200


# --- Run Flask ---
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
