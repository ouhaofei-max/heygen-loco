import os
import requests
import json

HEYGEN_API_KEY = os.getenv('HEYGEN_API_KEY')
BASE = 'https://api.heygen.com/v1/webhook'


def add_endpoint(url: str, events: list):
    resp = requests.post(f"{BASE}/endpoint.add", headers={
        'Content-Type': 'application/json',
        'X-Api-Key': HEYGEN_API_KEY
    }, json={
        'url': url,
        'events': events
    })
    resp.raise_for_status()
    return resp.json()


def list_endpoints():
    resp = requests.get(f"{BASE}/endpoint.list", headers={'X-Api-Key': HEYGEN_API_KEY, 'Accept': 'application/json'})
    resp.raise_for_status()
    return resp.json()


def update_endpoint(endpoint_id: str, url: str, events: list):
    resp = requests.patch(f"{BASE}/endpoint.update", headers={
        'Content-Type': 'application/json',
        'X-Api-Key': HEYGEN_API_KEY
    }, json={
        'endpoint_id': endpoint_id,
        'url': url,
        'events': events
    })
    resp.raise_for_status()
    return resp.json()


def delete_endpoint(endpoint_id: str):
    resp = requests.delete(f"{BASE}/endpoint.delete?endpoint_id={endpoint_id}", headers={'X-Api-Key': HEYGEN_API_KEY, 'accept': 'application/json'})
    resp.raise_for_status()
    return resp.json()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['add', 'list', 'update', 'delete'])
    parser.add_argument('--url')
    parser.add_argument('--events', help='comma separated events', default='avatar_video.success')
    parser.add_argument('--endpoint-id')
    args = parser.parse_args()
    events = [e.strip() for e in args.events.split(',') if e.strip()]
    if args.action == 'add':
        print(add_endpoint(args.url, events))
    elif args.action == 'list':
        print(json.dumps(list_endpoints(), indent=2))
    elif args.action == 'update':
        print(update_endpoint(args.endpoint_id, args.url, events))
    elif args.action == 'delete':
        print(delete_endpoint(args.endpoint_id))
