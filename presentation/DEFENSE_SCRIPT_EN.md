# LinkQaz — Defense Speaker Script (English)

Use this as a simple spoken script. Adjust the wording to match what is actually visible in the live demo.

## Slide 1 — Product
"Hello everyone. Our project is LinkQaz. It is a platform where creators can build one public page for their important links and collaboration inquiries. The problem we are exploring is that creators often share content across several platforms, while followers need a simple way to find links and contact them. Our product hypothesis is that one organized page and a private inquiry inbox can make this interaction easier. We have implemented the MVP, but customer demand still needs to be validated through real interviews."

## Slide 2 — MVP flow
"The main flow is simple. A creator registers, edits a profile, adds links, and publishes a public page. Visitors can open the page without logging in and follow the creator's links. LinkQaz records outbound clicks. Visitors can also submit a collaboration inquiry, which is stored in the creator's private inbox. We also provide optional AI-assisted bio drafting and Telegram notifications."

## Slide 3 — Architecture
"The frontend is built with React and Vite and served by Nginx. It communicates with a FastAPI backend. The backend handles authentication, validates requests, checks resource ownership, and stores application data in PostgreSQL. Alembic manages database migrations. Docker Compose allows us to run the stack consistently in local development and CI. We integrate an OpenAI-compatible API for bio drafts and the Telegram Bot API for notifications. Email delivery uses SMTP; we do not count SMTP as a third HTTP API."

## Slide 4 — Engineering evidence
"We use automated checks to reduce regressions. The latest full CI run completed all six jobs successfully. It includes 97 backend tests, 9 frontend component tests, a production frontend build, Docker Compose runtime checks, database migrations, a backup and restore exercise, responsive browser tests, dependency audits, workflow validation, and secret scanning. This is evidence for the tested CI environment, not proof of a production deployment."

## Slide 5 — Live demo
"Now I will demonstrate the main user journey. First, I sign in to the creator dashboard. I update the profile and add a link. Then I publish the page and open it in a logged-out browser window. I click the link and return to Analytics to show the tracked click. Finally, I submit a collaboration request and show that it appears in the private Lead Inbox. This demonstrates the main path from profile discovery to inquiry."

## Slide 6 — Reliability and limitations
"We have implemented authentication controls, ownership checks, readiness and liveness endpoints, security headers, dependency audits, secret scanning, and a PostgreSQL backup and restore process tested in CI. However, the product is not yet deployed to a public production environment. We have not registered and connected the .kz domain, provisioned Kubernetes, completed full observability, or run progressive load tests. We also still need more customer interviews and another qualifying external HTTP API integration."

## Slide 7 — Conclusion
"To conclude, LinkQaz has a working MVP foundation: creator profiles, public links, click analytics, and collaboration inquiries. The next milestone is not simply adding more features. It is validating the workflow with real creators, improving the integrations, and deploying the platform with production-grade monitoring and reliability. Thank you. We are ready for your questions."

## Short Q&A answers

**Is LinkQaz in production?**  
"No. We have verified the application in Docker Compose and GitHub Actions CI. Public production hosting is still a remaining task."

**Have you interviewed 15 creators?**  
"We do not claim that. Structured customer interviews and usability sessions are still planned validation work."

**What AI functionality is implemented?**  
"An optional AI-assisted bio draft. The creator reviews and edits the draft; it is not an autonomous software engineering agent."

**Which external integrations are implemented?**  
"An OpenAI-compatible HTTP API, Telegram Bot API, and SMTP email delivery. SMTP is not a third HTTP API, so that strict requirement remains open."

**What is the strongest technical evidence?**  
"The latest successful CI run: backend and frontend tests, production build, Compose runtime, migrations, backup/restore, responsive browser checks, security and dependency scans."

**What is the main limitation?**  
"Customer validation and production readiness. We need real creator feedback, a public deployment, stronger observability, and progressive load testing."

## Presentation reminders
- Keep the live demo under two minutes.
- Use synthetic demo data only.
- Do not claim paid users, completed interviews, production hosting, Kubernetes, or load-test results.
- If a provider fails, demonstrate the core profile, publish, click tracking, and lead inbox flow.
