from alembic import context

from pitchiq.warehouse.mappings import metadata
from pitchiq.warehouse.settings import DatabaseSettings

engine = DatabaseSettings.from_env().engine()
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
