"""Миграция 0022: колонки варианта анкеты, CHECK и безопасный downgrade."""

import importlib.util
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import pytest


def _migration(monkeypatch):
    path = Path(__file__).parents[1] / "alembic" / "versions" / "0022_clinic_dental_form.py"
    spec = importlib.util.spec_from_file_location("clinic_dental_form_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    op = MagicMock()
    monkeypatch.setattr(module, "op", op)
    return module, op


def test_revision_chain_and_name_length(monkeypatch):
    module, _ = _migration(monkeypatch)

    assert module.revision == "0022_clinic_dental_form"
    assert module.down_revision == "0021_patient_links"
    assert len(module.revision) <= 32


def test_upgrade_adds_two_columns_with_default_and_checks(monkeypatch):
    module, op = _migration(monkeypatch)

    module.upgrade()

    add_columns = [call for call in op.mock_calls if call[0] == "add_column"]
    assert [call.args[0] for call in add_columns] == ["clinic", "questionnaire"]
    clinic_column = add_columns[0].args[1]
    questionnaire_column = add_columns[1].args[1]
    assert clinic_column.name == "dental_form"
    assert clinic_column.type.length == 20
    assert clinic_column.nullable is False
    assert clinic_column.server_default.arg == "standard"
    assert questionnaire_column.name == "dental_form"
    assert questionnaire_column.type.length == 20
    assert questionnaire_column.nullable is True

    checks = {
        call.args[0]: call.args[2]
        for call in op.mock_calls
        if call[0] == "create_check_constraint"
    }
    assert set(checks) == {"ck_clinic_dental_form", "ck_questionnaire_dental_form"}
    assert checks["ck_clinic_dental_form"] == "dental_form IN ('standard', 'sp12')"
    assert "dental_form IS NULL OR dental_form IN ('standard', 'sp12')" == (
        checks["ck_questionnaire_dental_form"]
    )


def test_clinic_check_accepts_only_supported_forms(monkeypatch):
    module, op = _migration(monkeypatch)
    module.upgrade()
    expression = next(
        call.args[2] for call in op.mock_calls
        if call[0] == "create_check_constraint" and call.args[0] == "ck_clinic_dental_form"
    )

    with sqlite3.connect(":memory:") as db:
        db.execute(f"CREATE TABLE clinic (dental_form TEXT NOT NULL CHECK ({expression}))")
        for value in ("standard", "sp12"):
            db.execute("INSERT INTO clinic VALUES (?)", (value,))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO clinic VALUES ('unknown')")
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO clinic VALUES (NULL)")


def test_questionnaire_check_allows_null_for_old_rows(monkeypatch):
    module, op = _migration(monkeypatch)
    module.upgrade()
    expression = next(
        call.args[2] for call in op.mock_calls
        if call[0] == "create_check_constraint"
        and call.args[0] == "ck_questionnaire_dental_form"
    )

    with sqlite3.connect(":memory:") as db:
        db.execute(f"CREATE TABLE questionnaire (dental_form TEXT CHECK ({expression}))")
        for value in (None, "standard", "sp12"):
            db.execute("INSERT INTO questionnaire VALUES (?)", (value,))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO questionnaire VALUES ('sp13')")


def test_downgrade_refuses_while_sp12_data_exists(monkeypatch):
    module, op = _migration(monkeypatch)

    module.downgrade()

    guard_sql = str(op.execute.call_args.args[0])
    assert "clinic" in guard_sql and "questionnaire" in guard_sql
    assert "'sp12'" in guard_sql
    assert "RAISE EXCEPTION" in guard_sql


def test_downgrade_drops_constraints_and_columns_in_reverse_order(monkeypatch):
    module, op = _migration(monkeypatch)

    module.downgrade()

    assert [call[0] for call in op.mock_calls] == [
        "execute", "drop_constraint", "drop_column", "drop_constraint", "drop_column",
    ]
    first_drop, first_column, second_drop, second_column = op.mock_calls[1:]
    assert first_drop.args == ("ck_questionnaire_dental_form", "questionnaire")
    assert first_drop.kwargs == {"type_": "check"}
    assert first_column.args == ("questionnaire", "dental_form")
    assert second_drop.args == ("ck_clinic_dental_form", "clinic")
    assert second_drop.kwargs == {"type_": "check"}
    assert second_column.args == ("clinic", "dental_form")
