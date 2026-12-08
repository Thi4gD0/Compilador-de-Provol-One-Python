from collections import namedtuple

# Código das regras de tipo, em que cada função recebe os tipos envolvidos e diz se a operação é permitida
# Quando a regra permite, a função devolve o tipo do resultado, e quando não permite, devolve uma Violacao com os detalhes e a regra quebrada


# Os três tipos da linguagem e os dois tipos internos, sendo que o logico é o resultado de uma comparação e o erro marca uma expressão que já deu problema
INTEIRO = "inteiro"
FLOAT = "float"
STRING = "string"
LOGICO = "logico"
ERRO = "erro"

# Os tipos que representam números
NUMERICOS = (INTEIRO, FLOAT)

# Valor inicial de cada tipo, usado nas variáveis de SAIDA e VARIAVEIS e também no ZERA, que por isso aceita os três tipos
VALOR_INICIAL = {INTEIRO: "0", FLOAT: "0.0", STRING: "''"}

# Formato da resposta quando uma regra é quebrada, com as linhas de detalhe e a regra violada
Violacao = namedtuple("Violacao", "detalhes regra")

# Regra usada sempre que alguém tenta usar o resultado de uma comparação fora de uma condição
REGRA_LOGICO = "o resultado de uma comparacao so pode ser usado como condicao (SE, ENQUANTO, E, OU, NAO)"


# Mostra o nome do tipo do jeito que ele aparece nas mensagens de erro
def exibe_nome_tipo(tipo):
    if tipo == LOGICO:
        return "logico (resultado de comparacao)"
    return tipo


# Regra das contas com + - * /, em que inteiro com inteiro dá inteiro, qualquer float deixa o resultado float e duas strings podem ser somadas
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


# Regra do menos na frente de um valor, que só vale para números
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


# Regra das comparações, em que números se comparam entre si e strings só podem usar == e !=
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


# Explica por que float e string não podem ser usados como condição
def explica_condicao_invalida(tipo):
    if tipo == FLOAT:
        return "float nao e aceito como condicao, pois testar igualdade com zero em ponto flutuante e impreciso; use uma comparacao, ex.: x > 0.0"
    return 'string nao e aceita como condicao; use uma comparacao, ex.: s != ""'


# Regra do E, do OU e do NAO, em que cada operando precisa ser uma comparação ou um inteiro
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


# Regra das conversões inteiro(), float() e string(), sendo que um texto não pode virar número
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


# Regra da condição do SE e do ENQUANTO, que aceita comparação ou inteiro, sendo o inteiro verdadeiro quando é diferente de zero
def verifica_condicao(tipo):
    if tipo in (LOGICO, INTEIRO, ERRO):
        return None
    return Violacao([f"Tipo encontrado: {exibe_nome_tipo(tipo)}",
                     "Esperado: comparacao ou inteiro (inteiro e verdadeiro quando diferente de 0)"],
                    explica_condicao_invalida(tipo))


# Regra da atribuição, que devolve ok, devolve promove quando o inteiro vira float ou devolve uma Violacao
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


# Regra do INC, que só soma 1 em variáveis numéricas
def verifica_inc(tipo):
    if tipo in NUMERICOS:
        return None
    return Violacao(["Esperado: inteiro ou float"],
                    "INC so pode ser aplicado a variaveis numericas")


# Regra da quantidade do FACA ... VEZES, que precisa ser um número inteiro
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
