# Código das mensagens de erro, que mostram ao programador o que deu errado e em qual lugar do programa


# Guarda um erro com a linha, a coluna, a explicação e a regra que foi quebrada
class Diagnostico(Exception):

    def __init__(self, linha, coluna, titulo, detalhes=(), regra=None):
        self.linha = linha
        self.coluna = coluna
        self.titulo = titulo
        self.detalhes = list(detalhes)
        self.regra = regra

    def formata_mensagem(self):
        inicio = f"Linha {self.linha}"
        if self.coluna is not None:
            inicio += f", coluna {self.coluna}"
        linhas = [f"{inicio}: {self.titulo}."]
        for detalhe in self.detalhes:
            linhas.append(f"{detalhe}.")
        if self.regra:
            linhas.append(f"Regra violada: {self.regra}.")
        return "\n".join(linhas)


# Junta os erros de tipo do programa para mostrar todos de uma só vez
class ErrosDeCompilacao(Exception):

    def __init__(self, erros):
        self.erros = erros

    def formata_mensagem(self):
        return "\n\n".join(erro.formata_mensagem() for erro in self.erros)
