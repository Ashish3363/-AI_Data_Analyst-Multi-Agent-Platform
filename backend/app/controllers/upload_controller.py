"""
Upload Controller - Handles CSV file upload endpoint
POST /api/upload
"""
import os
import shutil
from fastapi import APIRouter, UploadFile, File, HTTPException
from datetime import datetime
import pandas as pd
from bson import ObjectId
from app.database.mongodb import get_db
from app.models.dataset_model import DatasetResponse

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=DatasetResponse)
async def upload_dataset(file: UploadFile = File(...)):
    """Upload a CSV dataset file and persist metadata to MongoDB."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    # Read file into pandas to extract metadata
    contents = await file.read()
    try:
        import io
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

    # Save the file to disk
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        f.write(contents)

    # Prepare dataset document
    dataset_doc = {
        "filename": file.filename,
        "upload_timestamp": datetime.utcnow(),
        "file_path": file_path,
        "num_rows": int(df.shape[0]),
        "num_cols": int(df.shape[1]),
        "columns": list(df.columns),
    }

    # Insert into MongoDB
    db = get_db()
    result = await db["datasets"].insert_one(dataset_doc)
    dataset_id = str(result.inserted_id)

    return DatasetResponse(
        dataset_id=dataset_id,
        filename=file.filename,
        upload_timestamp=dataset_doc["upload_timestamp"].isoformat(),
        num_rows=dataset_doc["num_rows"],
        num_cols=dataset_doc["num_cols"],
        columns=dataset_doc["columns"],
        message="Dataset uploaded successfully.",
    )
