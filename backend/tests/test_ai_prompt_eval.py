import pytest

from app.ai_prompts import (
    BIO_PROMPT_VERSION,
    BIO_SYSTEM_PROMPT,
    build_bio_user_prompt,
    normalize_bio_output,
)


@pytest.mark.parametrize(
    ("language", "tone", "brief"),
    [
        ("English", "professional and friendly", "I create travel videos and city guides."),
        ("Russian", "warm and personal", "Я фотографирую природу и городскую жизнь."),
        ("Kazakh", "creative and energetic", "Мен шығармашылық жобалар мен саяхат туралы жазамын."),
    ],
)
def test_bio_prompt_eval_preserves_creator_constraints(language, tone, brief):
    prompt = build_bio_user_prompt(
        username="demo_creator",
        display_name="Demo Creator",
        brief=brief,
        language=language,
        tone=tone,
    )

    assert BIO_PROMPT_VERSION == "bio-v1.0.0"
    assert language in prompt
    assert tone in prompt
    assert brief in prompt
    assert "Do not add facts" in prompt
    assert "Do not invent credentials" in BIO_SYSTEM_PROMPT


def test_bio_output_eval_normalizes_quotes_and_whitespace():
    assert normalize_bio_output('  "Travel creator sharing local stories."  ') == (
        "Travel creator sharing local stories."
    )


def test_bio_output_eval_enforces_public_profile_length():
    result = normalize_bio_output("A" * 700)
    assert len(result) == 500


@pytest.mark.parametrize("value", ["", "   ", '""', "''"])
def test_bio_output_eval_rejects_empty_content(value):
    with pytest.raises(ValueError, match="empty bio"):
        normalize_bio_output(value)


def test_bio_output_eval_rejects_non_text_content():
    with pytest.raises(ValueError, match="non-text"):
        normalize_bio_output(None)
