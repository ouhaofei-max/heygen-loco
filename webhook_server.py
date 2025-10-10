from fastapi import FastAPI, Request, Header, HTTPException
from fastapi.responses import PlainTextResponse
import os
import concurrent.futures
import asyncio
from typing import Dict

from local_heygen import LocalHeyGenVideoGenerator
import webhook_store

# Optional Redis queue support
REDIS_URL = os.getenv("REDIS_URL")
USE_QUEUE = bool(REDIS_URL)
if USE_QUEUE:
    import redis
    from rq import Queue

API_SECRET = os.getenv("HEYGEN_WEBHOOK_SECRET")
HEYGEN_API_KEY = os.getenv("HEYGEN_API_KEY")

app = FastAPI()
executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)
generator = LocalHeyGenVideoGenerator(api_key=HEYGEN_API_KEY)
generator.set_output_directory("videos")

# ensure DB exists
webhook_store.init_db()


def _process_avatar_success(event_id: int, event_data: Dict):
    # Update status to processing
    try:
        webhook_store.update_event_status(event_id, "processing")
        video_url = event_data.get("url") or event_data.get("video_url")
        if not video_url:
            webhook_store.update_event_status(event_id, "no_url")
            return

        # Choose filename based on video_id (store in 'videos/<video_id>.mp4')
        video_id = event_data.get("video_id") or f"event_{event_id}"
        out_dir = os.path.join(generator.output_base_dir, "webhook")
        os.makedirs(out_dir, exist_ok=True)
        filename = os.path.join(out_dir, f"{video_id}.mp4")

        # Download using generator's helper
        generator._download_video(video_url, filename)
        webhook_store.update_event_status(event_id, "completed", video_url=video_url)
    except Exception as e:
        webhook_store.update_event_status(event_id, f"failed: {e}")


@app.options("/heygen/webhook")
async def preflight():
    # HeyGen will perform OPTIONS check with 1s timeout; respond quickly
    return PlainTextResponse("ok", status_code=200)


@app.post("/heygen/webhook")
async def heygen_webhook(request: Request, x_heygen_signature: str | None = Header(None)):
    # Simple secret check - HeyGen may support different header names; use a secret if configured
    if API_SECRET:
        sig = x_heygen_signature
        if sig != API_SECRET:
            raise HTTPException(status_code=403, detail="invalid secret")

    payload = await request.json()
    event_type = payload.get("event_type")
    event_data = payload.get("event_data", {})

    # Persist the event and return immediately
    event_id = webhook_store.insert_event(event_type, event_data)

    # Enqueue background processing for success events
    if event_type == "avatar_video.success":
        if USE_QUEUE:
            # push to RQ queue 'heygen'
            redis_conn = redis.from_url(REDIS_URL)
            q = Queue('heygen', connection=redis_conn)
            # import worker function dynamically to avoid circular imports
            from worker import process_event_download
            q.enqueue(process_event_download, event_id, event_data)
        else:
            loop = asyncio.get_event_loop()
            # Run blocking download in threadpool
            loop.run_in_executor(executor, _process_avatar_success, event_id, event_data)
    elif event_type == "avatar_video.fail":
        webhook_store.update_event_status(event_id, "failed_event")

    return {"ok": True, "event_id": event_id}


if __name__ == "__main__":
    import uvicorn
    webhook_store.init_db()
    uvicorn.run(app, host="0.0.0.0", port=8000)
