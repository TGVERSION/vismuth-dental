"""Small fixed follow-ups in the original chat; no separate gastro form."""
import re
from typing import Any

from .questionnaire_dedup import normalized_question


def needs_allergy_reaction(answer: str) -> bool:
    text = normalized_question(answer)
    if not text or re.fullmatch(
        r'(?:нет|не было|нет аллергии(?: на лекарства)?|аллергии(?: на лекарства)? (?:нет|не было)|'
        r'не знаю|не помню|не уверен[а]?|не известно|неизвестно|без аллергии)', text
    ):
        return False
    return not re.search(
        r'\b(?:сып\w*|высып\w*|зуд\w*|чесал\w*|отек\w*|опух\w*|'
        r'крапивниц\w*|покрасн\w*|задых\w*|удуш\w*|анафила\w*|'
        r'тошн\w*|рвот\w*|волдыр\w*|не помню|не знаю|не уверен[а]?)\b', text
    )


def _history_screen(text: str, heading: str, detail: str, next_step: str) -> dict[str, Any]:
    return {
        'text': text,
        'choices': [
            {'value': 'yes', 'label': 'Да'},
            {'value': 'no', 'label': 'Нет'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Предпочитаю не отвечать'},
        ],
        'choice_only': True,
        'heading': heading,
        'section': 'life_anamnesis',
        'next': detail,
        'next_by_choice': dict.fromkeys(('no', 'unknown', 'prefer_not'), next_step),
    }


def _history_detail(text: str, heading: str, next_step: str) -> dict[str, Any]:
    return {
        'text': text,
        'choices': [
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Предпочитаю не отвечать'},
        ],
        'heading': heading,
        'section': 'life_anamnesis',
        'next': next_step,
    }


# Порядок словаря задаёт порядок строк в карточке врача
# (append_gastro_chat_answers идёт по словарю), поэтому медицинские разделы
# идут в порядке сценария.
GASTRO_CHAT_QUESTIONS = {
    'pressure': {
        'text': (
            'Бывает ли у вас повышенное давление?\n\n'
            'Это может быть и давление, которое повышается не каждый день, '
            'и ситуация, когда вы уже принимаете таблетки от давления.'
        ),
        'choices': [
            {'value': 'yes', 'label': 'Да, бывает'},
            {'value': 'no', 'label': 'Нет'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'choice_only': True,
        'heading': 'Повышенное давление',
        'section': 'chronic_conditions',
        'next': 'pressure_meds',
        'next_by_choice': {
            'no': 'diabetes',
            'unknown': 'diabetes',
            'prefer_not': 'diabetes',
        },
    },
    'pressure_meds': {
        'text': (
            'Какие препараты вы принимаете от давления?\n\n'
            'Напишите название и дозу, если знаете.'
        ),
        'choices': [
            {'value': 'none', 'label': 'Ничего не принимаю'},
            {'value': 'unknown', 'label': 'Названия не помню'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'negative_text': 'Препаратов от давления не принимает',
        'heading': 'Препараты от давления',
        'section': 'chronic_conditions',
        'next': 'diabetes',
    },
    'diabetes': {
        'text': 'Есть ли у вас сахарный диабет?',
        'choices': [
            {'value': 'yes', 'label': 'Да'},
            {'value': 'no', 'label': 'Нет'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'choice_only': True,
        'heading': 'Сахарный диабет',
        'section': 'chronic_conditions',
        'next': 'diabetes_details',
        'next_by_choice': {
            'no': 'thyroid',
            'unknown': 'thyroid',
            'prefer_not': 'thyroid',
        },
    },
    'diabetes_details': {
        'text': (
            'Как давно у вас диабет и чем вы его лечите?\n\n'
            'Сколько лет, какие препараты или инсулин, дозы, если знаете.'
        ),
        'choices': [
            {'value': 'unknown', 'label': 'Названия не помню'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'heading': 'Диабет: давность и лечение',
        'section': 'chronic_conditions',
        'next': 'thyroid',
    },
    'thyroid': {
        'text': (
            'Есть ли у вас заболевания щитовидной железы?\n\n'
            'Например, увеличение или узлы, пониженная или повышенная функция.'
        ),
        'choices': [
            {'value': 'yes', 'label': 'Да'},
            {'value': 'no', 'label': 'Нет'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'choice_only': True,
        'heading': 'Заболевания щитовидной железы',
        'section': 'chronic_conditions',
        'next': 'thyroid_details',
        'next_by_choice': {
            'no': 'chronic',
            'unknown': 'chronic',
            'prefer_not': 'chronic',
        },
    },
    'thyroid_details': {
        'text': (
            'Какое заболевание щитовидной железы и какие препараты вы принимаете?\n\n'
            'С дозой, если знаете.'
        ),
        'choices': [
            {'value': 'unknown', 'label': 'Название болезни не помню'},
            {'value': 'no_meds', 'label': 'Препараты не принимаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'heading': 'Щитовидная железа: болезнь и лечение',
        'section': 'chronic_conditions',
        'next': 'chronic',
    },
    'meal_frequency': _history_detail(
        'Сколько раз в день вы обычно едите? Можно указать число или описать свой режим питания.',
        'Частота приёмов пищи', 'food_intolerance',
    ),
    'food_intolerance': _history_screen(
        'Есть ли продукты, которые вы плохо переносите?',
        'Пищевая непереносимость', 'food_intolerance_details', 'alcohol_use',
    ),
    'food_intolerance_details': _history_detail(
        'Какие продукты вы плохо переносите и как это проявляется?',
        'Продукты и проявления', 'alcohol_use',
    ),
    'alcohol_use': _history_screen(
        'Употребляете ли вы алкоголь?', 'Употребление алкоголя', 'alcohol_frequency', 'smoking',
    ),
    'alcohol_frequency': _history_detail(
        'Как часто вы употребляете алкоголь?', 'Частота употребления алкоголя', 'smoking',
    ),
    'smoking': _history_screen(
        'Курите ли вы сейчас?', 'Курение', 'smoking_frequency', 'substance_use',
    ),
    'smoking_frequency': _history_detail(
        'Как часто вы курите?', 'Частота курения', 'substance_use',
    ),
    'substance_use': _history_screen(
        'Употребляете ли вы психоактивные вещества, кроме алкоголя, никотина и лекарств по назначению врача?',
        'Употребление психоактивных веществ', 'substance_frequency', 'blood_transfusion',
    ),
    'substance_frequency': _history_detail(
        'Как часто вы употребляете эти вещества?',
        'Частота употребления психоактивных веществ', 'blood_transfusion',
    ),
    'blood_transfusion': _history_screen(
        'Делали ли вам когда-либо переливание крови или её компонентов?',
        'Переливания крови', 'blood_transfusion_date', 'viral_hepatitis',
    ),
    'blood_transfusion_date': _history_detail(
        'Когда вам делали переливание? Укажите примерный год или ваш возраст на тот момент.',
        'Когда было переливание', 'viral_hepatitis',
    ),
    'viral_hepatitis': _history_screen(
        'Диагностировали ли у вас когда-либо вирусный гепатит?',
        'Вирусный гепатит в анамнезе', 'viral_hepatitis_type', 'surgery_trauma',
    ),
    'viral_hepatitis_type': _history_detail(
        'Какой вирусный гепатит у вас диагностировали?', 'Тип вирусного гепатита', 'surgery_trauma',
    ),
    'surgery_trauma': {
        'text': (
            'Были ли у вас операции или травмы?\n\n'
            'Напишите, какие и примерно когда — можно указать год или ваш возраст тогда. '
            'Для гастроэнтеролога важны операции на животе и гинекологические операции, '
            'а также травмы.'
        ),
        'choices': [
            {'value': 'none', 'label': 'Не было'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'negative_text': 'Операций и травм не было',
        'heading': 'Операции и травмы',
        'section': 'surgical_anamnesis',
        'next': 'pregnancy_now',
        'max_len': 2000,
    },
    'pregnancy_now': {
        'text': (
            'Есть ли сейчас беременность или она возможна?\n\n'
            'Это важно для обследований и назначений.'
        ),
        'choices': [
            {'value': 'pregnant', 'label': 'Беременность есть'},
            {'value': 'possible', 'label': 'Возможна'},
            {'value': 'no', 'label': 'Нет'},
            {'value': 'not_applicable', 'label': 'Не относится ко мне'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'choice_only': True,
        'heading': 'Беременность',
        'section': 'pregnancy',
        'next': 'medications',
    },
    'allergy_reaction': {
        'text': 'Как проявилась аллергия? Если не помните, так и напишите.',
        'choices': [],
        'heading': 'Проявление аллергии', 'section': 'allergy_anamnesis', 'next': 'stool_frequency',
    },
    'stool_frequency': {
        'text': 'Как часто у вас обычно бывает стул?\n\nВыберите подходящий вариант или напишите своими словами, например: раз в три дня или несколько раз в день.',
        'choices': [
            {'value': 'less_daily', 'label': 'Реже раза в день'},
            {'value': 'daily', 'label': 'Раз в день'},
            {'value': 'two_three', 'label': '2–3 раза в день'},
            {'value': 'four_more', 'label': '4 раза в день и чаще'},
            {'value': 'unknown', 'label': 'Не знаю'},
        ],
        'heading': 'Частота стула', 'section': 'complaints', 'next': 'stool_form',
    },
    'stool_form': {
        'text': 'Какой стул бывает у вас обычно?\n\nМожно выбрать вариант или описать своими словами. Если бывает по-разному, расскажите об этом.',
        'choices': [
            {'value': 'hard', 'label': 'Твёрдый, комочками'},
            {'value': 'formed', 'label': 'Оформленный'},
            {'value': 'mushy', 'label': 'Кашицеобразный'},
            {'value': 'watery', 'label': 'Водянистый'},
            {'value': 'alternating', 'label': 'Бывает по-разному'},
            {'value': 'unknown', 'label': 'Не знаю'},
        ],
        'heading': 'Вид стула', 'section': 'complaints', 'next': 'stool_recent_changes',
    },
    'stool_recent_changes': {
        'text': 'Менялся ли ваш привычный стул в последнее время?\n\nНапример, стал чаще или реже, твёрже или более жидким.',
        'choices': [
            {'value': 'yes', 'label': 'Да, изменился'},
            {'value': 'none', 'label': 'Без изменений'},
            {'value': 'unknown', 'label': 'Не знаю'},
        ],
        'negative_text': 'Недавних изменений привычного стула не отмечает',
        'heading': 'Недавние изменения стула', 'section': 'complaints', 'next': 'stool_change_onset',
        'next_by_choice': {'none': 'stool_impurities', 'unknown': 'stool_impurities'},
    },
    'stool_change_onset': {
        'text': 'Когда вы заметили изменения стула?\n\nВыберите примерный срок или напишите свою дату или период.',
        'choices': [
            {'value': 'days', 'label': 'В течение последней недели'},
            {'value': 'weeks', 'label': 'От недели до месяца назад'},
            {'value': 'months', 'label': 'От месяца до полугода назад'},
            {'value': 'longer', 'label': 'Более полугода назад'},
            {'value': 'unknown', 'label': 'Не помню'},
        ],
        'heading': 'Начало изменений стула', 'section': 'complaints', 'next': 'stool_impurities',
    },
    # Старые начатые сессии заканчивают прежний объединённый вопрос.
    'stool_changes': {
        'text': 'Изменился ли стул: как часто вы ходите в туалет и каким он стал? Если да — как давно?',
        'negative_label': 'Без изменений',
        'negative_text': 'Изменений стула не отмечает',
        'heading': 'Изменения стула',
        'section': 'complaints',
        'next': 'stool_impurities',
    },
    'stool_impurities': {
        'text': 'Замечали ли вы примеси в кале? Например, кровь, слизь или непереваренные кусочки пищи. Если да, напишите, что именно заметили.',
        'choices': [{'value': 'none', 'label': 'Не замечал(а)'}],
        'negative_text': 'Примесей в кале не замечал(а)',
        'heading': 'Примеси в кале',
        'section': 'complaints',
        'next': 'weight_changes',
    },
    'weight_changes': {
        'text': 'Менялся ли вес за последние 6 месяцев без намерения его менять? Если да — на сколько килограммов и за какой срок?',
        'negative_label': 'Без изменений',
        'negative_text': 'Непреднамеренного изменения веса не отмечает',
        'heading': 'Изменение веса',
        'section': 'complaints',
        'next': 'family_history',
    },
    'family_history': {
        'text': (
            'Известны ли у ваших кровных родственников — родителей, братьев и сестёр, '
            'детей — какие-либо из этих болезней?\n\n'
            'Онкологические заболевания, инфаркт или инсульт, повышенное давление, '
            'диабет, болезни щитовидной железы, рак желудка или кишечника, полипы, '
            'болезнь Крона, язвенный колит, целиакия.\n\n'
            'Если да — напишите, что именно и у кого. Если у родственников были другие '
            'серьёзные болезни — тоже напишите. Если ничего не известно — нажмите «Нет».'
        ),
        'choices': [
            {'value': 'none', 'label': 'Нет'},
            {'value': 'unknown', 'label': 'Не знаю'},
            {'value': 'prefer_not', 'label': 'Не хочу отвечать'},
        ],
        'negative_text': 'Такие заболевания у родственников не известны',
        'heading': 'Наследственность',
        'section': 'family_anamnesis',
        'next': 'patient_info',
    },
}


def gastro_choices(question: dict[str, Any]) -> list[dict[str, str]]:
    if 'choices' in question:
        return question['choices']
    return [
        {'value': 'none', 'label': question['negative_label']},
        {'value': 'unknown', 'label': 'Не знаю'},
    ]


def append_gastro_chat_answers(structured: dict[str, Any], answers: list) -> None:
    """Keep the patient's exact words visible, independent of ML summarization."""
    by_step = {answer.step_key: answer for answer in answers
               if answer.step_key in GASTRO_CHAT_QUESTIONS and answer.kind in {'answer', 'fixed'}}
    for key, question in GASTRO_CHAT_QUESTIONS.items():
        answer = by_step.get(key)
        if answer is None or not answer.answer_text:
            continue
        section = question['section']
        original = str(structured.get(section) or '')
        addition = f"{question['heading']}: {answer.answer_text}"
        structured[section] = f'{original}\n\n{addition}' if original else addition
