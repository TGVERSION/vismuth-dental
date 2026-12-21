"""Релиз 1 гастро-анамнеза: новые шаги, чипы fixed-шагов, лимиты, сборка карточки."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.questionnaire import Questionnaire, QuestionnaireAnswer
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
        ('thyroid', {'choice': 'yes'}, 'thyroid_details'),
        ('thyroid_details', {'value': 'аутоиммунный тиреоидит, эутирокс 50'}, 'chronic'),
        ('chronic', {'value': 'остеохондроз'}, 'surgery_trauma'),
        ('surgery_trauma', {'value': 'аппендэктомия в 2010'}, 'pregnancy_now'),
        ('pregnancy_now', {'choice': 'not_applicable'}, 'medications'),
        ('medications', {'value': 'омепразол 20 мг утром'}, 'allergy'),
    ]
    for step, payload, expected in steps:
        q.current_step = step
        descriptor, _, _ = answer(q, db, step_key=step, **payload)
        assert q.current_step == expected, step
        assert descriptor.step_key == expected, step


def test_new_gastro_sequence_populates_doctor_card(monkeypatch):
    q = make_questionnaire(id=uuid4(), current_step='complaint', ai_unavailable=True)
    db = AsyncMock()
    recorded = []

    async def record_answer(_db, _questionnaire, **fields):
        recorded.append(QuestionnaireAnswer(**fields))

    monkeypatch.setattr(flow, 'add_answer', record_answer)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=recorded))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))

    steps = [
        ('complaint', {'value': 'Боль в животе'}, 'stool_frequency'),
        ('stool_frequency', {'choice': 'daily'}, 'stool_form'),
        ('stool_form', {'choice': 'formed'}, 'stool_recent_changes'),
        ('stool_recent_changes', {'choice': 'yes'}, 'stool_change_onset'),
        ('stool_change_onset', {'choice': 'weeks'}, 'stool_impurities'),
        ('stool_impurities', {'choice': 'none'}, 'weight_changes'),
        ('weight_changes', {'value': 'Минус 3 кг за месяц'}, 'pressure'),
        ('pressure', {'choice': 'no'}, 'diabetes'),
        ('diabetes', {'choice': 'unknown'}, 'thyroid'),
        ('thyroid', {'choice': 'no'}, 'chronic'),
        ('chronic', {'value': 'Остеохондроз'}, 'meal_frequency'),
        ('meal_frequency', {'value': '3 раза в день'}, 'food_intolerance'),
        ('food_intolerance', {'choice': 'yes'}, 'food_intolerance_details'),
        ('food_intolerance_details', {'value': 'После молока вздутие'}, 'alcohol_use'),
        ('alcohol_use', {'choice': 'yes'}, 'alcohol_frequency'),
        ('alcohol_frequency', {'value': 'По выходным'}, 'smoking'),
        ('smoking', {'choice': 'yes'}, 'smoking_frequency'),
        ('smoking_frequency', {'value': 'Каждый день'}, 'substance_use'),
        ('substance_use', {'choice': 'yes'}, 'substance_frequency'),
        ('substance_frequency', {'value': 'Раз в месяц'}, 'blood_transfusion'),
        ('blood_transfusion', {'choice': 'yes'}, 'blood_transfusion_date'),
        ('blood_transfusion_date', {'value': 'В 2018 году'}, 'viral_hepatitis'),
        ('viral_hepatitis', {'choice': 'yes'}, 'viral_hepatitis_type'),
        ('viral_hepatitis_type', {'value': 'Гепатит A'}, 'surgery_trauma'),
        ('surgery_trauma', {'choice': 'none'}, 'pregnancy_now'),
        ('pregnancy_now', {'choice': 'not_applicable'}, 'medications'),
        ('medications', {'none_answer': True}, 'allergy'),
        ('allergy', {'value': 'Аллергия на йод'}, 'allergy_reaction'),
        ('allergy_reaction', {'value': 'Отёк губ'}, 'family_history'),
        ('family_history', {'choice': 'none'}, 'patient_info'),
    ]
    for step, payload, expected in steps:
        descriptor = asyncio.run(flow.build_step_descriptor(db, q))
        assert descriptor.step_key == step
        if 'choice' in payload:
            assert payload['choice'] in {option['value'] for option in descriptor.choices}
        result, _, _ = answer(q, db, step_key=step, **payload)
        assert result.step_key == expected

    q.status = 'completed'
    db.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: q)
    context = AsyncMock()
    context.__aenter__.return_value = db
    monkeypatch.setattr(process, 'AsyncSessionLocal', lambda: context)
    monkeypatch.setattr(process, 'load_answers', AsyncMock(return_value=recorded))
    monkeypatch.setattr(process, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    summarize = AsyncMock(return_value={'complaints': 'Боль в животе'})
    monkeypatch.setattr(process, 'proxy_post_to_ml', summarize)
    asyncio.run(process.run_questionnaire_processing(q.id))

    assert q.processing_status == 'done'
    assert 'Частота стула: Раз в день' in q.structured['complaints']
    assert 'Изменение веса: Минус 3 кг за месяц' in q.structured['complaints']
    assert 'Другие хронические заболевания: Остеохондроз' in q.structured['chronic_conditions']
    assert q.structured['life_anamnesis'].split('\n\n') == [
        'Частота приёмов пищи: 3 раза в день',
        'Пищевая непереносимость: Да',
        'Продукты и проявления: После молока вздутие',
        'Употребление алкоголя: Да',
        'Частота употребления алкоголя: По выходным',
        'Курение: Да',
        'Частота курения: Каждый день',
        'Употребление психоактивных веществ: Да',
        'Частота употребления психоактивных веществ: Раз в месяц',
        'Переливания крови: Да',
        'Когда было переливание: В 2018 году',
        'Вирусный гепатит в анамнезе: Да',
        'Тип вирусного гепатита: Гепатит A',
    ]
    messages = summarize.await_args.args[1]['messages']
    assert all('Раз в месяц' not in message['text'] for message in messages)


@pytest.mark.parametrize('step, expected', [
    ('food_intolerance', 'alcohol_use'),
    ('alcohol_use', 'smoking'),
    ('smoking', 'substance_use'),
    ('substance_use', 'blood_transfusion'),
    ('blood_transfusion', 'viral_hepatitis'),
    ('viral_hepatitis', 'surgery_trauma'),
])
@pytest.mark.parametrize('choice, label', [
    ('no', 'Нет'), ('unknown', 'Не знаю'), ('prefer_not', 'Предпочитаю не отвечать'),
])
def test_new_screen_skips_details_and_keeps_answer(gastro, step, expected, choice, label):
    q, db, saved = gastro
    q.current_step = step
    descriptor, _, _ = answer(q, db, step_key=step, choice=choice)
    assert descriptor.step_key == expected
    assert saved.await_args.kwargs['answer_text'] == label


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
    answer(q, db, step_key='thyroid', choice='prefer_not')
    assert q.current_step == 'chronic'
    assert saved.await_args.kwargs['answer_text'] == 'Не хочу отвечать'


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
    assert {choice['value'] for choice in descriptor.choices} == {'yes', 'no', 'unknown', 'prefer_not'}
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


def test_fixed_chronic_and_medications_render_extra_chips(monkeypatch):
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert [choice['value'] for choice in descriptor.choices] == ['unknown', 'prefer_not']
    assert descriptor.step_type == 'text_or_none'
    assert 'Какие ещё хронические' in (descriptor.text or '')

    q.current_step = 'medications'
    descriptor = asyncio.run(flow.build_step_descriptor(db, q))
    assert [choice['value'] for choice in descriptor.choices] == ['prefer_not']
    assert descriptor.max_length == 2000
    assert 'витамины и БАД' in (descriptor.text or '')


def test_chip_answers_on_fixed_steps_are_saved_as_human_text(monkeypatch):
    saved = AsyncMock()
    monkeypatch.setattr(flow, 'add_answer', saved)
    monkeypatch.setattr(flow, 'load_answers', AsyncMock(return_value=[]))
    monkeypatch.setattr(flow, 'classify_answer', AsyncMock(return_value=False))
    monkeypatch.setattr(flow, 'specialization_name', AsyncMock(return_value='Гастроэнтеролог'))
    q, db = make_questionnaire(current_step='chronic'), AsyncMock()
    answer(q, db, step_key='chronic', choice='prefer_not')
    assert saved.await_args.kwargs['answer_text'] == 'Не хочу отвечать'
    assert saved.await_args.kwargs['choice'] == 'prefer_not'
    assert q.current_step == 'surgery_trauma'

    q.current_step = 'medications'
    answer(q, db, step_key='medications', choice='prefer_not')
    assert saved.await_args.kwargs['answer_text'] == 'Не хочу отвечать'
    assert q.current_step == 'allergy'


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
