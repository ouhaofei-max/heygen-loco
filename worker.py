import os
import time
import redis
from rq import Queue, Connection, Worker
from typing import Dict

from local_heygen import LocalHeyGenVideoGenerator
import webhook_store

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def process_event_download(event_id: int, event_data: Dict):
    """Function that actually downloads the video and updates DB status. Suitable for RQ workers."""
    generator = LocalHeyGenVideoGenerator(api_key=os.getenv('HEYGEN_API_KEY', ''))
    generator.set_output_directory("videos")
    try:
        webhook_store.update_event_status(event_id, 'processing')
        video_url = event_data.get('url') or event_data.get('video_url')
        if not video_url:
            webhook_store.update_event_status(event_id, 'no_url')
            return
        video_id = event_data.get('video_id') or f'event_{event_id}'
        out_dir = os.path.join(generator.output_base_dir, 'webhook')
        os.makedirs(out_dir, exist_ok=True)
        filename = os.path.join(out_dir, f"{video_id}.mp4")
        generator._download_video(video_url, filename)
        webhook_store.update_event_status(event_id, 'completed', video_url=video_url)
    except Exception as e:
        webhook_store.update_event_status(event_id, f'failed: {e}')


def run_worker():
    """Start an RQ worker listening to 'heygen' queue."""
    redis_conn = redis.from_url(REDIS_URL)
    q = Queue('heygen', connection=redis_conn)
    with Connection(redis_conn):
        worker = Worker(['heygen'])
        worker.work()


if __name__ == '__main__':
    run_worker()
