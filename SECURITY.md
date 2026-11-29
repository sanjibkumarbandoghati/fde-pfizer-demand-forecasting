# Security policy

## Public-release checklist

- Never commit `.env`, `.streamlit/secrets.toml`, API keys, access tokens, or private certificates.
- Use GitHub secret scanning and rotate a credential immediately if it is exposed.
- Confirm that every file under `data-pack/` is synthetic and cleared for public distribution before publishing.
- Keep server-side model calls disabled for anonymous public deployments unless authentication, rate limiting, and spend monitoring are in place.
- Use HTTPS in deployment and restrict `ALLOWED_ORIGINS` to exact trusted origins when a separate frontend is required.

## Reporting

For a suspected secret exposure, revoke the credential first, then open a private
security report with the repository owner. Do not post credentials in an issue.
