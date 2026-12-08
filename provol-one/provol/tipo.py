from collections import namedtuple

# os tres tipos da linguagem e os dois tipos internos, sendo que o logico e o resultado
# de uma comparacao e o erro marca uma expressao que ja deu problema
INTEIRO = "inteiro"
FLOAT = "float"
STRING = "string"
LOGICO = "logico"
ERRO = "erro"

# tipos que representam numeros
NUMERICOS = (INTEIRO, FLOAT)

# valor inicial de cada tipo, usado nas variaveis de SAIDA e VARIAVEIS
# e tambem no ZERA, que por isso aceita os tres tipos
VALOR_INICIAL = {INTEIRO: "0", FLOAT: "0.0", STRING: "''"}

# formato da resposta quando uma regra e quebrada, com os detalhes e a regra violada
Violacao = namedtuple("Violacao", "detalhes regra")

# texto da regra usada sempre que alguem tenta usar uma comparacao fora de uma condicao
REGRA_LOGICO = "o resultado de uma comparacao so pode ser usado como condicao (SE, ENQUANTO, E, OU, NAO)"


# devolve o nome do tipo do jeito que aparece na mensagem de erro,
# explicando o logico, ja que o programador nao conhece esse tipo
def exibe_nome_tipo(tipo):
    if tipo == LOGICO:
        return "logico (resultado de comparacao)"
    return tipo


# confere as contas com + - * /, em que inteiro com inteiro da inteiro, 
# qualquer float deixa o resultado float e duas strings podem ser somadas
def verifica_aritmetica(operador, esquerda, direita):
    if ERRO in (esquerda, direita):
        return ERRO
    if esquerda in NUMERICOS and direita in NUMERICOS:
        if esquerda == INTEIRO and direita == INTEIRO:
            return INTEIRO
        return FLOAT
    if operador == "+" and esquerda == STRING and direita == STRING:
        return STRING

    encontrados = f"Operador '{operador}': operando esquerdo {exibe_nome_tipo(esquerda)}, operando direito {exibe_nome_tipo(direita)}"
    if LOGICO in (esquerda, direita):
        return Violacao([encontrados, "Esperado: operandos numericos (inteiro ou float)"],
                        REGRA_LOGICO)
    if operador == "+":
        numero = direita if esquerda == STRING else esquerda
        return Violacao([encontrados, "Esperado: dois numeros (inteiro ou float) ou duas strings"],
                        f"nao ha conversao implicita entre string e {numero}; use string(...) para concatenar um numero")
    return Violacao([encontrados, "Esperado: operandos numericos (inteiro ou float)"],
                    f"o operador '{operador}' nao e definido para string")


# analisa o menos na frente de um valor,
# que so pode ser usado em numeros
def verifica_menos_unario(tipo):
    if tipo == ERRO:
        return ERRO
    if tipo in NUMERICOS:
        return tipo
    if tipo == LOGICO:
        regra = REGRA_LOGICO
    else:
        regra = "o menos unario nao e definido para string"
    return Violacao([f"Operando: {exibe_nome_tipo(tipo)}", "Esperado: inteiro ou float"], regra)


# valida as comparacoes, em que os numeros
# se comparam entre si e as strings so podem usar == e !=
def verifica_comparacao(operador, esquerda, direita):
    if ERRO in (esquerda, direita):
        return ERRO
    encontrados = f"Operador '{operador}': operando esquerdo {exibe_nome_tipo(esquerda)}, operando direito {exibe_nome_tipo(direita)}"
    if LOGICO in (esquerda, direita):
        return Violacao([encontrados, "Esperado: dois numeros ou duas strings"], REGRA_LOGICO)
    if esquerda in NUMERICOS and direita in NUMERICOS:
        return LOGICO
    if esquerda == STRING and direita == STRING:
        if operador in ("==", "!="):
            return LOGICO
        return Violacao([encontrados, "Esperado: '==' ou '!=' para strings"],
                        "strings so podem ser comparadas por igualdade (== e !=)")
    numero = direita if esquerda == STRING else esquerda
    return Violacao([encontrados, "Esperado: dois numeros ou duas strings"],
                    f"nao e possivel comparar string com {numero}")


