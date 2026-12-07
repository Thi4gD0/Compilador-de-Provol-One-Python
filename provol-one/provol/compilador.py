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
        if e.tipo == T.LOGICO:git 
            return e.cod
        return f"{e.cod} != 0"


    ### Programa e Cabecalho ###

    # O programa é o cabeçalho, depois os comandos e por fim o FIM
    def p_programa(self, p):
        "programa : cabecalho cmds FIM"
        p[0] = p[2]

    # O cabeçalho tem as declarações e é aqui que a tabela de símbolos é preenchida, antes de qualquer comando
    def p_cabecalho(self, p):
        """cabecalho : PROGRAM ENTRADA decls SAIDA decls locais
                     | ENTRADA decls SAIDA decls locais"""
        if len(p) == 7:
            entradas, saidas, locais = p[3], p[5], p[6]
        else:
            entradas, saidas, locais = p[2], p[4], p[5]
        secoes = [("ENTRADA", entradas, self.entradas),
                  ("SAIDA", saidas, self.saidas),
                  ("VARIAVEIS", locais, self.locais)]
        for secao, declaracoes, lista in secoes:
            for tipo, nome, posicao in declaracoes:
                if nome in self.simbolos:
                    antigo = self.simbolos[nome]
                    self.erro(posicao, f"variavel '{nome}' declarada mais de uma vez",
                              [f"Primeira declaracao: linha {antigo.linha}, coluna "
                               f"{antigo.coluna}, em {antigo.secao}, como {antigo.tipo}"],
                              "cada variavel deve ser declarada uma unica vez")
                elif nome in NOMES_PROIBIDOS:
                    self.ja_avisadas.add(nome)
                    self.erro(posicao, f"o nome '{nome}' nao pode ser usado como variavel", [],
                              "as palavras do Python e os nomes int, float, str, print, "
                              "range, sys e _ sao usados pelo codigo gerado")
                else:
                    linha, col = self.linha_e_coluna(posicao)
                    simbolo = Simbolo(nome, tipo, secao, linha, col)
                    self.simbolos[nome] = simbolo
                    lista.append(simbolo)
        self.no_cabecalho = False

    # A seção VARIAVEIS é opcional
    def p_locais(self, p):
        """locais : VARIAVEIS decls
                  | vazio"""
        if len(p) == 3:
            p[0] = p[2]
        else:
            p[0] = []

    # Regra vazia, usada quando uma parte opcional não aparece
    def p_vazio(self, p):
        "vazio :"
        p[0] = None

    # Declarações com variáveis sem tipo no começo, que viram inteiro, seguidas de grupos com tipo
    def p_decls_sem_tipo_e_com_tipo(self, p):
        "decls : lista grupos"
        p[0] = [(T.INTEIRO, nome, pos) for nome, pos in p[1]] + p[2]

    # Declarações só com variáveis sem tipo, como no ENTRADA X, Y do enunciado
    def p_decls_sem_tipo(self, p):
        "decls : lista"
        p[0] = [(T.INTEIRO, nome, pos) for nome, pos in p[1]]

    # Declarações só com grupos que têm tipo
    def p_decls_com_tipo(self, p):
        "decls : grupos"
        p[0] = p[1]

    # Um ou mais grupos de declaração seguidos
    def p_grupos(self, p):
        """grupos : grupos grupo
                  | grupo"""
        if len(p) == 3:
            p[0] = p[1] + p[2]
        else:
            p[0] = p[1]

    # Um grupo é um tipo seguido da lista de variáveis desse tipo
    def p_grupo(self, p):
        "grupo : TIPO lista"
        p[0] = [(p[1], nome, pos) for nome, pos in p[2]]

    # Uma lista de nomes separados por vírgula, guardando a posição de cada um
    def p_lista(self, p):
        """lista : lista VIRGULA ID
                 | ID"""
        if len(p) == 4:
            p[0] = p[1] + [(p[3], p.lexpos(3))]
        else:
            p[0] = [(p[1], p.lexpos(1))]