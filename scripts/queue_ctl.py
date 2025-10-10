#!/usr/bin/env python3
"""
Queue control CLI for download_queue.db
Commands:
  list [--limit N]
  cancel <id>
  retry <id>
"""
import argparse
from download_queue import list_tasks, cancel_task, retry_task

p = argparse.ArgumentParser()
sp = p.add_subparsers(dest='cmd')

p_list = sp.add_parser('list')
p_list.add_argument('--limit', type=int, default=50)

p_cancel = sp.add_parser('cancel')
p_cancel.add_argument('id', type=int)

p_retry = sp.add_parser('retry')
p_retry.add_argument('id', type=int)

args = p.parse_args()
if args.cmd == 'list':
    rows = list_tasks(limit=args.limit)
    for r in rows:
        print(f"{r['id']:>4} {r['status']:8} attempts={r['attempts']}/{r['max_attempts']} path={r['local_path']} url={r['video_url']}")
elif args.cmd == 'cancel':
    n = cancel_task(args.id)
    print('Canceled' if n else 'No rows changed')
elif args.cmd == 'retry':
    n = retry_task(args.id)
    print('Retried' if n else 'No rows changed')
else:
    p.print_help()
