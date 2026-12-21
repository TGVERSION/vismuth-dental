"""Снимок варианта `sp12` в персональной ссылке, схемы и публичные ответы."""

import asyncio
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.questionnaire import Questionnaire
from app.routers import public_questionnaire as public
from app.schemas.clinic import ClinicCreate, ClinicPatch, ClinicRead, DentalForm
from app.schemas.clinic_admin import MyClinicRead
from app.schemas.questionnaire import (
    PublicInviteResponse,
    QuestionnaireAnswerRequest,
    StepDescriptorResponse,
)
from app.services import questionnaire_invites as invites
from app.services.clinic_access import clinic_to_read_fields
from app.services.dental_sp12.flow import build_sp12_descriptor
from app.services.dental_sp12.questions import CURRENT_VERSION
from app.services.questionnaire_invites import SP12_TEST_BIRTH_DATE


def _clinic(**overrides):
    base = {
        "id": uuid4(),
        "questionnaire_kind": "dental",
        "dental_form": "sp12",
        "name": "СП № 12",
        "phone": "+7 343 000-00-00",
        "email": None,
        "logo_url": None,
        "brand_color": None,
        "button_color": None,
        "doctors_limit": 10,
        "public_slug": "sp12-clinic",
        "access_until": date(2030, 1, 1),
        "access_type": "trial",
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "updated_at": None,
        "deleted_at": None,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class InviteDB:
    def __init__(self):
        self.added = []

    def add(self, item):
        self.added.append(item)

    async def commit(self):
        pass

    async def refresh(self, item):
        pass


def create_sp12_invite(clinic, birth_date=date(1980, 2, 3)):
    db = InviteDB()
    questionnaire, token = asyncio.run(invites.create_invite(
        db, clinic,
        last_name="Иванова", first_name="Ольга", middle_name="Сергеевна",
        created_by_membership_id=None, birth_date=birth_date,
    ))
    return questionnaire, token, db


def test_sp12_invite_requires_birth_date(monkeypatch):
    monkeypatch.setattr(invites, "ensure_clinic_subscription_active", lambda clinic: None)
    db = InviteDB()

    with pytest.raises(HTTPException) as error:
        asyncio.run(invites.create_invite(
            db, _clinic(),
            last_name="Иванова", first_name="Ольга", middle_name=None,
            created_by_membership_id=None,
        ))

    assert error.value.status_code == 400
    assert error.value.detail == "Укажите дату рождения"
    assert db.added == []


def test_sp12_invite_snapshots_form_step_and_birth_date(monkeypatch):
    monkeypatch.setattr(invites, "ensure_clinic_subscription_active", lambda clinic: None)
    questionnaire, token, db = create_sp12_invite(_clinic())

    assert token
    assert questionnaire.kind == "dental"
    assert questionnaire.dental_form == "sp12"
    assert questionnaire.current_step == "sp12_about"
    assert questionnaire.dental_answers == {
        "variant": "sp12",
        "version": CURRENT_VERSION,
        "fields": {"birth_date": "1980-02-03"},
        "completed_steps": [],
        "revision": 0,
        "patient_name_known": True,
        "patient_sex": "female",
        "general_link": False,
    }
    assert db.added == [questionnaire]


def test_standard_dental_invite_keeps_current_flow(monkeypatch):
    monkeypatch.setattr(invites, "ensure_clinic_subscription_active", lambda clinic: None)
    questionnaire, _, _ = create_sp12_invite(
        _clinic(dental_form="standard"), birth_date=None,
    )

    assert questionnaire.dental_form == "standard"
    assert questionnaire.current_step == "dental_reason"
    assert questionnaire.dental_answers["flow_version"] == 2


def test_legacy_clinic_without_dental_form_defaults_to_standard(monkeypatch):
    monkeypatch.setattr(invites, "ensure_clinic_subscription_active", lambda clinic: None)
    clinic = _clinic()
    del clinic.dental_form

    questionnaire, _, _ = create_sp12_invite(clinic, birth_date=None)

    assert questionnaire.dental_form == "standard"
    assert questionnaire.current_step == "dental_reason"


def test_sp12_test_links_get_a_test_birth_date(monkeypatch):
    monkeypatch.setattr(invites, "ensure_clinic_subscription_active", lambda clinic: None)
    db = SimpleNamespace(add_all=MagicMock(), commit=AsyncMock())

    invites_list = asyncio.run(invites.create_test_invites(db, _clinic()))

    assert len(invites_list) == 5
    for questionnaire, token in invites_list:
        assert questionnaire.dental_form == "sp12"
        assert questionnaire.current_step == "sp12_about"
        assert questionnaire.dental_answers["fields"]["birth_date"] == SP12_TEST_BIRTH_DATE.isoformat()
        assert token


# --- схемы настроек --------------------------------------------------------


def test_clinic_dental_form_schemas_and_defaults():
    created = ClinicCreate(
        name="Тест", access_until=date(2030, 1, 1), access_type="trial",
    )
    assert created.dental_form == "standard"
    assert ClinicPatch().dental_form is None
    assert ClinicPatch(dental_form="sp12").dental_form == "sp12"
    assert ClinicCreate(
        name="Тест", access_until=date(2030, 1, 1), access_type="trial",
        dental_form="sp12",
    ).dental_form == "sp12"

    with pytest.raises(ValidationError):
        ClinicPatch(dental_form="sp13")
    with pytest.raises(ValidationError):
        ClinicCreate(
            name="Тест", access_until=date(2030, 1, 1), access_type="trial",
            dental_form="unknown",
        )


def test_dental_form_literal_values():
    assert set(DentalForm.__args__) == {"standard", "sp12"}


def test_clinic_read_and_my_clinic_read_expose_dental_form():
    clinic = _clinic()
    fields = clinic_to_read_fields(clinic)
    assert fields["dental_form"] == "sp12"

    read = ClinicRead(**fields)
    mine = MyClinicRead(
        clinic_id=clinic.id, clinic_name=clinic.name,
        clinic_public_slug=clinic.public_slug,
        clinic_public_url="https://example.test/q/sp12-clinic",
        questionnaire_kind="dental", dental_form="sp12",
        membership_id=uuid4(), is_clinic_admin=True, is_doctor=True,
    )

    assert read.dental_form == "sp12"
    assert mine.dental_form == "sp12"
    assert MyClinicRead(
        clinic_id=clinic.id, clinic_name=clinic.name,
        clinic_public_slug=clinic.public_slug,
        clinic_public_url="https://example.test/q/sp12-clinic",
        membership_id=uuid4(), is_clinic_admin=True, is_doctor=True,
    ).dental_form == "standard"


# --- публичные типы --------------------------------------------------------


def test_public_invite_and_step_schemas_carry_dental_form():
    invite = PublicInviteResponse(
        questionnaire_id=uuid4(), clinic_name="Тест", dental_form="sp12",
    )
    assert invite.dental_form == "sp12"
    assert PublicInviteResponse(
        questionnaire_id=uuid4(), clinic_name="Тест",
    ).dental_form == "standard"

    step = StepDescriptorResponse(step_key="sp12_about", step_type="sp12_form")
    assert step.fields == []
    assert step.dental_form is None
    assert StepDescriptorResponse(
        step_key="sp12_about", step_type="sp12_form",
        dental_form="sp12", fields=[{"key": "filled_by", "kind": "single"}],
    ).fields[0]["key"] == "filled_by"


def test_answer_request_accepts_flat_fields_map():
    payload = QuestionnaireAnswerRequest(
        step_key="sp12_allergy",
        fields={"allergy": "yes", "allergy_sources": ["penicillins"]},
        revision=2,
    )

    assert payload.fields == {"allergy": "yes", "allergy_sources": ["penicillins"]}
    assert QuestionnaireAnswerRequest(
        step_key="sp12_about", fields={"filled_by": "patient"},
    ).revision is None


# --- публичный invite ------------------------------------------------------


def _public_invite_questionnaire():
    return Questionnaire(
        id=uuid4(),
        kind="dental",
        dental_form="sp12",
        status="in_progress",
        current_step="sp12_about",
        dental_answers={
            "variant": "sp12", "version": 1,
            "fields": {"birth_date": "1980-02-03"},
            "completed_steps": [], "revision": 0,
        },
        patient_first_name="Ольга",
        patient_middle_name="Сергеевна",
        patient_last_name="Иванова",
        invite_expires_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
    )


def test_public_invite_returns_sp12_form_and_step_fields(monkeypatch):
    questionnaire = _public_invite_questionnaire()
    clinic = _clinic()
    db = SimpleNamespace(execute=AsyncMock(
        return_value=SimpleNamespace(scalar_one=lambda: clinic),
    ))
    monkeypatch.setattr(public, "find_by_invite_token", AsyncMock(return_value=questionnaire))

    response = asyncio.run(public.get_invite("token", db))

    assert response.dental_form == "sp12"
    assert response.blocked is False
    assert response.step.step_key == "sp12_about"
    assert response.step.step_type == "sp12_form"
    assert response.step.dental_form == "sp12"
    assert response.step.fields


def test_step_response_helper_transfers_new_fields():
    descriptor = build_sp12_descriptor(_public_invite_questionnaire())
    response = public._step_response(descriptor)

    assert response.fields == descriptor.fields
    assert response.dental_form == "sp12"


def test_invite_birth_date_snapshot_is_used_by_paper_header():
    from app.services.dental_sp12.flow import sp12_answers, sp12_patient
    from app.services.dental_sp12.paper_form import build_sp12_paper_form

    questionnaire, _, _ = create_sp12_invite(_clinic())
    answers = sp12_answers(questionnaire)
    form = build_sp12_paper_form(answers, sp12_patient(questionnaire, answers))

    assert form["patient"]["birth_date"] == "1980-02-03"
    assert form["patient"]["filled_by"] == "patient"
