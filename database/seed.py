from database.db import init_db, get_session
from database.models import Figurinha
from database.seed_data import FIGURINHAS


def popular_banco(limpar: bool = False) -> None:
    init_db()
    with get_session() as session:
        existentes = session.query(Figurinha).count()
        if existentes > 0 and not limpar:
            print(f"Banco já possui {existentes} figurinhas. Pulando seed.")
            return

        if limpar:
            session.query(Figurinha).delete()
            session.commit()

        objetos = [Figurinha(**dados) for dados in FIGURINHAS]
        session.bulk_save_objects(objetos)
        session.commit()
        print(f"{len(objetos)} figurinhas inseridas com sucesso.")


if __name__ == "__main__":
    popular_banco(limpar=True)
