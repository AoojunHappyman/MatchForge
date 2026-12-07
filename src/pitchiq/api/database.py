import sqlalchemy as sa

from pitchiq.warehouse.settings import DatabaseSettings


def create_api_engine():
    engine = DatabaseSettings.from_env(api=True).engine()
    with engine.connect() as conn:
        unsafe = conn.scalar(
            sa.text(
                "SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles "
                "WHERE rolname=current_user"
            )
        )
        writes = conn.scalar(
            sa.text(
                "SELECT bool_or(has_table_privilege(current_user, 'public.' || tablename, "
                "'INSERT,UPDATE,DELETE,TRUNCATE')) FROM pg_tables WHERE schemaname='public'"
            )
        )
        if unsafe or writes:
            engine.dispose()
            raise RuntimeError("API database role must be read-only")
    return engine.execution_options(isolation_level="REPEATABLE READ")
