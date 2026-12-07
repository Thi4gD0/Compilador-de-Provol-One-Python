# Código do analisador sintático, que confere a gramática, checa os tipos e monta o programa em Python
# Cada regra da gramática é uma função p_ e o texto entre aspas logo abaixo do def é a própria regra, que o PLY lê
# Cada expressão vira um Exp com o seu tipo, o seu código Python e a posição dela no texto, e cada comando vira uma lista de linhas de Python

import keyword
from collections import namedtuple

import ply.yacc as yacc

from . import lexico
from . import tipo as T
from .erro import Diagnostico, ErrosDeCompilacao

# Pacote que cada expressão devolve, com o tipo, o código Python e onde ela começa e termina no texto
Exp = namedtuple("Exp", "tipo cod ini fim")

# Pacote que a tabela de símbolos guarda para cada variável declarada
Simbolo = namedtuple("Simbolo", "nome tipo secao linha coluna")

# Nomes que não podem ser variáveis, porque são palavras do Python ou nomes usados pelo código gerado
NOMES_PROIBIDOS = set(keyword.kwlist) | {"int", "float", "str", "print", "range", "sys", "_"}

# Nome da função do Python que converte para cada tipo da linguagem
PYTHON_DO_TIPO = {T.INTEIRO: "int", T.FLOAT: "float", T.STRING: "str"}


# Coloca quatro espaços na frente de cada linha, para ela ficar dentro de um bloco do Python
def indentar(linhas):
    return ["    " + linha for linha in linhas]


class CompiladorProvol:
    tokens = lexico.tokens

    # Prepara a tabela de símbolos, a lista de erros e o parser para compilar o texto recebido
    def __init__(self, texto):
        self.texto = texto
        self.simbolos = {}
        self.erros = []
        self.ja_avisadas = set()
        self.entradas = []
        self.saidas = []
        self.locais = []
        self.no_cabecalho = True
        self.lexer = lexico.criar_lexer()
        self.parser = yacc.yacc(module=self, start="programa", debug=False,
                                write_tables=False, errorlog=yacc.NullLogger())


    # Descobre a linha e a coluna de uma posição do texto
    def linha_e_coluna(self, posicao):
        linha = self.texto.count("\n", 0, posicao) + 1
        return linha, lexico.coluna(self.texto, posicao)

    # Recorta um pedaço do texto do programa, juntando os espaços repetidos
    def trecho(self, ini, fim):
        return " ".join(self.texto[ini:fim].split())

    # Descobre a posição onde termina o token p[i]
    def fim(self, p, i):
        token = p.slice[i]
        if hasattr(token, "fim"):
            return token.fim
        return token.lexpos + len(token.value)

    # Guarda um erro de tipo na lista, para mostrar todos juntos no final
    def erro(self, posicao, titulo, detalhes=(), regra=None):
        linha, col = self.linha_e_coluna(posicao)
        self.erros.append(Diagnostico(linha, col, titulo, detalhes, regra))

    # Procura a variável na tabela de símbolos e avisa uma única vez quando ela não foi declarada
    def buscar(self, nome, posicao):
        simbolo = self.simbolos.get(nome)
        if simbolo is None and nome not in self.ja_avisadas:
            self.ja_avisadas.add(nome)
            self.erro(posicao, f"variavel '{nome}' nao declarada", [],
                      "toda variavel deve ser declarada em ENTRADA, SAIDA ou "
                      "VARIAVEIS antes de ser usada")
        return simbolo

    # Monta o Python de uma condição, em que um inteiro vale como verdadeiro quando é diferente de zero
    def codigo_condicao(self, e):
        if e.tipo == T.LOGICO:
            return e.cod
        return f"{e.cod} != 0"