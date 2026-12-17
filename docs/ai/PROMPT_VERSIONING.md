# AI bio prompt versioning and evaluation

## Current prompt

- Version: bio-v1.0.0
- Source: backend/app/ai_prompts.py
- Purpose: generate an editable creator bio draft from user-provided profile details.
- Safety: the system prompt tells the provider not to invent credentials, awards, clients, or measurable results.
- Publication: AI output is returned as a draft. The creator must explicitly save the profile; generation does not publish or persist it.

## Change process

1. Change the prompt in the versioned module.
2. Increment BIO_PROMPT_VERSION for any behaviorally meaningful prompt change.
3. Add or update offline evaluation cases covering language, tone, factual grounding, empty output, and length.
4. Run backend tests and review output quality with human evaluators before deployment.
5. Record model/provider changes separately from prompt-version changes.
6. Do not put API keys, real personal data, or private lead content in evaluation fixtures.

## Automated evaluation

The offline test suite verifies:
- Language, tone, and creator-provided brief are included in the constructed prompt.
- The prompt explicitly discourages invented credentials and facts.
- Output normalization removes wrapping whitespace/quotes.
- Empty or non-text outputs are rejected.
- Bio output is capped at 500 characters.

These are deterministic guardrail tests, not a semantic benchmark of a live model. No model-quality score or external-provider evaluation is claimed until a representative, consented evaluation dataset and human rubric exist.
