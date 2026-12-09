"""Вариант стоматологической анкеты: clinic.dental_form + снимок в questionnaire.

standard — текущая стоматологическая анкета (для уже работающих клиник ничего
не меняется), sp12 — вкладыш в ф. № 043/у (СП № 12). У анкеты хранится снимок
варианта: переключение настройки клиники не пересобирает начатые и
завершённые анкеты.
"""
from alembic import op
import sqlalchemy as sa

revision = "0022_clinic_dental_form"
down_revision = "0021_patient_links"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "clinic",
        sa.Column("dental_form", sa.String(20), nullable=False, server_default="standard"),
    )
    op.create_check_constraint(
        "ck_clinic_dental_form",
        "clinic",
        "dental_form IN ('standard', 'sp12')",
    )
    op.add_column(
        "questionnaire",
        sa.Column("dental_form", sa.String(20), nullable=True),
    )
    op.create_check_constraint(
        "ck_questionnaire_dental_form",
        "questionnaire",
        "dental_form IS NULL OR dental_form IN ('standard', 'sp12')",
    )


def downgrade() -> None:
    # Откат не должен «переключить» уже заполненные анкеты на другую форму:
    # клиника с включённым sp12 и анкеты этого варианта остаются как есть.
    op.execute(
        """
        DO $$ BEGIN
          IF EXISTS (SELECT 1 FROM clinic WHERE dental_form = 'sp12')
             OR EXISTS (SELECT 1 FROM questionnaire WHERE dental_form = 'sp12') THEN
            RAISE EXCEPTION 'Cannot downgrade: sp12 dental form is in use; export or migrate it explicitly';
          END IF;
        END $$;
        """,
    )
    op.drop_constraint("ck_questionnaire_dental_form", "questionnaire", type_="check")
    op.drop_column("questionnaire", "dental_form")
    op.drop_constraint("ck_clinic_dental_form", "clinic", type_="check")
    op.drop_column("clinic", "dental_form")
