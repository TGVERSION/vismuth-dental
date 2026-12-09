"""Диспетчеризация варианта `sp12` в общем потоке и пересборке сводки."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.models.questionnaire import Questionnaire
from app.services import questionnaire_flow
from app.services import questionnaire_process
from app.services.dental_sp12.flow import build_sp12_descriptor
from app.services.questionnaire_flow import apply_answer, build_step_descriptor
from sp12_helpers import questionnaire, walk


def db_stub():
    return MagicMock(commit=AsyncMock(), refresh=AsyncMock(), get=AsyncMock())


def test_descriptor_dispatches_sp12_before_the_standard_dental_flow():
    descriptor = asyncio.run(build_step_descriptor(None, questionnaire()))

    assert descriptor.step_type == "sp12_form"
    assert descriptor.dental_form == "sp12"
    assert descriptor.dental["form"] == "sp12"


def test_standard_dental_still_uses_old_descriptor():
    legacy = Questionnaire(
        kind="dental",
        dental_form=None,
        status="in_progress",
        current_step="dental_reason",
        dental_answers={"flow_version": 2},
    )

    descriptor = asyncio.run(build_step_descriptor(None, legacy))

    assert descriptor.step_type == "chip_groups"
    assert descriptor.dental_form is None
    assert descriptor.dental is not None and descriptor.dental.get("form") != "sp12"


def test_answer_is_saved_through_sp12_flow_and_committed():
    q = questionnaire()
    db = db_stub()

    descriptor, truncated, should_process = asyncio.run(apply_answer(
        db, q, step_key="sp12_about", fields={"filled_by": "patient"},
    ))

    assert descriptor.step_key == "sp12_exam_year"
    assert descriptor.step_type == "sp12_form"
    assert truncated is False
    assert should_process is False
    assert q.dental_answers["fields"]["filled_by"] == "patient"
    assert q.current_step == "sp12_exam_year"
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(q)


def test_sp12_validation_errors_are_mapped_to_http_statuses():
    q = questionnaire()
    db = db_stub()

    with pytest.raises(HTTPException) as error:
        asyncio.run(apply_answer(db, q, step_key="sp12_about", fields={}))
    assert error.value.status_code == 400
    assert "Заполните поле" in error.value.detail

    with pytest.raises(HTTPException) as error:
        asyncio.run(apply_answer(
            db, q, step_key="sp12_about", fields={"filled_by": "patient"}, revision=7,
        ))
    assert error.value.status_code == 409
    assert "Ответы изменились" in error.value.detail


def test_started_invite_continues_through_dispatch(monkeypatch):
    q = questionnaire(status="invited", invite_expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc))
    db = db_stub()
    db.get = AsyncMock(return_value=SimpleNamespace(access_until=None))
    monkeypatch.setattr(questionnaire_flow, "ensure_clinic_subscription_active", lambda clinic: None)

    descriptor, _, _ = asyncio.run(apply_answer(
        db, q, step_key="sp12_about", fields={"filled_by": "patient"},
    ))

    assert q.status == "in_progress"
    assert descriptor.step_key == "sp12_exam_year"


def test_expired_invite_returns_410_even_for_sp12(monkeypatch):
    q = questionnaire(status="invited", invite_expires_at=datetime(2020, 1, 1, tzinfo=timezone.utc))
    db = db_stub()
    db.get = AsyncMock(return_value=SimpleNamespace(access_until=None))
    monkeypatch.setattr(questionnaire_flow, "ensure_clinic_subscription_active", lambda clinic: None)

    with pytest.raises(HTTPException) as error:
        asyncio.run(apply_answer(db, q, step_key="sp12_about", fields={"filled_by": "patient"}))

    assert error.value.status_code == 410


def test_completed_sp12_descriptor_is_done():
    q = walk(questionnaire())

    descriptor = asyncio.run(build_step_descriptor(None, q))

    assert descriptor.step_key == "done"
    assert descriptor.completed is True


def test_summary_rebuild_uses_sp12_rules_not_old_dental_summary():
    q = walk(questionnaire())
    db = MagicMock(commit=AsyncMock())

    asyncio.run(questionnaire_process._rebuild_dental_summary(db, q))

    assert "sp12" in q.structured
    assert "sp12_paper_form" in q.structured
    assert q.structured["complaints"] == ""
    assert q.processing_status == "done"
    db.commit.assert_awaited_once()


def test_summary_rebuild_keeps_standard_dental_behaviour():
    legacy = Questionnaire(
        kind="dental",
        dental_form=None,
        status="completed",
        current_step="done",
        dental_answers={"flow_version": 2},
    )
    db = MagicMock(commit=AsyncMock())

    asyncio.run(questionnaire_process._rebuild_dental_summary(db, legacy))

    assert "sp12" not in legacy.structured
    assert "paper_form" in legacy.structured
    assert legacy.processing_status == "done"


def test_registry_api_still_sees_dental_kind_for_sp12():
    """Вариант не меняет kind: регистратура и статистика работают по `dental`."""
    q = questionnaire()

    assert q.kind == "dental"
    assert q.dental_form == "sp12"
    assert build_sp12_descriptor(q).dental_form == "sp12"
