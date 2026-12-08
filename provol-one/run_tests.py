
import glob
import subprocess
import sys


# Código que roda todos os testes do compilador, sempre de dentro da pasta do projeto
# Os programas de teste/acertos têm que compilar e mostrar a mesma saída do .esperado.txt
# Os programas de teste/falhas têm que ser recusados com a mesma mensagem do .erro.txt


# Roda um comando no terminal e guarda o que ele mostrou
def rodar(comando):
    return subprocess.run(comando, capture_output=True, text=True)

# Lê um arquivo de texto inteiro, sem os espaços do começo e do fim
def le_arquivo(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return arquivo.read().strip()

# Testa um programa que tem que funcionar, devolvendo None quando passa ou a explicação do problema
def testa_acerto(pv):
    base = pv[:-3]
    r = rodar([sys.executable, "provolc.py", pv])
    if r.returncode != 0:
        return "foi rejeitado, mas devia compilar:\n" + r.stderr
    valores = le_arquivo(base + ".entrada").split()
    r = rodar([sys.executable, base + ".py"] + valores)
    esperado = le_arquivo(base + ".esperado.txt")
    if r.stdout.strip() != esperado:
        return f"saida diferente\n--- esperado\n{esperado}\n--- obtido\n{r.stdout}{r.stderr}"
    return None

# Testa um programa que tem que ser recusado, devolvendo None quando passa ou a explicação do problema
def testa_falha(pv):
    r = rodar([sys.executable, "provolc.py", pv])
    if r.returncode == 0:
        return "foi aceito, mas devia ser rejeitado"
    esperado = le_arquivo(pv[:-3] + ".erro.txt")
    if r.stderr.strip() != esperado:
        return f"mensagem diferente\n--- esperado\n{esperado}\n--- obtido\n{r.stderr.strip()}"
    return None

# Junta todos os testes, roda um por um e mostra o resultado final
def main():
    testes = []
    for pv in sorted(glob.glob("teste/acertos/*.pv")):
        testes.append((pv, testa_acerto))
    for pv in sorted(glob.glob("teste/falhas/*.pv")):
        testes.append((pv, testa_falha))

    falhas = 0
    for pv, testar in testes:
        problema = testar(pv)
        if problema is None:
            print(f"[OK] {pv}")
        else:
            falhas += 1
            print(f"[FALHOU] {pv}\n{problema}\n")
    print(f"\n{len(testes) - falhas}/{len(testes)} testes passaram.")

if __name__ == "__main__":
    main()