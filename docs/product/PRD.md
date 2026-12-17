# LinkQaz Product Requirements Document

- Status: MVP baseline; external validation and production rollout remain pending.
- Product: LinkQaz
- Market focus: creators and independent professionals in Kazakhstan.
- Primary platform: responsive web application.

## 1. Summary

LinkQaz is a creator mini-site and audience-contact platform. It lets a creator publish one public page containing a short profile and outbound links, track link clicks, and receive collaboration requests in a private inbox. An optional AI assistant drafts a creator bio; the creator remains responsible for reviewing and publishing it.

## 2. Problem hypothesis

Creators who promote work across several social networks may need one stable destination to introduce themselves and organize important links. They may also lose collaboration inquiries when visitors can only follow outbound links and have no simple way to contact the creator.

This is a product hypothesis, not a validated research conclusion. Interviews, observed user behavior, and conversion data are still required before claiming market demand.

## 3. Target users and jobs to be done

### Primary: independent creators
Examples include photographers, designers, educators, artists, local influencers, and other people who share work across social platforms.

Job: "When I share my profile on social media, help me give visitors one clear place to learn about me, open my important links, and contact me about collaboration."

### Secondary: visitors and potential collaborators
Job: "When I discover a creator, help me understand what they do, find the right destination, and send a collaboration request without searching for contact details."

## 4. Proposed value

- A public page with a shareable username URL.
- Creator-controlled profile and link management.
- Click counts for outbound links.
- A built-in collaboration request form and private inbox.
- Optional editable AI-generated bio drafts.
- Optional Telegram notifications configured by the creator.

## 5. MVP scope

### Included
1. Account registration, login, and logout.
2. Creator profile editing and page publishing.
3. Public creator profile route with active links.
4. Link create, edit, reorder, remove, and tracked redirect.
5. Owner-only click analytics.
6. Public collaboration form and owner-only lead inbox with status updates.
7. Optional AI bio generation and Telegram lead notifications.
8. Responsive dashboard and public page.
9. PostgreSQL-backed Docker Compose stack, migrations, health/readiness probes, CI, security checks, and browser regression tests.

### Excluded from current MVP
- Payment checkout, digital product fulfillment, and booking.
- Custom creator domains and paid subscriptions.
- Native iOS/Android applications.
- Automated marketing campaigns or CRM integrations beyond the current lead inbox.
- Production-scale Kubernetes, managed cloud deployment, full observability stack, and 100K-user performance claims.

## 6. Core user journeys

### Creator journey
1. Open LinkQaz and register.
2. Add a display name and bio.
3. Add and arrange important links.
4. Publish the creator page.
5. Share the public URL.
6. Review click analytics and collaboration requests.
7. Update lead statuses and optionally receive Telegram notifications.

### Visitor journey
1. Open a creator's public page.
2. Read the creator introduction.
3. Open a relevant external link or submit a collaboration request.
4. Receive confirmation after a valid request is submitted.

## 7. Product requirements

- Public pages must not reveal unpublished profiles.
- Creators must only access and mutate their own private profile, links, analytics, leads, and notification settings.
- Outbound links must be tracked through a redirect endpoint.
- Lead submissions must validate visitor input and be associated with the correct creator.
- AI output must be editable and must not publish without creator action.
- Optional provider failures must not prevent core profile and link functionality.
- The app must expose separate process health and database readiness checks.

## 8. Success metrics to establish

Baseline metrics are not yet available. During a pilot, measure:
- Registration completion rate.
- Percentage of creators who publish a page.
- Time from registration to first published page.
- Links added per published creator.
- Public page visits and outbound click-through rate.
- Collaboration form submission rate.
- Lead response/status update rate.
- Weekly active creators and creator retention.

Do not report numeric targets until a baseline or a clearly documented pilot hypothesis is established.

## 9. Validation plan

- Conduct Mom Test-style interviews with target creators and document verbatim evidence with consent.
- Observe creators attempting to create and share a page.
- Run a concierge pilot with a small group before scaling acquisition.
- Compare positioning and workflows against existing link-in-bio products.
- Record objections, activation blockers, and reasons users do not publish or return.
- Define kill/pivot criteria after initial evidence, not after invented assumptions.

## 10. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Low differentiation from existing link-in-bio tools | Test whether creator lead capture and local-market workflow solve a meaningful unmet need |
| Low activation | Observe onboarding and reduce time to first published page |
| Spam or abusive lead submissions | Input validation, honeypot, rate limiting, and moderation controls |
| Cross-account data exposure | Server-side ownership checks and negative authorization tests |
| AI-generated inaccurate bios | Keep drafts editable and require creator review |
| External provider outage | Timeouts, graceful errors, and preserve core page functionality |
| Production readiness gap | Do not claim production deployment until domain, TLS, infrastructure, backups, and observability are verified |

## 11. Open questions

- Which creator segment has the strongest recurring need?
- Is lead capture a meaningful differentiator versus a simple link page?
- Which local payment, booking, or commerce integrations matter most?
- What level of analytics is valuable without overwhelming new creators?
- What privacy, data retention, and anti-spam expectations do pilot users have?

## 12. Related artifacts

- MVP acceptance criteria: docs/product/MVP_ACCEPTANCE_CRITERIA.md
- QA plan: docs/qa/QA_TEST_PLAN.md
- Database recovery runbook: docs/infra/DATABASE_BACKUP_RESTORE.md
