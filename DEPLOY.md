
## VPS deploy (added 2026-07-27)

Runs on the Hetzner box as `apps-audit-1`, behind Caddy: `audit.iswain.dev -> audit:8000`.

    rsync -az --exclude '.git' --exclude '.venv*' --exclude '__pycache__' --exclude 'data' \
      -e "ssh -i ~/.ssh/vps_deploy" ./ root@167.233.41.125:/opt/apps/audit-gen/
    ssh -i ~/.ssh/vps_deploy root@167.233.41.125 'cd /opt/apps && docker compose up -d --build audit'

**Do not pass `--delete` to that rsync.** The Dockerfile used to exist only on the
server and `--delete` removed it (2026-07-27), which broke the build until it was
reconstructed from the running image. It is now committed here, so a fresh sync
carries it — but `--delete` would still remove anything else server-side.

**Data lives in the named volume `apps_audit_data` mounted at `/app/data`.** Before
2026-07-27 the service had no volume at all, so `audits.db` sat inside the container
and was destroyed by every rebuild. Verified surviving a `--force-recreate`.

**`AUDIT_ADMIN_TOKEN` is set** in `/opt/apps/audit-gen/.env` (chmod 600). Without it
`/api/admin/stats` and `/api/admin/leads` are wide open — the gate is opt-in by
design. Both return 403 unauthenticated as of this deploy.

    curl -H "x-admin-token: <token>" https://audit.iswain.dev/api/admin/leads

**Leads are stored, never emailed.** `/api/lead` writes to SQLite and sends nothing
outward, so a submission produces no notification. Anyone running an outreach wave
against this needs to poll the admin endpoint or add a digest first.
