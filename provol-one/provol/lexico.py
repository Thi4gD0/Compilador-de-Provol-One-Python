import ply.lex as lex

from .erro import Diagnostico

# dicionario com as palavras reservadas da linguagem e o token de cada uma,
# lembrando que letra maiuscula e minuscula fazem diferenca
PALAVRAS_RESERVADAS = {
    "Program": "PROGRAM", "PROGRAM": "PROGRAM",
    "ENTRADA": "ENTRADA", "SAIDA": "SAIDA", "VARIAVEIS": "VARIAVEIS",
    "FIM": "FIM",
    "ENQUANTO": "ENQUANTO", "FACA": "FACA", "VEZES": "VEZES",
    "SE": "SE", "ENTAO": "ENTAO", "SENAO": "SENAO",
    "INC": "INC", "ZERA": "ZERA",
    "E": "E", "OU": "OU", "NAO": "NAO",
    "inteiro": "TIPO", "float": "TIPO", "string": "TIPO",
}

# lista com o nome de todos os tokens, que o PLY exige para funcionar, sendo que o
# sorted(set(...)) pega os tokens do dicionario sem repetir e em ordem alfabetica
tokens = [
    "ID", "NUM_INTEIRO", "NUM_FLOAT", "TEXTO",
    "IGUAL", "DIFERENTE", "MENOR_IGUAL", "MAIOR_IGUAL", "MENOR", "MAIOR",
    "ATRIB", "MAIS", "MENOS", "VEZES_OP", "DIVIDE",
    "ABRE_PAR", "FECHA_PAR", "VIRGULA",
] + sorted(set(PALAVRAS_RESERVADAS.values()))

# operadores da linguagem e o texto de cada um, sendo que o PLY testa primeiro
# os mais compridos, como o == antes do =
t_IGUAL = r"=="
t_DIFERENTE = r"!="
t_MENOR_IGUAL = r"<="
t_MAIOR_IGUAL = r">="
t_MENOR = r"<"
t_MAIOR = r">"
t_ATRIB = r"="
t_MAIS = r"\+"
t_MENOS = r"-"
t_VEZES_OP = r"\*"
t_DIVIDE = r"/"
t_ABRE_PAR = r"\("
t_FECHA_PAR = r"\)"
t_VIRGULA = r","

# espacos e tabulacoes que o PLY simplesmente pula entre um token e outro
t_ignore = " \t\r"

# nas funcoes abaixo, o t.fim guarda onde cada token termina,
# para a mensagem de erro conseguir mostrar o trecho exato do programa


# identifica um comentario com # ate o fim da linha
# e joga ele fora, sem virar token
def t_COMENTARIO(t):
    r"\#.*"
    pass


# verifica um texto entre aspas e tira as aspas,
# deixando so o conteudo do texto
def t_TEXTO(t):
    r'"[^"\n]*"'
    t.fim = t.lexpos + len(t.value)
    t.value = t.value[1:-1]
    return t


# avalia um numero com ponto e transforma em float,
# e por isso ela precisa vir antes da funcao do inteiro
def t_NUM_FLOAT(t):
    r"\d+\.\d+"
    t.fim = t.lexpos + len(t.value)
    t.value = float(t.value)
    return t


# reconhece um numero sem ponto e transforma em inteiro
def t_NUM_INTEIRO(t):
    r"\d+"
    t.fim = t.lexpos + len(t.value)
    t.value = int(t.value)
    return t


# reconhece um nome e consulta o dicionario la de cima
# para saber se ele e uma palavra reservada ou o nome de uma variavel
def t_ID(t):
    r"[A-Za-z_][A-Za-z0-9_]*"
    t.fim = t.lexpos + len(t.value)
    t.type = PALAVRAS_RESERVADAS.get(t.value, "ID")
    return t


# conta as quebras de linha, para o compilador
# saber em qual linha do programa ele esta
def t_nova_linha(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


# descobre a coluna de uma posicao do texto,
# comecando a contar pelo numero 1
def calcula_coluna(texto, posicao):
    inicio_da_linha = texto.rfind("\n", 0, posicao) + 1
    return posicao - inicio_da_linha + 1


# chamada quando aparece um caractere que nenhuma regra reconhece
# e para o compilador na hora com a mensagem de erro lexico
def t_error(t):
    numero_coluna = calcula_coluna(t.lexer.lexdata, t.lexpos)
    if t.value[0] == '"':
        raise Diagnostico(t.lexer.lineno, numero_coluna,
                          "erro lexico: string nao fechada (faltam as aspas finais na mesma linha)")
    raise Diagnostico(t.lexer.lineno, numero_coluna, f"erro lexico: caractere ilegal '{t.value[0]}'")


# monta o analisador lexico usando todas as regras deste arquivo
def cria_lexer():
    return lex.lex()
