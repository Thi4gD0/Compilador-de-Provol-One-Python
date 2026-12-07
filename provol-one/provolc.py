
import argparse
import os
import subprocess
import sys

from provol.compilador import compilar
from provol.erro import Diagnostico, ErrosDeCompilacao



# Código da linha de comando do compilador, que lê o arquivo .pv, compila e grava o .py
# Exemplos de uso
#   python provolc.py programa.pv                   gera o programa.py
#   python provolc.py programa.pv -o saida.py       escolhe o nome do arquivo gerado
#   python provolc.py programa.pv --executar 3 4    gera e já executa com as entradas 3 e 4



# Lê os argumentos, compila o programa e mostra os erros ou grava o Python gerado
def main():
    argumentos = argparse.ArgumentParser(description="Compilador Provol-One para Python")
    argumentos.add_argument("entrada", help="arquivo .pv")
    argumentos.add_argument("-o", "--saida", help="nome do arquivo .py gerado")
    argumentos.add_argument("--executar", nargs="*", metavar="VALOR",
                            help="executa o .py gerado com esses valores de ENTRADA")
    args = argumentos.parse_args()

    with open(args.entrada, encoding="utf-8") as arquivo:
        texto = arquivo.read()

    try:
        codigo = compilar(texto, os.path.basename(args.entrada))
    except (Diagnostico, ErrosDeCompilacao) as e:
        print(e.formatar(), file=sys.stderr)
        if isinstance(e, ErrosDeCompilacao) and len(e.erros) > 1:
            print(f"\n{len(e.erros)} erros encontrados.", file=sys.stderr)
        return 1

    saida = args.saida or os.path.splitext(args.entrada)[0] + ".py"
    with open(saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(codigo)
    print(f"Compilado sem erros: {saida}", file=sys.stderr)

    if args.executar is not None:
        return subprocess.run([sys.executable, saida] + args.executar).returncode
    return 0

if __name__ == "__main__":
    sys.exit(main())