"""Versioned, testable prompts for LinkQaz AI-assisted creator workflows."""

BIO_PROMPT_VERSION = "bio-v1.0.0"
BIO_SYSTEM_PROMPT = (
    "You write clear, authentic creator profile bios. "
    "Do not invent credentials, awards, clients, or measurable results. "
    "Use only facts supplied by the creator. Return only the bio text."
)


def build_bio_user_prompt(
    *,
    username: str,
    display_name: str,
    brief: str,
    language: str,
    tone: str,
) -> str:
    """Build the versioned user prompt from validated creator-provided fields."""
    return (
        "Write a concise creator bio for a public profile. "
        "Return only the bio, without quotation marks or a heading. "
        "Maximum 500 characters. Do not add facts that are not in the creator details. "
        f"Language: {language}. Tone: {tone}. "
        f"Creator username: {username}. Creator name: {display_name}. "
        f"Creator details: {brief}"
    )


def normalize_bio_output(raw: str) -> str:
    """Normalize provider output and enforce the public profile's length limit."""
    if not isinstance(raw, str):
        raise ValueError("AI provider returned a non-text bio")
    bio = raw.strip().strip('"').strip("'").strip()
    if not bio:
        raise ValueError("AI provider returned an empty bio")
    return bio[:500]
