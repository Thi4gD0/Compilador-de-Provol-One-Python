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
    leitor_argumentos = argparse.ArgumentParser(description="Compilador Provol-One para Python")
    leitor_argumentos.add_argument("entrada", help="arquivo .pv")
    leitor_argumentos.add_argument("-o", "--saida", help="nome do arquivo .py gerado")
    leitor_argumentos.add_argument("--executar", nargs="*", metavar="VALOR",
                                   help="executa o .py gerado com esses valores de ENTRADA")
    argumentos_lidos = leitor_argumentos.parse_args()

    with open(argumentos_lidos.entrada, encoding="utf-8") as arquivo:
        texto = arquivo.read()

    try:
        codigo = compilar(texto, os.path.basename(argumentos_lidos.entrada))
    except (Diagnostico, ErrosDeCompilacao) as erro_encontrado:
        print(erro_encontrado.formata_mensagem(), file=sys.stderr)
        if isinstance(erro_encontrado, ErrosDeCompilacao) and len(erro_encontrado.erros) > 1:
            print(f"\n{len(erro_encontrado.erros)} erros encontrados.", file=sys.stderr)
        return 1

    nome_sem_extensao = os.path.splitext(argumentos_lidos.entrada)[0]
    saida = argumentos_lidos.saida or f"{nome_sem_extensao}.py"
    with open(saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(codigo)
    print(f"Compilado sem erros: {saida}", file=sys.stderr)

    if argumentos_lidos.executar is not None:
        return subprocess.run([sys.executable, saida] + argumentos_lidos.executar).returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
