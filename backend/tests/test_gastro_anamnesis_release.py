"""Релиз 1 гастро-анамнеза: новые шаги, чипы fixed-шагов, лимиты, сборка карточки."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.questionnaire import Questionnaire
from app.services import questionnaire_flow as flow
from app.services import questionnaire_process as process
from app.services.gastro_chat_questions import (
    GASTRO_CHAT_QUESTIONS,
    append_gastro_chat_answers,
    gastro_choices,
)


def make_questionnaire(**patch):
    values = {
        'kind': 'general',
        'status': 'in_progress',
        'current_step': 'pressure',
        'visit_type': 'primary',
        'ai_unavailable': False,
    }
    values.update(patch)
    return Questionnaire(**values)


@pytest.fixture
def gastro(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    return make_questionnaire(), AsyncMock(), saved


def answer(questionnaire, db, **kwargs):
    return asyncio.run(flow.apply_answer(db, questionnaire, **kwargs))


def test_full_anamnesis_sequence_for_adult_primary_gastro(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(), AsyncMock()

    steps = [
        ('pressure', {'choice': 'yes'}, 'pressure_meds'),
        ('pressure_meds', {'value': 'лозартан 50 мг'}, 'diabetes'),
        ('diabetes', {'choice': 'no'}, 'thyroid'),
        ('thyroid', {'choice': 'yes'}, 'thyroid_disease'),
        ('thyroid_disease', {'value': 'аутоиммунный тиреоидит'}, 'thyroid_meds'),
        ('thyroid_meds', {'value': 'эутирокс 50 мкг'}, 'chronic'),
        ('chronic', {'value': 'остеохондроз'}, 'surgery_trauma'),
        ('surgery_trauma', {'value': 'аппендэктомия в 2010'}, 'pregnancy_now'),
        ('pregnancy_now', {'choice': 'no'}, 'medications'),
        ('medications', {'value': 'омепразол'}, 'medications_doses'),
        ('medications_doses', {'value': 'омепразол — 20 мг'}, 'allergy'),
    ]
    for step, payload, expected in steps:
        q.current_step = step
        descriptor, _, _ = answer(q, db, step_key=step, **payload)
        assert q.current_step == expected, step
        assert descriptor.step_key == expected, step


def test_diabetes_details_are_asked_in_two_steps(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='diabetes'), AsyncMock()
    answer(q, db, step_key='diabetes', choice='yes')
    assert q.current_step == 'diabetes_duration'
    answer(q, db, step_key='diabetes_duration', value='10 лет')
    assert q.current_step == 'diabetes_meds'
    answer(q, db, step_key='diabetes_meds', value='метформин 1000 мг')
    assert q.current_step == 'thyroid'


def test_weight_and_family_get_followup_for_vague_answers(monkeypatch):
    monkeypatch.setattr(flow, 'add_answer', AsyncMock())
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='weight_changes'), AsyncMock()
    answer(q, db, step_key='weight_changes', value='да, похудел')
    assert q.current_step == 'weight_details'
    answer(q, db, step_key='weight_details', value='на 5 кг за 3 месяца')
    assert q.current_step == 'family_history'
    answer(q, db, step_key='family_history', value='да, у матери диабет')
    assert q.current_step == 'patient_info'
    q.current_step = 'family_history'
    answer(q, db, step_key='family_history', value='да')
    assert q.current_step == 'family_details'


def test_progress_total_is_sent_for_gastro_flow(monkeypatch):
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='pressure'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.progress_total == 20


def test_medications_question_starts_with_ostalnye_only_if_meds_were_named(monkeypatch):
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='medications'), AsyncMock()

    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert (descriptor.text or '').startswith('Перечислите препараты, витамины и БАД')
    assert 'через запятую' in (descriptor.text or '')
    assert 'Если дозировку не помните' not in (descriptor.text or '')

    prior = SimpleNamespace(step_key='pressure_meds', answer_text='лозартан 50 мг')
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[prior]))
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert (descriptor.text or '').startswith('Перечислите остальные препараты')

    silent = SimpleNamespace(step_key='pressure_meds', answer_text='Ничего не принимаю')
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[silent]))
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert (descriptor.text or '').startswith('Перечислите препараты')


def test_medications_doses_step_has_no_chip_and_explains_format(monkeypatch):
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='medications_doses'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.step_type == 'text'
    assert descriptor.choices == []
    assert 'название — дозировка' in (descriptor.text or '')
    q.current_step = 'weight_details'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.step_type == 'text'
    q.current_step = 'family_details'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.step_type == 'text'


def test_negative_answers_skip_detail_steps(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(), AsyncMock()

    q.current_step = 'pressure'
    answer(q, db, step_key='pressure', choice='no')
    assert q.current_step == 'diabetes'
    q.current_step = 'diabetes'
    answer(q, db, step_key='diabetes', choice='unknown')
    assert q.current_step == 'thyroid'
    q.current_step = 'thyroid'
    answer(q, db, step_key='thyroid', choice='unknown')
    assert q.current_step == 'chronic'
    assert saved.await_args.kwargs['answer_text'] == 'Не знаю'


def test_screening_steps_reject_free_text(monkeypatch):
    monkeypatch.setattr(flow, 'add_answer', AsyncMock())
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(), AsyncMock()
    for step in ('pressure', 'diabetes', 'thyroid', 'pregnancy_now'):
        q.current_step = step
        with pytest.raises(HTTPException) as error:
            answer(q, db, step_key=step, value='да, бывает')
        assert error.value.status_code == 400
        with pytest.raises(HTTPException) as error:
            answer(q, db, step_key=step)
        assert error.value.status_code == 400


def test_descriptor_marks_screenings_as_buttons(monkeypatch):
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='pressure'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.step_type == 'choice'
    assert {choice['value'] for choice in descriptor.choices} == {'yes', 'no', 'unknown'}
    assert all(choice['label'] for choice in descriptor.choices)

    q.current_step = 'surgery_trauma'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.step_type == 'text'
    assert descriptor.max_length == 2000


def test_surgery_answer_is_not_cut_at_default_limit(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='surgery_trauma'), AsyncMock()
    long_text = 'операция ' * 300  # 2700 символов, больше старого лимита 1000
    _, truncated, _ = answer(q, db, step_key='surgery_trauma', value=long_text)
    assert truncated is True
    saved_text = saved.await_args.kwargs['answer_text']
    assert len(saved_text) == 2000
    assert q.current_step == 'pregnancy_now'


def test_fixed_chronic_keeps_unknown_chip_and_medications_have_no_extra_chips(monkeypatch):
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert [choice['value'] for choice in descriptor.choices] == ['unknown']
    assert descriptor.step_type == 'text_or_none'
    assert 'Какие ещё хронические' in (descriptor.text or '')

    q.current_step = 'medications'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.choices == []
    assert descriptor.max_length == 2000
    assert 'витамины и БАД' in (descriptor.text or '')


def test_chip_answers_on_fixed_steps_are_saved_as_human_text(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    answer(q, db, step_key='chronic', choice='unknown')
    assert saved.await_args.kwargs['answer_text'] == 'Не знаю'
    assert saved.await_args.kwargs['choice'] == 'unknown'
    assert q.current_step == 'surgery_trauma'

    q.current_step = 'medications'
    with pytest.raises(HTTPException) as error:
        answer(q, db, step_key='medications', choice='prefer_not')
    assert error.value.status_code == 400
    answer(q, db, step_key='medications', value='омепразол')
    assert q.current_step == 'medications_doses'


def test_doses_are_not_asked_if_patient_already_wrote_them(monkeypatch):
    monkeypatch.setattr(flow, 'add_answer', AsyncMock())
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='medications'), AsyncMock()
    answer(q, db, step_key='medications', value='омепразол 20 мг утром')
    assert q.current_step == 'allergy'
    q.current_step = 'medications'
    answer(q, db, step_key='medications', value='Д3, омега-3')
    assert q.current_step == 'medications_doses'


def test_prefer_not_is_not_offered_anywhere(monkeypatch):
    values = {
        choice['value']
        for question in GASTRO_CHAT_QUESTIONS.values()
        for choice in gastro_choices(question)
    }
    assert 'prefer_not' not in values
    assert 'Не хочу отвечать' not in {
        choice['label'] for question in GASTRO_CHAT_QUESTIONS.values() for choice in gastro_choices(question)
    }
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert 'prefer_not' not in {choice['value'] for choice in descriptor.choices}
    q.current_step = 'medications'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert 'prefer_not' not in {choice['value'] for choice in descriptor.choices}


def test_shortened_copy_and_removed_name_chips():
    pressure = GASTRO_CHAT_QUESTIONS['pressure']['text']
    assert len(pressure) < 200
    assert 'Если вы принимаете таблетки от давления' in pressure

    assert [c['value'] for c in GASTRO_CHAT_QUESTIONS['pressure_meds']['choices']] == ['none']
    assert GASTRO_CHAT_QUESTIONS['diabetes_details']['choices'] == []
    assert 'инсулин' not in GASTRO_CHAT_QUESTIONS['diabetes_details']['text']
    assert 'Например' not in GASTRO_CHAT_QUESTIONS['thyroid']['text']
    assert [c['value'] for c in GASTRO_CHAT_QUESTIONS['thyroid_details']['choices']] == ['no_meds']

    surgery = GASTRO_CHAT_QUESTIONS['surgery_trauma']['text']
    assert 'Для гастроэнтеролога' not in surgery
    assert 'можно указать год' not in surgery

    stool = GASTRO_CHAT_QUESTIONS['stool_frequency']
    assert 'Выберите подходящий вариант' not in stool['text']
    less_daily = next(c for c in stool['choices'] if c['value'] == 'less_daily')
    assert less_daily['label'] == 'Не каждый день'

    family = GASTRO_CHAT_QUESTIONS['family_history']['text']
    assert family.startswith('Известны ли')
    assert 'Если да — напишите' not in family
    assert 'другие серьёзные болезни' not in family

    from app.services.questionnaire_flow import GASTRO_FIXED_TEXTS
    assert 'Напишите своими словами' not in GASTRO_FIXED_TEXTS['chronic']
    medications = GASTRO_FIXED_TEXTS['medications']
    assert 'название — дозировка' in medications
    assert 'обезболивающие' not in medications


def test_other_specialties_keep_old_chain_and_texts(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Терапевт'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert descriptor.choices == []
    assert 'хронические заболевания' in (descriptor.text or '').casefold()
    answer(q, db, step_key='chronic', value='гастрит')
    assert q.current_step == 'allergy'

    q.current_step = 'medications'
    answer(q, db, step_key='medications', value='нет')
    assert q.current_step == 'chronic'


def test_legacy_session_keeps_old_chain(monkeypatch):
    monkeypatch.setattr(flow, 'is_new_gastro_anamnesis', lambda questionnaire: False)
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    answer(q, db, step_key='chronic', value='гастрит')
    assert q.current_step == 'allergy'

    q.current_step = 'medications'
    answer(q, db, step_key='medications', value='омепразол')
    assert q.current_step == 'chronic'


def test_new_answers_reach_card_sections_verbatim():
    answers = [
        SimpleNamespace(step_key='pressure', kind='answer', answer_text='Да, бывает'),
        SimpleNamespace(step_key='pressure_meds', kind='answer', answer_text='лозартан 50 мг'),
        SimpleNamespace(step_key='surgery_trauma', kind='answer', answer_text='аппендэктомия'),
        SimpleNamespace(step_key='pregnancy_now', kind='answer', answer_text='Нет'),
        SimpleNamespace(step_key='family_history', kind='answer', answer_text='у отца диабет'),
    ]
    structured = {}
    append_gastro_chat_answers(structured, answers)
    assert 'Хронические заболевания' not in structured  # раздел создаётся ответами, не заголовком
    assert structured['chronic_conditions'].startswith('Повышенное давление: Да, бывает')
    assert 'Препараты от давления: лозартан 50 мг' in structured['chronic_conditions']
    assert 'Операции и травмы: аппендэктомия' in structured['surgical_anamnesis']
    assert 'Беременность: Нет' in structured['pregnancy']
    assert 'Наследственность: у отца диабет' in structured['family_anamnesis']


def test_processing_puts_chronic_into_own_section_for_gastro(monkeypatch):
    q = Questionnaire(
        id=uuid4(), kind='general', status='completed', current_step='code',
        visit_type='primary', ai_unavailable=False,
    )
    db = AsyncMock()
    db.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: q)
    context = AsyncMock()
    context.__aenter__.return_value = db
    context.__aexit__.return_value = False
    monkeypatch.setattr(process, 'AsyncSessionLocal', lambda: context)
    answers = [
        SimpleNamespace(step_key='pressure', kind='answer', answer_text='Да, бывает', question_text='Вопрос', choice='yes'),
        SimpleNamespace(step_key='chronic', kind='answer', answer_text='остеохондроз', question_text='Вопрос', choice=None),
    ]
    monkeypatch.setattr(process, 'load_answers', AsyncMock(return_value=answers))
    monkeypatch.setattr(process, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    monkeypatch.setattr(process, 'proxy_post_to_ml', AsyncMock(return_value={
        'complaints': 'Жалобы', 'medications': 'Нет', 'allergy_anamnesis': 'Нет',
    }))
    asyncio.run(process.run_questionnaire_processing(q.id))
    assert q.processing_status == 'done'
    assert q.structured['life_anamnesis'] == ''
    assert 'Повышенное давление: Да, бывает' in q.structured['chronic_conditions']
    assert 'Другие хронические заболевания: остеохондроз' in q.structured['chronic_conditions']
    assert 'остеохондроз' not in q.structured['life_anamnesis']


def test_processing_keeps_life_anamnesis_for_other_specialties(monkeypatch):
    q = Questionnaire(
        id=uuid4(), kind='general', status='completed', current_step='code',
        visit_type='primary', ai_unavailable=False,
    )
    db = AsyncMock()
    db.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: q)
    context = AsyncMock()
    context.__aenter__.return_value = db
    context.__aexit__.return_value = False
    monkeypatch.setattr(process, 'AsyncSessionLocal', lambda: context)
    answers = [SimpleNamespace(step_key='chronic', kind='answer', answer_text='гастрит', question_text='Вопрос', choice=None)]
    monkeypatch.setattr(process, 'load_answers', AsyncMock(return_value=answers))
    monkeypatch.setattr(process, 'specialization_name', AsyncMock(return_value='Терапевт'))
    monkeypatch.setattr(process, 'proxy_post_to_ml', AsyncMock(return_value={
        'complaints': 'Жалобы', 'medications': 'Нет', 'allergy_anamnesis': 'Нет',
    }))
    asyncio.run(process.run_questionnaire_processing(q.id))
    assert q.structured['life_anamnesis'] == 'гастрит'
    assert 'chronic_conditions' not in q.structured
