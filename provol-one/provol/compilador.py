import keyword
from collections import namedtuple

import ply.yacc as yacc

from . import lexico
from . import tipo as regras_de_tipo
from .erro import Diagnostico, ErrosDeCompilacao

# cada expressao devolve, com o tipo, o codigo Python
# e onde ela comeca e termina no texto do programa
Expressao = namedtuple("Expressao", "tipo codigo inicio fim")

# a tabela de simbolos guarda para cada variavel declarada
Simbolo = namedtuple("Simbolo", "nome tipo secao linha coluna")

# nomes que nao podem ser variaveis, porque sao palavras do Python
# ou nomes que o codigo gerado ja usa
NOMES_PROIBIDOS = set(keyword.kwlist) | {"int", "float", "str", "print", "range", "sys", "_"}

# nome da funcao do Python que converte para cada tipo da linguagem
PYTHON_DO_TIPO = {regras_de_tipo.INTEIRO: "int",
                  regras_de_tipo.FLOAT: "float",
                  regras_de_tipo.STRING: "str"}


# acrescenta quatro espacos na frente de cada linha, para que ela fique
# corretamente dentro do bloco de um while, de um if ou de um for
def indenta_linhas(linhas):
    return [f"    {linha}" for linha in linhas]


# classe principal do compilador, que le a gramatica, confere os tipos e monta o Python,
# sendo que o tokens informa ao PLY quais tokens o lexico consegue gerar
class CompiladorProvol:
    tokens = lexico.tokens

    # prepara a tabela de simbolos, a lista de erros e o parser
    # antes de comecar a compilar o texto recebido
    def __init__(self, texto):
        self.texto = texto
        self.simbolos = {}
        self.erros = []
        self.ja_avisadas = set()
        self.entradas = []
        self.saidas = []
        self.locais = []
        self.no_cabecalho = True
        self.lexer = lexico.cria_lexer()
        self.parser = yacc.yacc(module=self, start="programa", debug=False,
                                write_tables=False, errorlog=yacc.NullLogger())

    # descobre em qual linha e em qual coluna fica uma posicao do texto
    def calcula_linha_e_coluna(self, posicao):
        linha = self.texto.count("\n", 0, posicao) + 1
        return linha, lexico.calcula_coluna(self.texto, posicao)

    # separa um pequeno pedaco do programa para mostrar na mensagem de erro,
    # juntando os espacos repetidos que aparecem no meio dele
    def recorta_trecho(self, inicio, fim):
        return " ".join(self.texto[inicio:fim].split())

    # localiza a posicao exata onde termina o token p[indice_token]
    def calcula_fim_token(self, p, indice_token):
        token = p.slice[indice_token]
        if hasattr(token, "fim"):
            return token.fim
        return token.lexpos + len(token.value)

    # guarda um erro de tipo sem interromper a compilacao, e dessa forma
    # todos os erros encontrados aparecem juntos no final
    def registra_erro(self, posicao, titulo, detalhes=(), regra=None):
        linha, numero_coluna = self.calcula_linha_e_coluna(posicao)
        self.erros.append(Diagnostico(linha, numero_coluna, titulo, detalhes, regra))

    # procura a variavel na tabela de simbolos e, quando ela nao foi declarada,
    # avisa apenas na primeira vez para nao repetir o mesmo erro
    def busca_variavel(self, nome, posicao):
        simbolo = self.simbolos.get(nome)
        if simbolo is None and nome not in self.ja_avisadas:
            self.ja_avisadas.add(nome)
            self.registra_erro(posicao, f"variavel '{nome}' nao declarada", [],
                               "toda variavel deve ser declarada em ENTRADA, SAIDA ou VARIAVEIS antes de ser usada")
        return simbolo

    # escreve a condicao em Python e, quando ela e um inteiro, acrescenta o != 0
    # para que ele funcione como verdadeiro ou falso
    def monta_codigo_condicao(self, expressao):
        if expressao.tipo == regras_de_tipo.LOGICO:
            return expressao.codigo
        return f"{expressao.codigo} != 0"

    ### Programa e Cabecalho ###

    # representa o programa inteiro, formado pelo cabecalho, pelos comandos e pelo FIM
    def p_programa(self, p):
        "programa : cabecalho cmds FIM"
        p[0] = p[2]

    # le as declaracoes e guarda as variaveis na tabela de simbolos, recusando
    # as variaveis repetidas e os nomes proibidos antes de qualquer comando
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
                    self.registra_erro(posicao, f"variavel '{nome}' declarada mais de uma vez",
                                       [f"Primeira declaracao: linha {antigo.linha}, coluna {antigo.coluna}, em {antigo.secao}, como {antigo.tipo}"],
                                       "cada variavel deve ser declarada uma unica vez")
                elif nome in NOMES_PROIBIDOS:
                    self.ja_avisadas.add(nome)
                    self.registra_erro(posicao, f"o nome '{nome}' nao pode ser usado como variavel", [],
                                       "as palavras do Python e os nomes int, float, str, print, range, sys e _ sao usados pelo codigo gerado")
                else:
                    linha, numero_coluna = self.calcula_linha_e_coluna(posicao)
                    simbolo = Simbolo(nome, tipo, secao, linha, numero_coluna)
                    self.simbolos[nome] = simbolo
                    lista.append(simbolo)
        self.no_cabecalho = False

    # trata a secao VARIAVEIS, que pode ou nao aparecer no programa
    def p_locais(self, p):
        """locais : VARIAVEIS decls
                  | vazio"""
        if len(p) == 3:
            p[0] = p[2]
        else:
            p[0] = []

    # regra vazia, usada quando uma parte opcional do programa nao aparece
    def p_vazio(self, p):
        "vazio :"
        p[0] = None

    # aceita variaveis sem tipo no comeco, que se tornam inteiro,
    # seguidas pelos grupos que possuem o tipo escrito
    def p_decls_sem_tipo_e_com_tipo(self, p):
        "decls : lista grupos"
        p[0] = [(regras_de_tipo.INTEIRO, nome, posicao) for nome, posicao in p[1]] + p[2]

    # aceita somente variaveis sem tipo, como no ENTRADA X, Y do enunciado,
    # e todas elas se tornam inteiro
    def p_decls_sem_tipo(self, p):
        "decls : lista"
        p[0] = [(regras_de_tipo.INTEIRO, nome, posicao) for nome, posicao in p[1]]

    # cuida das declaracoes em que todos os grupos possuem o tipo escrito
    def p_decls_com_tipo(self, p):
        "decls : grupos"
        p[0] = p[1]

    # junta os grupos de declaracao que aparecem um depois do outro
    def p_grupos(self, p):
        """grupos : grupos grupo
                  | grupo"""
        if len(p) == 3:
            p[0] = p[1] + p[2]
        else:
            p[0] = p[1]

    # identifica um tipo seguido das suas variaveis, como no inteiro X, Y
    def p_grupo(self, p):
        "grupo : TIPO lista"
        p[0] = [(p[1], nome, posicao) for nome, posicao in p[2]]

    # coleta os nomes separados por virgula e guarda a posicao de cada um deles
    def p_lista(self, p):
        """lista : lista VIRGULA ID
                 | ID"""
        if len(p) == 4:
            p[0] = p[1] + [(p[3], p.lexpos(3))]
        else:
            p[0] = [(p[1], p.lexpos(1))]

    ### Comandos ###

    # reune os comandos seguidos em uma unica lista de linhas de Python
    def p_cmds(self, p):
        """cmds : cmds cmd
                | cmd"""
        if len(p) == 3:
            p[0] = p[1] + p[2]
        else:
            p[0] = p[1]

    # confere se o tipo da expressao combina com o tipo da variavel e,
    # quando um inteiro e guardado em um float, faz a conversao automaticamente
    def p_cmd_atribuicao(self, p):
        "cmd : ID ATRIB expr"
        nome, inicio, expressao = p[1], p.lexpos(1), p[3]
        p[0] = []
        simbolo = self.busca_variavel(nome, inicio)
        if simbolo is None:
            return
        resultado = regras_de_tipo.verifica_atribuicao(simbolo.tipo, expressao.tipo)
        if isinstance(resultado, regras_de_tipo.Violacao):
            trecho_comando = self.recorta_trecho(inicio, expressao.fim)
            trecho_expressao = self.recorta_trecho(expressao.inicio, expressao.fim)
            nome_tipo = regras_de_tipo.exibe_nome_tipo(expressao.tipo)
            self.registra_erro(inicio, f"erro de tipo na atribuicao '{trecho_comando}'",
                               [f"Variavel '{nome}': {simbolo.tipo}",
                                f"Expressao '{trecho_expressao}': {nome_tipo}"]
                               + resultado.detalhes, resultado.regra)
        elif resultado == "promove":
            p[0] = [f"{nome} = float({expressao.codigo})"]
        else:
            p[0] = [f"{nome} = {expressao.codigo}"]

    # converte o INC em um += 1, permitindo o uso apenas em variaveis numericas
    def p_cmd_inc(self, p):
        "cmd : INC ABRE_PAR ID FECHA_PAR"
        nome, inicio = p[3], p.lexpos(1)
        p[0] = []
        simbolo = self.busca_variavel(nome, p.lexpos(3))
        if simbolo is None:
            return
        violacao = regras_de_tipo.verifica_inc(simbolo.tipo)
        if violacao:
            trecho_comando = self.recorta_trecho(inicio, self.calcula_fim_token(p, 4))
            self.registra_erro(inicio, f"erro de tipo no comando '{trecho_comando}'",
                               [f"Variavel '{nome}': {simbolo.tipo}"] + violacao.detalhes, violacao.regra)
        else:
            p[0] = [f"{nome} += 1"]

    # faz o ZERA voltar a variavel para o valor inicial do seu tipo
    def p_cmd_zera(self, p):
        "cmd : ZERA ABRE_PAR ID FECHA_PAR"
        nome = p[3]
        p[0] = []
        simbolo = self.busca_variavel(nome, p.lexpos(3))
        if simbolo is not None:
            p[0] = [f"{nome} = {regras_de_tipo.VALOR_INICIAL[simbolo.tipo]}"]

    # verifica se a expressao usada no SE ou no ENQUANTO
    # pode realmente funcionar como uma condicao
    def verifica_condicao_comando(self, expressao, comando):
        violacao = regras_de_tipo.verifica_condicao(expressao.tipo)
        if violacao:
            trecho_condicao = self.recorta_trecho(expressao.inicio, expressao.fim)
            self.registra_erro(expressao.inicio, f"erro de tipo na condicao do {comando} '{trecho_condicao}'",
                               violacao.detalhes, violacao.regra)

    # transforma o ENQUANTO em um while, que repete os comandos enquanto a condicao for verdadeira
    def p_cmd_enquanto(self, p):
        "cmd : ENQUANTO expr FACA cmds FIM"
        self.verifica_condicao_comando(p[2], "ENQUANTO")
        p[0] = [f"while {self.monta_codigo_condicao(p[2])}:"] + indenta_linhas(p[4])

    # traduz o SE sem SENAO para um if simples do Python
    def p_cmd_se(self, p):
        "cmd : SE expr ENTAO cmds FIM"
        self.verifica_condicao_comando(p[2], "SE")
        p[0] = [f"if {self.monta_codigo_condicao(p[2])}:"] + indenta_linhas(p[4])

    # gera um if com else a partir do SE com SENAO, criando os dois caminhos possiveis
    def p_cmd_se_senao(self, p):
        "cmd : SE expr ENTAO cmds SENAO cmds FIM"
        self.verifica_condicao_comando(p[2], "SE")
        p[0] = ([f"if {self.monta_codigo_condicao(p[2])}:"] + indenta_linhas(p[4])
                + ["else:"] + indenta_linhas(p[6]))

    # monta um for a partir do FACA ... VEZES, sendo que a quantidade e um fator
    # para que o FACA y = x - 3 VEZES tenha apenas uma leitura possivel
    def p_cmd_faca_vezes(self, p):
        "cmd : FACA cmds fator VEZES"
        quantidade = p[3]
        violacao = regras_de_tipo.verifica_repeticao(quantidade.tipo)
        if violacao:
            trecho_quantidade = self.recorta_trecho(quantidade.inicio, quantidade.fim)
            self.registra_erro(quantidade.inicio, f"erro de tipo na quantidade de repeticoes do FACA '{trecho_quantidade}'",
                               violacao.detalhes, violacao.regra)
        p[0] = [f"for _ in range({quantidade.codigo}):"] + indenta_linhas(p[2])

    ### Expressões, da menor para a maior precedência ###
    ### OU, E, NAO, comparação, + e -, * e /, menos unário e o fator ###

    # analisa se os dois lados de uma operacao possuem tipos compativeis e monta o resultado,
    # guardando o erro quando os tipos nao combinam
    def verifica_operacao_binaria(self, p, regra, codigo):
        esquerda, operador, direita = p[1], p[2], p[3]
        tipo = regra(operador, esquerda.tipo, direita.tipo)
        if isinstance(tipo, regras_de_tipo.Violacao):
            trecho_expressao = self.recorta_trecho(esquerda.inicio, direita.fim)
            self.registra_erro(esquerda.inicio, f"erro de tipo na expressao '{trecho_expressao}'",
                               tipo.detalhes, tipo.regra)
            tipo = regras_de_tipo.ERRO
        return Expressao(tipo, codigo, esquerda.inicio, direita.fim)

    # troca o OU pelo or do Python, que e verdadeiro quando um dos lados e verdadeiro
    def p_expr_ou(self, p):
        "expr : expr OU conj"
        codigo = f"{self.monta_codigo_condicao(p[1])} or {self.monta_codigo_condicao(p[3])}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_operador_logico, codigo)

    # substitui o E pelo and do Python, que so e verdadeiro quando os dois lados sao verdadeiros
    def p_conj_e(self, p):
        "conj : conj E neg"
        codigo = f"{self.monta_codigo_condicao(p[1])} and {self.monta_codigo_condicao(p[3])}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_operador_logico, codigo)

    # muda o NAO para o not do Python, que inverte o resultado da condicao
    def p_neg_nao(self, p):
        "neg : NAO neg"
        expressao, inicio = p[2], p.lexpos(1)
        tipo = regras_de_tipo.verifica_operador_logico("NAO", expressao.tipo)
        if isinstance(tipo, regras_de_tipo.Violacao):
            trecho_expressao = self.recorta_trecho(inicio, expressao.fim)
            self.registra_erro(inicio, f"erro de tipo na expressao '{trecho_expressao}'",
                               tipo.detalhes, tipo.regra)
            tipo = regras_de_tipo.ERRO
        p[0] = Expressao(tipo, f"not {self.monta_codigo_condicao(expressao)}", inicio, expressao.fim)

    # compara duas contas uma unica vez, e por isso
    # nao permite escrever algo como 1 < x < 10
    def p_rel(self, p):
        "rel : soma op_rel soma"
        codigo = f"{p[1].codigo} {p[2]} {p[3].codigo}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_comparacao, codigo)

    # lista os seis operadores de comparacao, que sao ==, !=, <, <=, > e >=
    def p_op_rel(self, p):
        """op_rel : IGUAL
                  | DIFERENTE
                  | MENOR
                  | MENOR_IGUAL
                  | MAIOR
                  | MAIOR_IGUAL"""
        p[0] = p[1]

    # cuida da soma e da subtracao, lidas da esquerda para a direita
    # para que 10 - 3 - 2 resulte corretamente em 5
    def p_soma(self, p):
        """soma : soma MAIS termo
                | soma MENOS termo"""
        codigo = f"{p[1].codigo} {p[2]} {p[3].codigo}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_aritmetica, codigo)

    # trata a multiplicacao, que se torna o * do Python
    def p_termo_vezes(self, p):
        "termo : termo VEZES_OP unario"
        codigo = f"{p[1].codigo} * {p[3].codigo}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_aritmetica, codigo)

    # processa a divisao, que entre dois inteiros descarta as casas decimais
    # e nao permite dividir por um zero escrito diretamente no programa
    def p_termo_divide(self, p):
        "termo : termo DIVIDE unario"
        esquerda, direita = p[1], p[3]
        if direita.codigo in ("0", "0.0") and esquerda.tipo in regras_de_tipo.NUMERICOS:
            trecho_expressao = self.recorta_trecho(esquerda.inicio, direita.fim)
            self.registra_erro(esquerda.inicio, f"divisao por zero na expressao '{trecho_expressao}'",
                               ["Divisor: a constante 0"], "o divisor nao pode ser a constante zero")
            p[0] = Expressao(regras_de_tipo.ERRO, "0", esquerda.inicio, direita.fim)
            return
        if esquerda.tipo == regras_de_tipo.INTEIRO and direita.tipo == regras_de_tipo.INTEIRO:
            codigo = f"int({esquerda.codigo} / {direita.codigo})"
        else:
            codigo = f"{esquerda.codigo} / {direita.codigo}"
        p[0] = self.verifica_operacao_binaria(p, regras_de_tipo.verifica_aritmetica, codigo)

    # identifica o sinal de menos na frente de um valor, como no -x
    def p_unario_menos(self, p):
        "unario : MENOS unario"
        expressao, inicio = p[2], p.lexpos(1)
        tipo = regras_de_tipo.verifica_menos_unario(expressao.tipo)
        if isinstance(tipo, regras_de_tipo.Violacao):
            trecho_expressao = self.recorta_trecho(inicio, expressao.fim)
            self.registra_erro(inicio, f"erro de tipo na expressao '{trecho_expressao}'",
                               tipo.detalhes, tipo.regra)
            tipo = regras_de_tipo.ERRO
        p[0] = Expressao(tipo, f"-{expressao.codigo}", inicio, expressao.fim)

    # regras que apenas passam o valor de um nivel para o nivel de cima
    def p_repasse(self, p):
        """expr : conj
           conj : neg
           neg : rel
           rel : soma
           soma : termo
           termo : unario
           unario : fator"""
        p[0] = p[1]

    # captura um numero inteiro escrito diretamente no programa, como o 5
    def p_fator_inteiro(self, p):
        "fator : NUM_INTEIRO"
        p[0] = Expressao(regras_de_tipo.INTEIRO, str(p[1]), p.lexpos(1), self.calcula_fim_token(p, 1))

    # captura um numero com ponto escrito diretamente no programa, como o 2.5
    def p_fator_float(self, p):
        "fator : NUM_FLOAT"
        p[0] = Expressao(regras_de_tipo.FLOAT, str(p[1]), p.lexpos(1), self.calcula_fim_token(p, 1))

    # recebe um texto entre aspas, sendo que o repr coloca as aspas no Python
    def p_fator_texto(self, p):
        "fator : TEXTO"
        p[0] = Expressao(regras_de_tipo.STRING, repr(p[1]), p.lexpos(1), self.calcula_fim_token(p, 1))

    # busca na tabela de simbolos o tipo da variavel que aparece na expressao
    def p_fator_id(self, p):
        "fator : ID"
        simbolo = self.busca_variavel(p[1], p.lexpos(1))
        tipo = simbolo.tipo if simbolo else regras_de_tipo.ERRO
        p[0] = Expressao(tipo, p[1], p.lexpos(1), self.calcula_fim_token(p, 1))

    # mantem no Python os parenteses que envolvem uma expressao
    def p_fator_parenteses(self, p):
        "fator : ABRE_PAR expr FECHA_PAR"
        expressao = p[2]
        p[0] = Expressao(expressao.tipo, f"({expressao.codigo})", p.lexpos(1), self.calcula_fim_token(p, 3))

    # reconhece as conversoes inteiro(x), float(x) e string(x)
    def p_fator_conversao(self, p):
        "fator : TIPO ABRE_PAR expr FECHA_PAR"
        alvo, expressao, inicio, fim = p[1], p[3], p.lexpos(1), self.calcula_fim_token(p, 4)
        tipo = regras_de_tipo.verifica_conversao(alvo, expressao.tipo)
        if isinstance(tipo, regras_de_tipo.Violacao):
            self.registra_erro(inicio, f"erro de tipo na conversao '{self.recorta_trecho(inicio, fim)}'",
                               tipo.detalhes, tipo.regra)
            tipo = regras_de_tipo.ERRO
        p[0] = Expressao(tipo, f"{PYTHON_DO_TIPO[alvo]}({expressao.codigo})", inicio, fim)

    ### Erros de sintaxe ###

    # funcao chamada pelo PLY quando o programa nao segue a gramatica,
    # interrompendo a compilacao imediatamente com o erro sintatico
    def p_error(self, token):
        if token is None:
            linha = self.texto.rstrip().count("\n") + 1
            raise Diagnostico(linha, None, "erro sintatico: o arquivo terminou antes da hora, falta fechar o programa ou algum bloco com FIM")
        dica = ""
        if token.type == "ID" and self.no_cabecalho:
            dica = " (as variaveis de uma lista devem ser separadas por virgula)"
        numero_coluna = lexico.calcula_coluna(self.texto, token.lexpos)
        raise Diagnostico(token.lineno, numero_coluna,
                          f"erro sintatico: token inesperado '{token.value}'{dica}")

    ### Compila e monta o arquivo Python ###

    # analisa o programa inteiro e, quando nao encontra nenhum erro de tipo, monta o Python,
    # e caso contrario mostra todos os erros que foram guardados
    def compilar(self, nome_arquivo):
        corpo = self.parser.parse(self.texto, lexer=self.lexer)
        if self.erros:
            raise ErrosDeCompilacao(self.erros)
        return self.monta_arquivo_python(corpo, nome_arquivo)

    # escreve o arquivo Python final, que le as entradas,
    # executa os comandos e mostra as saidas no final
    def monta_arquivo_python(self, corpo, nome_arquivo):
        nomes_entrada = " ".join(simbolo.nome for simbolo in self.entradas)
        linhas = [f"# Gerado pelo compilador Provol-One a partir de {nome_arquivo}",
                  "import sys",
                  "",
                  f"if len(sys.argv) != {len(self.entradas) + 1}:",
                  f"    print('Uso: python', sys.argv[0], '{nomes_entrada}')",
                  "    sys.exit(2)",
                  ""]
        for numero_argumento, simbolo in enumerate(self.entradas, start=1):
            linhas.append(f"{simbolo.nome} = {PYTHON_DO_TIPO[simbolo.tipo]}(sys.argv[{numero_argumento}])")
        for simbolo in self.saidas + self.locais:
            linhas.append(f"{simbolo.nome} = {regras_de_tipo.VALOR_INICIAL[simbolo.tipo]}")
        linhas.append("")
        linhas += corpo
        linhas.append("")
        for simbolo in self.saidas:
            linhas.append(f"print('{simbolo.nome} =', {simbolo.nome})")
        texto_python = "\n".join(linhas)
        return f"{texto_python}\n"


# funcao usada pelo provolc.py para compilar um texto de uma unica vez
def compilar(texto, nome_arquivo="programa.pv"):
    return CompiladorProvol(texto).compilar(nome_arquivo)