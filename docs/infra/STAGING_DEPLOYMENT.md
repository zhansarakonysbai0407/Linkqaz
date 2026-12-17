# Staging deployment

## Required GitHub configuration

Run the **LinkQaz staging deployment** workflow manually from `main`.

Workflow input:
- `api_base_url`: the public HTTPS API origin configured in the staging reverse proxy (for example, `https://api.example.com`; do not include `/api/v1`).
- `deploy`: leave false to publish versioned images only; set true to deploy to the host.

Configure these repository/environment secrets before enabling deployment:
- `STAGING_HOST`: DNS name or IP of the staging Linux host.
- `STAGING_USER`: SSH deployment user with permission to run Docker Compose.
- `STAGING_SSH_KEY`: private key for that user; add the matching public key to the host.
- `STAGING_ENV_FILE`: multiline environment file containing at minimum `POSTGRES_PASSWORD`, `JWT_SECRET`, and `CORS_ORIGINS`. Never commit this file.

The workflow publishes immutable images to GHCR tagged with the commit SHA. If `deploy` is selected, it copies the staging Compose file and environment file to `~/linkqaz-staging`, pulls those exact images, starts services, and checks the frontend and API readiness endpoints.

## Host prerequisites

- Linux host with Docker Engine and the Docker Compose v2 plugin.
- Outbound access to GitHub Container Registry.
- Inbound HTTPS reverse proxy and TLS certificate configured separately. Proxy the frontend to `127.0.0.1:3000` and the API paths to `127.0.0.1:8000`; set the matching public API origin as the workflow input and the frontend origin in `CORS_ORIGINS`. The frontend image uses this same build-time API origin in its Content Security Policy `connect-src` allowlist, so browser API calls are permitted only to the configured API origin and the frontend's own origin. Set `PUBLIC_BASE_URL` in the staging environment file to the canonical HTTPS frontend origin.
- Firewall should not expose the database or Redis ports publicly. The staging Compose file binds API and web ports to loopback only.

## Rollback

Keep the previous `BACKEND_IMAGE` and `FRONTEND_IMAGE` SHA tags. To roll back, edit the remote `.env` to those prior immutable tags, then run:

```bash
cd ~/linkqaz-staging
docker compose -f compose.yml pull
docker compose -f compose.yml up -d --remove-orphans
curl --fail http://127.0.0.1:8000/ready
```

## Current limitation

No staging host, SSH key, domain, TLS proxy, or staging environment secrets are provisioned by this repository. The workflow can publish images once run from `main`; the remote deployment job requires the secrets and host prerequisites above. Do not enable deployment until those are configured.
