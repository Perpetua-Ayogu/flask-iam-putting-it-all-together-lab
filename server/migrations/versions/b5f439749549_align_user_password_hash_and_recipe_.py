
"""Align user password hash and recipe schema

Revision ID: b5f439749549
Revises: f85b6b881b3b
Create Date: 2026-11-26 05:16:18.012778
"""

from alembic import op
import sqlalchemy as sa


# Alembic revision identifiers
revision = 'b5f439749549'
down_revision = 'f85b6b881b3b'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()

    # STEP 1: Inspect the actual recipes table
    inspector = sa.inspect(connection)
    recipe_columns = {
        column['name']: column
        for column in inspector.get_columns('recipes')
    }

    # Allow recipes without an assigned user
    if (
        'user_id' in recipe_columns
        and not recipe_columns['user_id']['nullable']
    ):
        with op.batch_alter_table('recipes') as batch_op:
            batch_op.alter_column(
                'user_id',
                existing_type=sa.Integer(),
                nullable=True
            )

    # Do not drop description here.
    # It is already absent in the database that failed.
    # Leaving it in other databases avoids unnecessary data loss.

    # STEP 2: Inspect the actual users table
    inspector = sa.inspect(connection)
    user_columns = {
        column['name']: column
        for column in inspector.get_columns('users')
    }

    # Add the new hash column if it does not exist
    if '_password_hash' not in user_columns:
        op.add_column(
            'users',
            sa.Column(
                '_password_hash',
                sa.String(length=128),
                nullable=True
            )
        )

    # STEP 3: Preserve previously stored password hashes
    if 'password_hash' in user_columns:
        op.execute(
            sa.text(
                """
                UPDATE users
                SET _password_hash = password_hash
                WHERE _password_hash IS NULL
                """
            )
        )

    # STEP 4: Refresh the database column information
    inspector = sa.inspect(connection)
    user_columns = {
        column['name']: column
        for column in inspector.get_columns('users')
    }

    image_url_needs_change = (
        'image_url' in user_columns
        and not user_columns['image_url']['nullable']
    )

    old_hash_exists = 'password_hash' in user_columns

    # STEP 5: Align the users table with the User model
    if image_url_needs_change or old_hash_exists:
        with op.batch_alter_table('users') as batch_op:

            if image_url_needs_change:
                batch_op.alter_column(
                    'image_url',
                    existing_type=sa.String(length=120),
                    nullable=True
                )

            if old_hash_exists:
                batch_op.drop_column('password_hash')


def downgrade():
    raise RuntimeError(
        "Automatic downgrade is disabled to protect "
        "password hash data. Restore a database backup "
        "if you need to reverse this migration."
    )
