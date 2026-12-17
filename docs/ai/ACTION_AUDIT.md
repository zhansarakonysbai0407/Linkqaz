# AI action audit trail and confirmation gates

## Current audited action

The current AI-enabled action is generate_bio_draft. Each attempt creates a metadata-only audit event containing:
- Creator ID (server-side ownership key; never exposed in the response).
- Action name.
- Prompt version.
- Status: started, succeeded, or failed.
- Confirmation-required flag.
- Creation timestamp.

The audit intentionally does not store the user's free-text brief, the provider prompt, the generated bio, bearer tokens, or provider credentials.

## API access

- POST /api/v1/ai/generate-bio creates an audit event and returns an editable draft.
- GET /api/v1/ai/audit returns up to 100 events for the authenticated creator only.
- The audit endpoint uses the same JWT authentication and creator scoping as other private dashboard endpoints.

## Human confirmation gate

Generating a bio does not write to the creator profile and does not publish the page. The response includes requires_confirmation: true. The creator must review the draft and explicitly submit the normal profile-save action. The audit event records that confirmation is required; it does not claim that the user approved or saved the draft.

## Failure behavior

- Missing AI provider configuration records a failed event before returning a safe 503 response.
- Provider/network/response validation failures record a failed event and return a safe 502 response.
- Successful generation records a succeeded event before returning the draft.

## Limitations

This audit trail covers the currently implemented AI bio action. LinkQaz does not yet run autonomous agent tools or execute arbitrary code changes. There are no tool-call traces or deployment actions to audit until a governed agent runtime is implemented.
