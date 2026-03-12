"""
Results Controller - Returns final analysis results for a dataset
GET /api/results/{dataset_id}
"""
from fastapi import APIRouter, HTTPException
from bson import ObjectId
from app.database.mongodb import get_db

router = APIRouter()


def serialize_doc(doc):
    """Convert MongoDB document to JSON-serializable dict."""
    if doc is None:
        return None
    doc["_id"] = str(doc["_id"])
    return doc


@router.get("/results/{dataset_id}")
async def get_results(dataset_id: str):
    """Retrieve final analysis results for a given dataset_id."""
    db = get_db()

    # Fetch the analysis document
    analysis = await db["analyses"].find_one({"dataset_id": dataset_id})
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found for this dataset.")

    return serialize_doc(analysis)


@router.get("/datasets")
async def list_datasets():
    """List all uploaded datasets."""
    db = get_db()
    cursor = db["datasets"].find({}).sort("upload_timestamp", -1).limit(20)
    datasets = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        if "upload_timestamp" in doc:
            doc["upload_timestamp"] = doc["upload_timestamp"].isoformat()
        datasets.append(doc)
    return {"datasets": datasets}
