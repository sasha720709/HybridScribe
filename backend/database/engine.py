import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import create_engine
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager

from .models import Base

load_dotenv()


def create_db(engine):
    Base.metadata.create_all(bind=engine)


engine = create_engine(
    os.environ.get("DB_URL"),
    pool_pre_ping=True,
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def nuke_database(engine):
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:

            conn.execute(text(""" DROP SCHEMA public CASCADE; """))
            conn.execute(text("CREATE SCHEMA public;"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO postgres;"))
            conn.execute(text("GRANT ALL ON SCHEMA public TO public;"))

            print("=== DATABASE DROPPED WHAT HAVE YOU DONE ===")
    except Exception as e:
        print(f"!!! Error dropping database: {e} !!!")


if __name__ == "__main__":
    try:
        nuke_database(engine)
        create_db(engine)
        table_list = inspect(engine).get_table_names()
        print(table_list)
    except Exception as e:
        print(f"Error: {e}")
