Release v1.0 - Cleaned release

This release was created as a cleaned package of the HeyGen local tooling.

Security audit and remediation performed on 2025-10-10:

- Rotated and revoked exposed HeyGen API keys and webhook secrets (rotated by repository owner).
- Removed `.env.heygen` from the repository tip and replaced historical occurrences of the secrets with placeholders via `git-filter-repo`.
- Removed raw gitleaks JSON reports from the repository tip and uploaded a sanitized report to the GitHub Release.

A backup branch `backup-before-history-rewrite` preserves the pre-rewrite history in the remote repository for recovery purposes. If you have local clones or forks, please re-clone or reset after this history rewrite.

If you have questions or need assistance, contact the repository owner.
