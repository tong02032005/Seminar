"""animal.popularity -> population (số lượng quần thể)

Revision ID: d8e3f1a7b240
Revises: c4d2e8a1f705
Create Date: 2026-12-15

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'd8e3f1a7b240'
down_revision: Union[str, Sequence[str], None] = 'c4d2e8a1f705'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('animal') as batch:
        batch.drop_constraint('ck_animal_popularity', type_='check')
        batch.alter_column('popularity', new_column_name='population')
        batch.create_check_constraint('ck_animal_population', 'population >= 0')


def downgrade() -> None:
    with op.batch_alter_table('animal') as batch:
        batch.drop_constraint('ck_animal_population', type_='check')
        batch.alter_column('population', new_column_name='popularity')
        batch.create_check_constraint('ck_animal_popularity', 'popularity >= 0')
