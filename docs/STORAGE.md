# Storage finding: single VPS

Phase 8, 2026-10-17. Keep the implemented local logo storage. The selected deployment is one Docker VPS with a named volume, not ephemeral/serverless hosting. Inspection of the existing container returned:

```text
docker inspect strivxqr-backend-1 --format '{{range .Mounts}}{{.Type}} {{.Name}} {{.Destination}}{{println}}{{end}}'
volume strivxqr_logos /data/logos
docker volume inspect strivxqr_logos --format '{{.Name}} {{.Driver}}'
strivxqr_logos local
```

Compose mounts `logos:/data/logos`; the non-root backend uses this directory. The existing backup procedure includes a separate logo archive. A named volume is not an off-host backup: protect and restore it together with PostgreSQL and recovery secrets, and do not run `docker compose down -v`. Verify the mount on the actual VPS; its deployment/backup schedule has not been exercised remotely.

Uploads require authenticated admin access and the existing CSRF/TOTP checks. The backend accepts PNG/JPEG/WebP, at most 1 MiB and 4096 pixels per side, reencodes to a metadata-free PNG up to 512 pixels and uses a random 48-hex key. Public logo reads accept only that exact PNG key shape. Logos are intentionally public branding assets; customer notes/drafts are never files. Existing tests exercise upload authorization, SVG rejection/reencoding and metadata removal. Old unreferenced logos still require cautious cleanup after a backup; no automatic garbage collector is claimed.

QR PNG/SVG bytes are generated on demand behind authenticated admin download routes and encode the configured app origin plus immutable slug. No QR object needs persistence or a CDN bucket.

No memory/S3/R2 abstraction, boto3 dependency, object-storage credentials or unused selector is introduced. `OBJECT_STORAGE_BACKEND`, `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` and `S3_PUBLIC_BASE_URL` are **not implemented settings** in this version; do not configure them expecting a storage switch. There is no ephemeral memory logo backend in production. Automated logo tests use isolated temporary directories.

If deployment later needs multiple hosts or durable remote object storage, add and test a storage interface then: memory for tests only, S3-compatible/R2 adapter, private credentials, safe keys/content limits and explicit startup rejection of ephemeral production storage. Keep public branding access separate from private data. No R2 setup or live S3 compatibility test is claimed today because that infrastructure is unnecessary for the approved VPS design.
