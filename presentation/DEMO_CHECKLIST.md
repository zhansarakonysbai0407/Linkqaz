# LinkQaz — Live Demo Checklist

Use this checklist before the defense. Demo with synthetic data only.

## Before the defense
- [ ] Start the full stack with `docker compose up --build`.
- [ ] Confirm the frontend at `http://localhost:3000`.
- [ ] Confirm API readiness at `http://localhost:8000/ready`.
- [ ] Prepare a demo creator account and a memorable username.
- [ ] Add one safe sample outbound URL (for example, `https://example.com`).
- [ ] Prepare a short bio and one collaboration request message.
- [ ] Keep a second browser window or private window ready for the public page.
- [ ] Close tabs containing credentials, environment files, admin consoles, or real user data.

## Two-minute demonstration
1. Sign in and show the creator dashboard.
2. Edit the display name and bio.
3. Add a link and publish the creator page.
4. Open `/u/{username}` in a logged-out/private window.
5. Click the outbound link, return to Analytics, and show the click count.
6. Submit the collaboration form from the public page.
7. Return to Lead Inbox and show the new request.
8. Change its status to `contacted` or `qualified`.

## Fallback plan
- If a provider integration is unavailable, demonstrate the core profile, publish, click tracking, and lead inbox flow without AI/Telegram.
- If the local app cannot start, use screenshots and the passing Playwright browser test evidence; clearly state that screenshots are a fallback, not a live demo.
- Do not claim public production hosting: the verified runtime is Docker Compose and GitHub Actions CI.

## Evidence links
- Repository: https://github.com/zhansarakonysbai0407/Linkqaz
- Latest full CI: https://github.com/zhansarakonysbai0407/Linkqaz/actions/runs/50120841161
- Open PR (not merged): https://github.com/zhansarakonysbai0407/Linkqaz/pull/19
