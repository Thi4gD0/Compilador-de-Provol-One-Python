# classe Diagnostico que guarda um erro so, com a linha, a coluna, a explicacao
# e a regra que foi quebrada, para depois montar a mensagem que aparece na tela
class Diagnostico(Exception):

    def __init__(self, linha, coluna, titulo, detalhes=(), regra=None):
        self.linha = linha
        self.coluna = coluna
        self.titulo = titulo
        self.detalhes = list(detalhes)
        self.regra = regra

    # agrupa as informacoes guardadas e monta o texto do erro
    # do jeito que aparece na tela, com uma informacao por linha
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


# junta todos os erros de tipo do programa
# para mostrar tudo de uma vez so no final da compilacao
class ErrosDeCompilacao(Exception):

    def __init__(self, erros):
        self.erros = erros

    # pede para cada erro montar o seu texto e junta todos,
    # deixando uma linha em branco entre um e outro
    def formata_mensagem(self):
        return "\n\n".join(erro.formata_mensagem() for erro in self.erros)
