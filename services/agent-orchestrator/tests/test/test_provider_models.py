"""One provider, many models (M-016 / F-057).

An endpoint and a key serve several model ids — the Kilo gateway alone offers a
free router and a paid model on one key. The record therefore carries
``models`` (default first) and keeps ``model`` as the single spelling every
reader already uses, so an old body that sends only ``model`` still validates.
"""
from __future__ import annotations

import pytest

from app.models.providers import MAX_MODELS, validate_provider
from app.settings.registry import SettingValueError

BASE = {
    "kind": "kilo",
    "name": "Kilo",
    "base_url": "https://ai-gateway.kilo.ai/api/v1",
    "secret_ref": "env://QA_KILO_API_KEY",
    "timeout": 60,
    "retry": 0,
    "headers": {},
    "enabled": True,
}


def test_only_model_still_validates_and_becomes_a_one_item_list() -> None:
    record = validate_provider("p-kilo", {**BASE, "model": "kilo-auto/free"})

    assert record["model"] == "kilo-auto/free"
    assert record["models"] == ["kilo-auto/free"]


def test_model_list_keeps_the_named_default_first_and_dedupes() -> None:
    record = validate_provider(
        "p-kilo",
        {
            **BASE,
            "model": "meta/muse-ember-1.1:free",
            "models": [
                "kilo-auto/free",
                "meta/muse-ember-1.1:free",
                "anthropic/claude-sonnet-4.5",
                "kilo-auto/free",
            ],
        },
    )

    assert record["models"] == [
        "meta/muse-ember-1.1:free",
        "kilo-auto/free",
        "anthropic/claude-sonnet-4.5",
    ]
    # The two spellings never disagree.
    assert record["model"] == record["models"][0]


def test_models_without_model_uses_the_first_entry() -> None:
    record = validate_provider(
        "p-kilo", {**BASE, "models": ["kilo-auto/free", "anthropic/claude-sonnet-4.5"]}
    )

    assert record["model"] == "kilo-auto/free"
    assert len(record["models"]) == 2


def test_a_provider_without_any_model_is_refused() -> None:
    with pytest.raises(SettingValueError) as caught:
        validate_provider("p-kilo", {**BASE})

    assert caught.value.code == "invalid_type"


def test_an_empty_model_list_is_refused() -> None:
    with pytest.raises(SettingValueError) as caught:
        validate_provider("p-kilo", {**BASE, "models": []})

    assert caught.value.code == "invalid_type"


def test_an_oversized_model_list_is_refused() -> None:
    with pytest.raises(SettingValueError) as caught:
        validate_provider(
            "p-kilo", {**BASE, "models": [f"m-{index}" for index in range(MAX_MODELS + 1)]}
        )

    assert caught.value.code == "invalid_type"


def test_a_blank_model_name_inside_the_list_is_refused() -> None:
    with pytest.raises(SettingValueError) as caught:
        validate_provider("p-kilo", {**BASE, "models": ["kilo-auto/free", "  "]})

    assert caught.value.code == "invalid_type"
