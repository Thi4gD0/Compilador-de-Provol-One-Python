
# mensagens de aviso de erro ao rodar o compilador


# indica qual foi o erro e onde ocorreu
class Diagnostico(Exception):

    def __init__(self, linha, coluna, titulo, detalhes=(), regra=None):
        self.linha = linha
        self.coluna = coluna
        self.titulo = titulo
        self.detalhes = list(detalhes)
        self.regra = regra

    def formatar(self):
        inicio = f"Linha {self.linha}"
        if self.coluna is not None:
            inicio += f", coluna {self.coluna}"
        linhas = [f"{inicio}: {self.titulo}."]
        for detalhe in self.detalhes:
            linhas.append(detalhe + ".")
        if self.regra:
            linhas.append(f"Regra violada: {self.regra}.")
        return "\n".join(linhas)


# junta os erros de tipo do programa e mostra de uma vez so a partir do diagnostico
class ErrosDeCompilacao(Exception):

    def __init__(self, erros):
        self.erros = erros

    def formatar(self):
        return "\n\n".join(erro.formatar() for erro in self.erros)