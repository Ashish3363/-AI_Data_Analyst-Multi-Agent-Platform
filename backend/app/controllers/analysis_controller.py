"""
Analysis Controller - Triggers orchestrator pipeline and SSE log streaming
POST /api/analyze/{dataset_id}
GET  /api/analyze/stream/{dataset_id}
"""
import json
import asyncio
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from bson import ObjectId
from app.database.mongodb import get_db
from app.services.orchestrator import run_pipeline, log_queue

router = APIRouter()


@router.post("/analyze/{dataset_id}")
async def analyze_dataset(dataset_id: str):
    """Trigger the multi-agent analysis pipeline for a given dataset."""
    db = get_db()

    # Validate dataset exists
    try:
        dataset = await db["datasets"].find_one({"_id": ObjectId(dataset_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid dataset ID format.")

    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    # Check if already analyzed successfully — avoid re-running
    existing = await db["analyses"].find_one(
        {"dataset_id": dataset_id, "status": "completed"}
    )
    if existing:
        return {
            "message": "Analysis already completed.",
            "analysis_id": str(existing["_id"]),
            "dataset_id": dataset_id,
        }

    # Create initial analysis record
    analysis_doc = {
        "dataset_id": dataset_id,
        "status": "running",
        "created_at": datetime.utcnow(),
    }
    analysis_result = await db["analyses"].insert_one(analysis_doc)
    analysis_id = str(analysis_result.inserted_id)

    # Pre-create the queue BEFORE starting the task so no messages are lost
    log_queue[dataset_id] = asyncio.Queue()

    # Run pipeline in background
    asyncio.create_task(run_pipeline(dataset_id, dataset["file_path"], analysis_id))

    return {"message": "Analysis started.", "analysis_id": analysis_id, "dataset_id": dataset_id}


@router.get("/analyze/stream/{dataset_id}")
async def stream_logs(dataset_id: str):
    """
    SSE endpoint for streaming real-time agent log messages.
    
    Race-condition-safe: if the pipeline already finished before the client
    connects, we check MongoDB status and immediately send the done event.
    """
    async def event_generator():
        db = get_db()

        # --- Fast-path: analysis already done before SSE connected ---
        try:
            doc = await db["analyses"].find_one({"dataset_id": dataset_id})
        except Exception:
            doc = None

        if doc and doc.get("status") in ("completed", "failed"):
            status = doc["status"]
            # Replay any stored log lines (if available)
            if event_type := ("done" if status == "completed" else "error"):
                yield f"data: {json.dumps({'type': event_type, 'message': 'Analysis already completed.'})}\n\n"
            return

        # --- Normal path: attach to live queue ---
        # Re-use existing queue if the task pre-created it; otherwise make one
        if dataset_id not in log_queue:
            log_queue[dataset_id] = asyncio.Queue()
        queue = log_queue[dataset_id]

        try:
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=90.0)
                    if msg == "__DONE__":
                        yield f"data: {json.dumps({'type': 'done', 'message': 'Analysis complete!'})}\n\n"
                        break
                    elif msg == "__ERROR__":
                        yield f"data: {json.dumps({'type': 'error', 'message': 'Analysis failed.'})}\n\n"
                        break
                    else:
                        yield f"data: {json.dumps({'type': 'log', 'message': msg})}\n\n"
                except asyncio.TimeoutError:
                    # Keep-alive ping so the browser doesn't close the connection
                    yield f"data: {json.dumps({'type': 'ping'})}\n\n"
                    # Also check DB in case the done signal was lost
                    try:
                        doc = await db["analyses"].find_one({"dataset_id": dataset_id})
                        if doc and doc.get("status") == "completed":
                            yield f"data: {json.dumps({'type': 'done', 'message': 'Analysis complete!'})}\n\n"
                            break
                    except Exception:
                        pass
        finally:
            log_queue.pop(dataset_id, None)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
