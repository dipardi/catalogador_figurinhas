from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Figurinha(Base):
    __tablename__ = "figurinhas"

    id = Column(Integer, primary_key=True, autoincrement=True)
    codigo = Column(String, unique=True, nullable=False)   # ex: BRA_01
    nome = Column(String, nullable=False)
    pais = Column(String, nullable=False)                  # ex: Brasil
    sigla = Column(String, nullable=False)                 # ex: BRA
    clube = Column(String, default="")
    posicao = Column(String, default="")
    idade = Column(Integer, default=0)
    altura = Column(String, default="")                    # ex: 1,89m
    quantidade = Column(Integer, default=0)

    @property
    def status(self) -> str:
        if self.quantidade == 0:
            return "Nova"
        if self.quantidade == 1:
            return "Colada (1)"
        return f"Repetida ({self.quantidade}x)"

    def to_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "nome": self.nome,
            "pais": self.pais,
            "sigla": self.sigla,
            "clube": self.clube,
            "posicao": self.posicao,
            "idade": self.idade,
            "altura": self.altura,
            "quantidade": self.quantidade,
            "status": self.status,
        }
