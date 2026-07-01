from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from database.models import Base, Figurinha
import config


engine = create_engine(f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


def init_db() -> None:
    Base.metadata.create_all(engine)


def get_session() -> Session:
    return SessionLocal()


def get_figurinha_by_codigo(codigo: str) -> Figurinha | None:
    with get_session() as s:
        return s.query(Figurinha).filter(Figurinha.codigo == codigo).first()


def incrementar_quantidade(codigo: str) -> Figurinha | None:
    with get_session() as s:
        fig = s.query(Figurinha).filter(Figurinha.codigo == codigo).first()
        if fig:
            fig.quantidade += 1
            s.commit()
            s.refresh(fig)
        return fig


def resetar_colecao() -> None:
    with get_session() as s:
        s.query(Figurinha).update({"quantidade": 0})
        s.commit()


def get_todas_figurinhas() -> list[Figurinha]:
    with get_session() as s:
        return s.query(Figurinha).order_by(Figurinha.codigo).all()
