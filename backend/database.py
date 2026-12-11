from sqlmodel import SQLModel, Session, create_engine

engine = create_engine("sqlite:///backend/petal.db")


def create_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
