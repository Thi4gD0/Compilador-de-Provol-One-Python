# Compilador Provol-One INF1022

Thiago Duarte Oliveira, matrícula 2420047.
Eduardo Carvalho, matrícula 2410550.

Compilador da linguagem Provol-One com checagem de tipos (inteiro, float e string), feito com PLY (Lex/Yacc para Python). Os programas aceitos são traduzidos para Python. O relatório completo, com a gramática, as regras de tipo e os testes, está em `RELATORIO.md`.

## Instalação

É preciso ter o Python 3.8 ou mais novo e a biblioteca PLY. Os comandos desta página são rodados de dentro da pasta `provol-one`.

```
pip install -r requirements.txt
```

## Uso

```
python provolc.py programa.pv                  # gera programa.py
python provolc.py programa.pv -o saida.py      # escolhe o nome da saida
python provolc.py programa.pv --executar 3 4   # gera e executa com ENTRADA = 3, 4
python programa.py 3 4                         # executa o Python gerado
```

Os valores de ENTRADA são passados na linha de comando, na ordem em que foram declarados. Se a quantidade de valores estiver errada, o programa gerado mostra como ele deve ser usado e termina. No final, ele mostra cada variável de SAIDA.

Se o programa tiver erro léxico, sintático ou de tipo, o compilador mostra as mensagens, não gera o `.py` e termina com código de saída 1.

## Exemplo

```
ENTRADA inteiro n float taxa
SAIDA float total
total = 100
FACA
  total = total * (1.0 + taxa)
n VEZES
FIM
```

```
$ python provolc.py juros.pv --executar 2 0.1
Compilado sem erros: juros.py
total = 121.00000000000003
```

## Testes

```
python run_tests.py
```

O script roda os 38 testes e mostra `[OK]` ou `[FALHOU]` para cada um. Quando um teste falha, ele mostra o que era esperado e o que saiu.

## Arquivos

```
provolc.py              linha de comando do compilador
provol/lexico.py        analisador lexico (ply.lex), equivale ao arquivo .l
provol/compilador.py    gramatica, parser LALR(1) (ply.yacc), tabela de simbolos,
                        checagem de tipos e geracao de Python, equivale ao arquivo .y
provol/tipo.py          todas as regras de tipo e conversao
provol/erro.py          formato das mensagens de erro
run_tests.py            roda todos os testes
teste/acertos/          programas validos (.pv), entradas (.entrada) e saidas esperadas
teste/falhas/           programas invalidos (.pv) e mensagens de erro esperadas (.erro.txt)
RELATORIO.md / .pdf     relatorio
```