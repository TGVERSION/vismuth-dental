"""Определение пола по ФИО: отчество надёжнее имени, спорные имена не гадаем."""

import pytest

from app.services.dental_sp12.gender import infer_patient_sex


@pytest.mark.parametrize(
    "first, middle, expected",
    [
        ("Иван", "Иванович", "male"),
        ("Ольга", "Сергеевна", "female"),
        ("Пётр", None, "male"),
        ("Александра", None, "female"),
        ("Илья", "Ильич", "male"),
        ("Мария", "Петровна", "female"),
        ("София", None, "female"),
        ("Саша", "Петрович", "male"),
        ("Саша", "Петровна", "female"),
        ("Саша", None, None),
        ("Женя", None, None),
        ("", None, None),
        (None, None, None),
    ],
)
def test_infer_patient_sex(first, middle, expected):
    assert infer_patient_sex(first, middle) == expected
