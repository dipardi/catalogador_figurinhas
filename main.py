import sys
import os

# Garante que o diretório raiz do projeto está no path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.seed import popular_banco
from ui.app import App


def main() -> None:
    print("=" * 50)
    print("  Catalogador de Figurinhas Panini — Copa do Mundo")
    print("=" * 50)

    # Inicializa banco e popula se necessário
    popular_banco(limpar=False)

    app = App()
    app.protocol("WM_DELETE_WINDOW", app.fechar)
    app.mainloop()


if __name__ == "__main__":
    main()
