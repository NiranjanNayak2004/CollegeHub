import os
from dotenv import load_dotenv
from alembic import context
from sqlalchemy import create_engine
from app.models import db

def run_migrations(connection):
    context.configure(
        connection=connection, target_metadata=db.metadata, compare_type=True
    )
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    run_migrations(connection)
else:
    load_dotenv()
    engine = create_engine(os.environ["DATABASE_URL"], hide_parameters=True)
    with engine.connect() as connection:
        run_migrations(connection)
