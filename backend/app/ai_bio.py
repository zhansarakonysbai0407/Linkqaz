import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class BioProviderNotConfigured(Exception):
    pass


class BioProviderError(Exception):
    pass


def generate_bio(description: str) -> str:
    """Generate a bio draft through an OpenAI-compatible chat-completions API."""
    api_key = os.getenv("AI_API_KEY", "").strip()
    if not api_key:
        raise BioProviderNotConfigured

    base_url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("AI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0.7,
        "max_tokens": 180,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Write one concise, authentic creator bio in first person. "
                    "Use the supplied facts only. Do not invent achievements, "
                    "credentials, contact details, or personal information. "
                    "Return only the bio, maximum 500 characters."
                ),
            },
            {"role": "user", "content": description},
        ],
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))
        suggestion = result["choices"][0]["message"]["content"].strip()
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise BioProviderError("The AI bio provider could not generate a suggestion.") from exc
    if not suggestion:
        raise BioProviderError("The AI provider returned an empty suggestion.")
    return suggestion[:500]