# realiza a devolucao do motivo de float e string
# nao poderem ser usados como condicao
def explica_condicao_invalida(tipo):
    if tipo == FLOAT:
        return "float nao e aceito como condicao, pois testar igualdade com zero em ponto flutuante e impreciso; use uma comparacao, ex.: x > 0.0"
    return 'string nao e aceita como condicao; use uma comparacao, ex.: s != ""'


# verifica o E, o OU e o NAO, em que cada
# operando precisa ser uma comparacao ou um inteiro
def verifica_operador_logico(operador, *operandos):
    if ERRO in operandos:
        return ERRO
    for posicao_operando, tipo in enumerate(operandos):
        if tipo not in (LOGICO, INTEIRO):
            if len(operandos) == 1:
                qual = "operando"
            elif posicao_operando == 0:
                qual = "operando esquerdo"
            else:
                qual = "operando direito"
            return Violacao([f"Operador '{operador}': {qual} {exibe_nome_tipo(tipo)}",
                             "Esperado: condicao (comparacao ou inteiro)"],
                            explica_condicao_invalida(tipo))
    return LOGICO


# funcao que confere a conversao de inteiro(), float() e string(),
# sendo que um texto nao pode virar numero
def verifica_conversao(alvo, tipo):
    if tipo == ERRO:
        return ERRO
    if tipo == LOGICO:
        return Violacao([f"Argumento: {exibe_nome_tipo(tipo)}", "Esperado: inteiro, float ou string"],
                        REGRA_LOGICO)
    if alvo in NUMERICOS and tipo == STRING:
        return Violacao([f"Argumento: {exibe_nome_tipo(tipo)}", "Esperado: inteiro ou float"],
                        f"conversao de string para {alvo} nao permitida, pois o texto pode nao representar um numero")
    return alvo


# analisa a condicao do SE e do ENQUANTO, que aceita
# comparacao ou inteiro, sendo o inteiro verdadeiro quando e diferente de zero
def verifica_condicao(tipo):
    if tipo in (LOGICO, INTEIRO, ERRO):
        return None
    return Violacao([f"Tipo encontrado: {exibe_nome_tipo(tipo)}",
                     "Esperado: comparacao ou inteiro (inteiro e verdadeiro quando diferente de 0)"],
                    explica_condicao_invalida(tipo))


# faz um check se a expressao pode ser guardada na variavel
# e devolve ok, promove quando o inteiro vira float, ou uma Violacao quando nao pode
def verifica_atribuicao(destino, origem):
    if origem == ERRO or destino == origem:
        return "ok"
    if destino == FLOAT and origem == INTEIRO:
        return "promove"
    if origem == LOGICO:
        return Violacao([], REGRA_LOGICO)
    if destino == INTEIRO and origem == FLOAT:
        return Violacao([], "atribuicao de float para inteiro nao permitida, pois perderia a parte decimal; use inteiro(...) para truncar de forma explicita")
    if destino == STRING:
        return Violacao([], f"atribuicao de {origem} para string nao permitida; use string(...) para converter")
    return Violacao([], f"atribuicao de {origem} para {destino} nao permitida")


# funcao verifica_inc que confere o INC, que so pode somar 1 em variaveis numericas
def verifica_inc(tipo):
    if tipo in NUMERICOS:
        return None
    return Violacao(["Esperado: inteiro ou float"],
                    "INC so pode ser aplicado a variaveis numericas")


# faz a contagem da quantidade do FACA ... VEZES,
# que precisa ser um numero inteiro
def verifica_repeticao(tipo):
    if tipo in (INTEIRO, ERRO):
        return None
    if tipo == FLOAT:
        regra = "a quantidade de repeticoes deve ser inteira; use inteiro(...) para truncar de forma explicita"
    elif tipo == LOGICO:
        regra = REGRA_LOGICO
    else:
        regra = "a quantidade de repeticoes deve ser inteira, nao string"
    return Violacao([f"Tipo encontrado: {exibe_nome_tipo(tipo)}", "Esperado: inteiro"], regra)
