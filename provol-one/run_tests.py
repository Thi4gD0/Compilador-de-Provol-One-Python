# Código que roda todos os testes do compilador, sempre de dentro da pasta do projeto
# Os programas de teste/acertos têm que compilar e mostrar a mesma saída do .esperado.txt
# Os programas de teste/falhas têm que ser recusados com a mesma mensagem do .erro.txt

import glob
import subprocess
import sys


# Roda um comando no terminal e guarda o que ele mostrou
def roda_comando(comando):
    return subprocess.run(comando, capture_output=True, text=True)


# Lê um arquivo de texto inteiro, sem os espaços do começo e do fim
def le_arquivo(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return arquivo.read().strip()


# Testa um programa que tem que funcionar, devolvendo None quando passa ou a explicação do problema
def testa_acerto(caminho_programa):
    caminho_sem_extensao = caminho_programa[:-3]
    resultado = roda_comando([sys.executable, "provolc.py", caminho_programa])
    if resultado.returncode != 0:
        return f"foi rejeitado, mas devia compilar:\n{resultado.stderr}"
    valores = le_arquivo(f"{caminho_sem_extensao}.entrada").split()
    resultado = roda_comando([sys.executable, f"{caminho_sem_extensao}.py"] + valores)
    esperado = le_arquivo(f"{caminho_sem_extensao}.esperado.txt")
    if resultado.stdout.strip() != esperado:
        return f"saida diferente\n--- esperado\n{esperado}\n--- obtido\n{resultado.stdout}{resultado.stderr}"
    return None


# Testa um programa que tem que ser recusado, devolvendo None quando passa ou a explicação do problema
def testa_falha(caminho_programa):
    resultado = roda_comando([sys.executable, "provolc.py", caminho_programa])
    if resultado.returncode == 0:
        return "foi aceito, mas devia ser rejeitado"
    caminho_sem_extensao = caminho_programa[:-3]
    esperado = le_arquivo(f"{caminho_sem_extensao}.erro.txt")
    if resultado.stderr.strip() != esperado:
        return f"mensagem diferente\n--- esperado\n{esperado}\n--- obtido\n{resultado.stderr.strip()}"
    return None


# Junta todos os testes, roda um por um e mostra o resultado final
def main():
    testes = []
    for caminho_programa in sorted(glob.glob("teste/acertos/*.pv")):
        testes.append((caminho_programa, testa_acerto))
    for caminho_programa in sorted(glob.glob("teste/falhas/*.pv")):
        testes.append((caminho_programa, testa_falha))

    falhas = 0
    for caminho_programa, funcao_teste in testes:
        problema = funcao_teste(caminho_programa)
        if problema is None:
            print(f"[OK] {caminho_programa}")
        else:
            falhas += 1
            print(f"[FALHOU] {caminho_programa}\n{problema}\n")
    print(f"\n{len(testes) - falhas}/{len(testes)} testes passaram.")


if __name__ == "__main__":
    main()
