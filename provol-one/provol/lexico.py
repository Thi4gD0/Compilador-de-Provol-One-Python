
import ply.lex as lex

from .erro import Diagnostico

# Código do analisador léxico, que transforma o texto do programa em tokens com a ajuda do ply.lex

# Dicionário com as palavras reservadas da linguagem e o tipo de token de cada uma, diferenciando letras maiúsculas e minúsculas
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

# Lista com o nome de todos os tipos de token, que o PLY exige para funcionar
tokens = [
    "ID", "NUM_INTEIRO", "NUM_FLOAT", "TEXTO",
    "IGUAL", "DIFERENTE", "MENOR_IGUAL", "MAIOR_IGUAL", "MENOR", "MAIOR",
    "ATRIB", "MAIS", "MENOS", "VEZES_OP", "DIVIDE",
    "ABRE_PAR", "FECHA_PAR", "VIRGULA",
] + sorted(set(PALAVRAS_RESERVADAS.values()))

# Operadores da linguagem com o texto de cada um, sendo que o PLY testa primeiro os mais longos, como o == antes do =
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

# Espaços e tabulações que são simplesmente ignorados entre um token e outro
t_ignore = " \t\r"

# Nas funções abaixo, o t.fim guarda onde cada token termina, para as mensagens de erro mostrarem o trecho exato


# Comentário com # até o fim da linha, que é descartado logo na leitura
def t_COMENTARIO(t):
    r"\#.*"
    pass


# Texto entre aspas, que vira uma string já sem as aspas
def t_TEXTO(t):
    r'"[^"\n]*"'
    t.fim = t.lexpos + len(t.value)
    t.value = t.value[1:-1]
    return t


# Número com ponto, que vira float e por isso precisa vir antes da regra do inteiro
def t_NUM_FLOAT(t):
    r"\d+\.\d+"
    t.fim = t.lexpos + len(t.value)
    t.value = float(t.value)
    return t


# Número sem ponto, que vira um valor inteiro
def t_NUM_INTEIRO(t):
    r"\d+"
    t.fim = t.lexpos + len(t.value)
    t.value = int(t.value)
    return t


# Nome de variável ou palavra reservada, separados consultando o dicionário lá de cima
def t_ID(t):
    r"[A-Za-z_][A-Za-z0-9_]*"
    t.fim = t.lexpos + len(t.value)
    t.type = PALAVRAS_RESERVADAS.get(t.value, "ID")
    return t


# Quebra de linha, que serve apenas para contar em qual linha do programa estamos
def t_nova_linha(t):
    r"\n+"
    t.lexer.lineno += len(t.value)


# Calcula a coluna de uma posição do texto, começando a contar pelo número 1
def calcula_coluna(texto, posicao):
    inicio_da_linha = texto.rfind("\n", 0, posicao) + 1
    return posicao - inicio_da_linha + 1


# Chamado quando aparece um caractere que nenhuma regra reconhece, gerando a mensagem de erro léxico
def t_error(t):
    numero_coluna = calcula_coluna(t.lexer.lexdata, t.lexpos)
    if t.value[0] == '"':
        raise Diagnostico(t.lexer.lineno, numero_coluna,
                          "erro lexico: string nao fechada (faltam as aspas finais na mesma linha)")
    raise Diagnostico(t.lexer.lineno, numero_coluna, f"erro lexico: caractere ilegal '{t.value[0]}'")


# Cria o analisador léxico a partir de todas as regras deste arquivo
def cria_lexer():
    return lex.lex()
