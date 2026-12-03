# LessonHub Work Log

Use this file as a short handoff between project sessions. Add a dated entry after each work session, noting changes, checks, decisions, and next steps. Never put API keys, passwords, session tokens, student data, or temporary public tunnel URLs here.

## 2026-12-04 — Temporary demo and handoff

- Started a Cloudflare Quick Tunnel to the local app for a temporary demo. Cloudflare Access was enabled for an allowed email recipient. Quick Tunnels are for testing, have no uptime guarantee, and are not production hosting.
- Restarted the backend with the current tunnel origin in `CORS_ORIGINS`, secure cookies enabled, and the existing development SQLite database preserved at `%LOCALAPPDATA%\LessonHub\local-dev\lessonfoundry.db`.
- Verified `GET /health/ready` and `GET /` return HTTP 200. A CORS preflight for the tunnel origin also returned HTTP 200 with the expected allow-origin header.
- The tunnel URL and Groq key are intentionally omitted. The tunnel origin was supplied at process startup; it is not a permanent application setting. A new tunnel URL requires updating the backend origin allowlist and restarting the backend.
- No application source changes were made for the tunnel, and no new code commit was created in this session. The local `.env` is ignored by Git and must stay untracked.
- At the start of this session, the latest project-feature commit on `Vishwas-gits/lessonhub` was `19509029166e89802f06b0b84a9c3d46d08c6672` (`Make logout tests independent from frontend build`). Earlier commits include classroom access (`f7e5b5f`) and production deployment preparation (`183f343`). This work log was published separately in documentation commit `4892b97`.
- Git workspace note: the checked-out `main` tracks `origin/main` (`vijaybabu2007/codeX`), while `lessonhub-publish` tracks `lessonhub/main`. Git reports no merge base between these branches, so inspect and reconcile changes deliberately before committing or pushing; do not force-push.

### Next steps

- For another temporary demo, start a new Quick Tunnel, allowlist its new HTTPS origin, and keep both the backend and tunnel running. Use demo data only.
- For reliable public hosting, choose and evaluate an always-on deployment option; a Quick Tunnel is not a production host.
- Before future commits, confirm the intended branch and review `git status`/diffs so the ignored `.env` and unrelated branch changes are not included.
