# AI tool registry and permission boundaries

## Registry

Source: backend/app/ai_tools.py

The registry describes each tool's name, purpose, required permission, whether it has side effects, whether explicit confirmation is required, and whether it is enabled.

| Tool | Permission | Side effects | Confirmation | Enabled |
| --- | --- | --- | --- | --- |
| generate_bio_draft | creator:read | No | No write confirmation needed | Yes |
| save_creator_profile | creator:write | Yes | Required | No |
| publish_creator_page | creator:publish | Yes | Required | No |
| delete_creator_account | creator:delete | Yes | Required | No |

## Enforcement

- The authenticated creator API route calls the registry before invoking bio drafting.
- The current bio draft action is read-only: it returns text and records audit metadata.
- Profile updates and publishing remain ordinary authenticated user actions, not AI-callable tools.
- Mutating tools are disabled by default. Passing a permission or confirmation flag does not enable them.
- Unknown tool names and missing permissions are rejected.

## Enabling future tools

A future tool must not be enabled by simply adding a handler. Before enablement:
1. Define a least-privilege permission and validate ownership server-side.
2. Classify side effects and data sensitivity.
3. Add a confirmation gate for writes, publishing, external messages, payments, or deletion.
4. Record invocation, outcome, actor, and confirmation metadata in the audit trail without logging secrets or unnecessary personal content.
5. Add negative authorization tests and deterministic CI tests.
6. Document rollback and failure behavior.

## Scope limitation

This is a safe registry foundation for the current AI bio feature. It is not a multi-agent graph orchestrator and does not execute arbitrary code, shell commands, deployments, or autonomous repository changes.
