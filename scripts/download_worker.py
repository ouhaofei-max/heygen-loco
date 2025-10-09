#!/usr/bin/env python3
"""
Simple worker that processes the SQLite download queue (download_queue.db) using LocalHeyGenVideoGenerator._download_video.
Usage:
  python3 scripts/download_worker.py --db download_queue.db
"""
import time
import argparse
import traceback
from download_queue import init_db, get_next, mark_in_progress, mark_done, mark_failed
from local_heygen import LocalHeyGenVideoGenerator
import os

parser = argparse.ArgumentParser()
parser.add_argument('--db', default='download_queue.db')
parser.add_argument('--poll-interval', type=int, default=5)
parser.add_argument('--api-key', default=None)
parser.add_argument('--concurrency', type=int, default=2)
args = parser.parse_args()


def _download_with_strategy(gen: LocalHeyGenVideoGenerator, vurl: str, lpath: str, max_attempts: int = 3):
    import requests
    attempt = 0
    backoff = 1
    while attempt < max_attempts:
        attempt += 1
        try:
            if gen:
                gen._download_video(vurl, lpath)
            else:
                os.makedirs(os.path.dirname(lpath), exist_ok=True)
                with requests.get(vurl, stream=True, timeout=60) as r:
                    r.raise_for_status()
                    tmp = lpath + '.part'
                    with open(tmp, 'wb') as fh:
                        for chunk in r.iter_content(chunk_size=8192):
                            if not chunk:
                                continue
                            fh.write(chunk)
                            fh.flush()
                            try:
                                os.fsync(fh.fileno())
                            except Exception:
                                pass
                    os.replace(tmp, lpath)
            return True, None
        except Exception as e:
            # inspect requests HTTPError
            try:
                import requests
                if isinstance(e, requests.exceptions.HTTPError) and getattr(e, 'response', None) is not None:
                    code = e.response.status_code
                    if code in (403, 404):
                        # unrecoverable
                        return False, f"HTTP {code}: {e.response.text[:200]}"
                    # for 429/5xx, retry with backoff
            except Exception:
                pass
            # exponential backoff
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
            last_err = str(e)
    return False, last_err


def main():
    db = args.db
    init_db(db)
    api_key = args.api_key or os.getenv('HEYGEN_API_KEY')
    gen = LocalHeyGenVideoGenerator(api_key=api_key) if api_key else None
    print('Worker started; polling queue', db, 'concurrency=', args.concurrency)

    from concurrent.futures import ThreadPoolExecutor, as_completed

    executor = ThreadPoolExecutor(max_workers=args.concurrency)

    try:
        while True:
            tasks = []
            # pick up to concurrency pending tasks
            for _ in range(args.concurrency):
                t = get_next(db)
                if not t:
                    break
                tasks.append(t)

            if not tasks:
                time.sleep(args.poll_interval)
                continue

            futures = {}
            for t in tasks:
                tid = t['id']
                vurl = t['video_url']
                lpath = t['local_path']
                mark_in_progress(tid, db)
                futures[executor.submit(_download_with_strategy, gen, vurl, lpath, t.get('max_attempts', 3))] = t

            for fut in as_completed(futures):
                t = futures[fut]
                tid = t['id']
                try:
                    ok, err = fut.result()
                    if ok:
                        mark_done(tid, db)
                        print('Task done', tid)
                    else:
                        print('Task failed', tid, err)
                        mark_failed(tid, err, db)
                except Exception as e:
                    print('Worker exception for task', tid, e)
                    mark_failed(tid, str(e), db)

    except KeyboardInterrupt:
        print('Worker interrupted')
    finally:
        executor.shutdown(wait=True)


if __name__ == '__main__':
    main()
