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


    ### Comandos ###


    # Um ou mais comandos seguidos, juntando as linhas de Python de cada um
    def p_cmds(self, p):
        """cmds : cmds cmd
                | cmd"""
        if len(p) == 3:
            p[0] = p[1] + p[2]
        else:
            p[0] = p[1]

    # Atribuição, que confere se o tipo da expressão combina com o tipo da variável
    def p_cmd_atribuicao(self, p):
        "cmd : ID ATRIB expr"
        nome, inicio, e = p[1], p.lexpos(1), p[3]
        p[0] = []
        simbolo = self.buscar(nome, inicio)
        if simbolo is None:
            return
        resultado = T.verifica_atribuicao(simbolo.tipo, e.tipo)
        if isinstance(resultado, T.Violacao):
            self.erro(inicio, f"erro de tipo na atribuicao '{self.trecho(inicio, e.fim)}'",
                      [f"Variavel '{nome}': {simbolo.tipo}",
                       f"Expressao '{self.trecho(e.ini, e.fim)}': {T.exibe_nome_tipo(e.tipo)}"]
                      + resultado.detalhes, resultado.regra)
        elif resultado == "promove":
            p[0] = [f"{nome} = float({e.cod})"]
        else:
            p[0] = [f"{nome} = {e.cod}"]

    # INC, que soma 1 na variável quando ela é numérica
    def p_cmd_inc(self, p):
        "cmd : INC ABRE_PAR ID FECHA_PAR"
        nome, inicio = p[3], p.lexpos(1)
        p[0] = []
        simbolo = self.buscar(nome, p.lexpos(3))
        if simbolo is None:
            return
        violacao = T.inc(simbolo.tipo)
        if violacao:
            self.erro(inicio, f"erro de tipo no comando '{self.trecho(inicio, self.fim(p, 4))}'",
                      [f"Variavel '{nome}': {simbolo.tipo}"] + violacao.detalhes, violacao.regra)
        else:
            p[0] = [f"{nome} += 1"]

    # ZERA, que volta a variável para o valor zero do seu tipo
    def p_cmd_zera(self, p):
        "cmd : ZERA ABRE_PAR ID FECHA_PAR"
        nome = p[3]
        p[0] = []
        simbolo = self.buscar(nome, p.lexpos(3))
        if simbolo is not None:
            p[0] = [f"{nome} = {T.VALOR_INICIAL[simbolo.tipo]}"]

    # Confere se a expressão pode ser usada como condição do SE ou do ENQUANTO
    def checar_condicao(self, e, comando):
        violacao = T.regra_condicao(e.tipo)
        if violacao:
            self.erro(e.ini, f"erro de tipo na condicao do {comando} "
                             f"'{self.trecho(e.ini, e.fim)}'", violacao.detalhes, violacao.regra)

    # ENQUANTO que vira um while do Python
    def p_cmd_enquanto(self, p):
        "cmd : ENQUANTO expr FACA cmds FIM"
        self.checar_condicao(p[2], "ENQUANTO")
        p[0] = [f"while {self.codigo_condicao(p[2])}:"] + indentar(p[4])

    # SE sem SENAO, que vira um if do Python
    def p_cmd_se(self, p):
        "cmd : SE expr ENTAO cmds FIM"
        self.checar_condicao(p[2], "SE")
        p[0] = [f"if {self.codigo_condicao(p[2])}:"] + indentar(p[4])

    # SE com SENAO, que vira um if com else
    def p_cmd_se_senao(self, p):
        "cmd : SE expr ENTAO cmds SENAO cmds FIM"
        self.checar_condicao(p[2], "SE")
        p[0] = ([f"if {self.codigo_condicao(p[2])}:"] + indentar(p[4])
                + ["else:"] + indentar(p[6]))

    # FACA ... VEZES, que vira um for, sendo que a quantidade é um fator para FACA y = x - 3 VEZES não ter duas leituras
    def p_cmd_faca_vezes(self, p):
        "cmd : FACA cmds fator VEZES"
        quantidade = p[3]
        violacao = T.repeticao(quantidade.tipo)
        if violacao:
            self.erro(quantidade.ini, "erro de tipo na quantidade de repeticoes do FACA "
                      f"'{self.trecho(quantidade.ini, quantidade.fim)}'",
                      violacao.detalhes, violacao.regra)
        p[0] = [f"for _ in range({quantidade.cod}):"] + indentar(p[2])



    ### Expressões, da menor para a maior precedência ###
    ### OU, E, NAO, comparação, + e -, * e /, menos unário e o fator ###


    # Confere uma operação com dois operandos e monta o Exp do resultado
    def binaria(self, p, regra, cod):
        esq, op, dir_ = p[1], p[2], p[3]
        tipo = regra(op, esq.tipo, dir_.tipo)
        if isinstance(tipo, T.Violacao):
            self.erro(esq.ini, f"erro de tipo na expressao '{self.trecho(esq.ini, dir_.fim)}'",
                      tipo.detalhes, tipo.regra)
            tipo = T.ERRO
        return Exp(tipo, cod, esq.ini, dir_.fim)

    # Operador OU, que vira o or do Python
    def p_expr_ou(self, p):
        "expr : expr OU conj"
        cod = f"{self.codigo_condicao(p[1])} or {self.codigo_condicao(p[3])}"
        p[0] = self.binaria(p, T.regra_operador_logico, cod)

    # Operador E, que vira o and do Python
    def p_conj_e(self, p):
        "conj : conj E neg"
        cod = f"{self.codigo_condicao(p[1])} and {self.codigo_condicao(p[3])}"
        p[0] = self.binaria(p, T.regra_operador_logico, cod)

    # Operador NAO, que vira o not do Python
    def p_neg_nao(self, p):
        "neg : NAO neg"
        e, inicio = p[2], p.lexpos(1)
        tipo = T.regra_operador_logico("NAO", e.tipo)
        if isinstance(tipo, T.Violacao):
            self.erro(inicio, f"erro de tipo na expressao '{self.trecho(inicio, e.fim)}'",
                      tipo.detalhes, tipo.regra)
            tipo = T.ERRO
        p[0] = Exp(tipo, f"not {self.codigo_condicao(e)}", inicio, e.fim)

    # Comparação entre duas somas, que não é recursiva e por isso não aceita 1 < x < 10
    def p_rel(self, p):
        "rel : soma op_rel soma"
        p[0] = self.binaria(p, T.regra_comparacoes, f"{p[1].cod} {p[2]} {p[3].cod}")

    # Os seis operadores de comparação
    def p_op_rel(self, p):
        """op_rel : IGUAL
                  | DIFERENTE
                  | MENOR
                  | MENOR_IGUAL
                  | MAIOR
                  | MAIOR_IGUAL"""
        p[0] = p[1]

    # Soma e subtração, com recursão à esquerda para 10 - 3 - 2 dar 5
    def p_soma(self, p):
        """soma : soma MAIS termo
                | soma MENOS termo"""
        p[0] = self.binaria(p, T.regra_aritmetica, f"{p[1].cod} {p[2]} {p[3].cod}")

    # Multiplicação
    def p_termo_vezes(self, p):
        "termo : termo VEZES_OP unario"
        p[0] = self.binaria(p, T.regra_aritmetica, f"{p[1].cod} * {p[3].cod}")

    # Divisão, que entre dois inteiros corta as casas decimais e que recusa a divisão pela constante zero
    def p_termo_divide(self, p):
        "termo : termo DIVIDE unario"
        esq, dir_ = p[1], p[3]
        if dir_.cod in ("0", "0.0") and esq.tipo in T.NUMERICOS:
            self.erro(esq.ini, f"divisao por zero na expressao '{self.trecho(esq.ini, dir_.fim)}'",
                      ["Divisor: a constante 0"], "o divisor nao pode ser a constante zero")
            p[0] = Exp(T.ERRO, "0", esq.ini, dir_.fim)
            return
        if esq.tipo == T.INTEIRO and dir_.tipo == T.INTEIRO:
            cod = f"int({esq.cod} / {dir_.cod})"
        else:
            cod = f"{esq.cod} / {dir_.cod}"
        p[0] = self.binaria(p, T.regra_aritmetica, cod)

    # Menos na frente de um valor
    def p_unario_menos(self, p):
        "unario : MENOS unario"
        e, inicio = p[2], p.lexpos(1)
        tipo = T.menos_unario(e.tipo)
        if isinstance(tipo, T.Violacao):
            self.erro(inicio, f"erro de tipo na expressao '{self.trecho(inicio, e.fim)}'",
                      tipo.detalhes, tipo.regra)
            tipo = T.ERRO
        p[0] = Exp(tipo, f"-{e.cod}", inicio, e.fim)

    # Regras que só repassam o valor de um nível para o nível de cima
    def p_repasse(self, p):
        """expr : conj
           conj : neg
           neg : rel
           rel : soma
           soma : termo
           termo : unario
           unario : fator"""
        p[0] = p[1]

    # Número inteiro escrito no programa
    def p_fator_inteiro(self, p):
        "fator : NUM_INTEIRO"
        p[0] = Exp(T.INTEIRO, str(p[1]), p.lexpos(1), self.fim(p, 1))

    # Número float escrito no programa
    def p_fator_float(self, p):
        "fator : NUM_FLOAT"
        p[0] = Exp(T.FLOAT, str(p[1]), p.lexpos(1), self.fim(p, 1))

    # Texto escrito no programa, em que o repr coloca as aspas do Python
    def p_fator_texto(self, p):
        "fator : TEXTO"
        p[0] = Exp(T.STRING, repr(p[1]), p.lexpos(1), self.fim(p, 1))

    # Nome de variável, que pega o tipo na tabela de símbolos
    def p_fator_id(self, p):
        "fator : ID"
        simbolo = self.buscar(p[1], p.lexpos(1))
        tipo = simbolo.tipo if simbolo else T.ERRO
        p[0] = Exp(tipo, p[1], p.lexpos(1), self.fim(p, 1))

    # Expressão entre parênteses, que mantém os parênteses no Python
    def p_fator_parenteses(self, p):
        "fator : ABRE_PAR expr FECHA_PAR"
        e = p[2]
        p[0] = Exp(e.tipo, f"({e.cod})", p.lexpos(1), self.fim(p, 3))

    # Conversão explícita como inteiro(x), float(x) ou string(x)
    def p_fator_conversao(self, p):
        "fator : TIPO ABRE_PAR expr FECHA_PAR"
        alvo, e, inicio, fim = p[1], p[3], p.lexpos(1), self.fim(p, 4)
        tipo = T.regra_conversao(alvo, e.tipo)
        if isinstance(tipo, T.Violacao):
            self.erro(inicio, f"erro de tipo na conversao '{self.trecho(inicio, fim)}'",
                      tipo.detalhes, tipo.regra)
            tipo = T.ERRO
        p[0] = Exp(tipo, f"{PYTHON_DO_TIPO[alvo]}({e.cod})", inicio, fim)



    ### Erros de sintaxe ###


    # Chamado pelo PLY quando o programa não segue a gramática, e para a compilação na hora
    def p_error(self, token):
        if token is None:
            linha = self.texto.rstrip().count("\n") + 1
            raise Diagnostico(linha, None, "erro sintatico: o arquivo terminou antes da hora, " "falta fechar o programa ou algum bloco com FIM")
        dica = ""
        if token.type == "ID" and self.no_cabecalho:
            dica = " (as variaveis de uma lista devem ser separadas por virgula)"
        col = lexico.coluna(self.texto, token.lexpos)
        raise Diagnostico(token.lineno, col, f"erro sintatico: token inesperado '{token.value}'{dica}")


    
    ### Compila e monta o arquivo Python ###
    

    # Analisa o programa inteiro e, se não houver erro de tipo, monta o Python
    def compilar(self, nome_arquivo):
        corpo = self.parser.parse(self.texto, lexer=self.lexer)
        if self.erros:
            raise ErrosDeCompilacao(self.erros)
        return self.montar(corpo, nome_arquivo)

    # Monta o arquivo Python final, que lê as entradas, roda os comandos e mostra as saídas
    def montar(self, corpo, nome_arquivo):
        nomes_entrada = " ".join(s.nome for s in self.entradas)
        linhas = [f"# Gerado pelo compilador Provol-One a partir de {nome_arquivo}",
                  "import sys",
                  "",
                  f"if len(sys.argv) != {len(self.entradas) + 1}:",
                  f"    print('Uso: python', sys.argv[0], '{nomes_entrada}')",
                  "    sys.exit(2)",
                  ""]
        for i, s in enumerate(self.entradas, start=1):
            linhas.append(f"{s.nome} = {PYTHON_DO_TIPO[s.tipo]}(sys.argv[{i}])")
        for s in self.saidas + self.locais:
            linhas.append(f"{s.nome} = {T.VALOR_INICIAL[s.tipo]}")
        linhas.append("")
        linhas += corpo
        linhas.append("")
        for s in self.saidas:
            linhas.append(f"print('{s.nome} =', {s.nome})")
        return "\n".join(linhas) + "\n"

# Função usada pelo provolc.py para compilar um texto de uma vez
def compilar(texto, nome_arquivo="programa.pv"):
    return CompiladorProvol(texto).compilar(nome_arquivo)