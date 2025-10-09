Release v1.0 - heygen-dify-plugin (cleaned)
=========================================

What changed
------------
- Migrated sequence allocation persistence from JSON (.heygen_gui_status.json) to SQLite (`download_queue.db`) with a `seq_alloc` table and atomic reserve/unreserve APIs.
- GUI: per-input manual sequence edit, automatic unreserve on cancel, and DB-backed reservation.
- Local downloader: atomic `.part` writes and DB unreserve on successful download.
- Security: removed embedded example key from repository root and added `.env.example` as the placeholder; do NOT commit `.env.heygen` with real keys.

How to use this cleaned repo
----------------------------
1. Clone or copy this repository.
2. Create a local `.env.heygen` from `.env.example` and fill your HEYGEN_API_KEY.

   cp .env.example .env.heygen
   # edit .env.heygen and set HEYGEN_API_KEY

3. Run tests:

   PYTHONPATH=. python3 scripts/test_seq_and_queue.py

Pushing to GitHub
------------------
1. Create a new empty repository on GitHub (or use an existing one).
2. Add remote and push the cleaned initial commit:

   git remote add origin git@github.com:YOUR_ORG/heygen-dify-plugin.git
   git push -u origin release/v1.0

Notes
-----
- This release intentionally removes previous VCS history for a clean public release. The original workspace directory (the one you copied from) still contains the old `.git` and history; this cleaned copy is safe to push as initial commit.
- Do a final secrets scan (gitleaks/truffleHog) before publishing to ensure no sensitive tokens remain.
