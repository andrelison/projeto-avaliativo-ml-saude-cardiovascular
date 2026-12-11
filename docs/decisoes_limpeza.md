# Decisões de limpeza

Registro das decisões tomadas na pipeline de limpeza da base *Heart Disease Health Indicators* (cópia didática do BRFSS 2015). Todos os números abaixo vêm de `logs/pipeline.log` (execução de `python main.py`), salvo quando indicado como "verificação adicional".

**Visão geral do volume**

| Etapa | Linhas | Colunas |
|---|---|---|
| CSV bruto | 254.880 | 23 |
| Após remover duplicatas exatas | 253.680 | 23 |
| Após remover o ID | 253.680 | 22 |
| Treino (80%) | 202.944 | 22 |
| Teste (20%) | 50.736 | 22 |

Ordem aplicada: duplicatas → códigos inválidos para NaN → remoção do ID → divisão treino/teste → imputação (`fit` no treino) → padronização de tipos → exportação e conferência. A divisão acontece **antes** de qualquer estatística de imputação, para evitar vazamento de dados (*data leakage*).

---

## 1. Duplicatas exatas × respostas iguais com IDs diferentes

- **Problema / afetado:** 1.200 linhas repetidas por completo (mesmo `id_registro_didatico` e mesmos valores em todas as colunas), no CSV inteiro. Cada ID repetido aparece exatamente duas vezes.
- **Ação:** remover as linhas 100% idênticas com `drop_duplicates()`, mantendo a primeira ocorrência. As linhas com respostas iguais mas IDs diferentes **foram mantidas**.
- **Justificativa:** a cópia didática foi criada com ruído controlado, e as duplicatas exatas são ruído inserido (o ID é único por registro). Já respostas iguais com IDs diferentes são esperadas no BRFSS, porque a base é composta por variáveis categóricas com poucos valores, e vários respondentes diferentes podem ter o mesmo perfil. Removê-las distorceria a distribuição da população.
- **Impacto:** 254.880 → 253.680 linhas (−1.200; −0,47%). Os 253.680 IDs únicos cobrem exatamente o intervalo de 1 a 253.680 e o total coincide com o do CSV original documentado em `Anotacoes_Saude_Cardiovascular.docx`. Verificação adicional: ignorando o ID, havia 24.006 linhas repetidas no bruto e 22.806 após a remoção das duplicatas exatas; essas 22.806 foram mantidas.
- **Alternativa considerada:** remover todas as linhas repetidas ignorando o ID. Descartada por eliminar respostas legítimas (cerca de 22,8 mil registros) e enviesar a análise.

## 2. Remoção de `id_registro_didatico`

- **Problema / afetado:** coluna de identificação artificial, sem significado clínico, que não identifica pessoa real (conforme o `.docx`).
- **Ação:** usar o ID apenas para a checagem de duplicatas e removê-lo logo depois; as saídas finais ficam com 22 colunas.
- **Justificativa:** um identificador único não tem poder explicativo e, se mantido como atributo, poderia induzir um modelo futuro a aprender a ordem dos registros. Ele também não deve ser exposto como atributo da pessoa.
- **Impacto:** 23 → 22 colunas, em treino e teste. O CSV bruto mantém o ID, então a rastreabilidade é preservada.
- **Alternativa considerada:** manter o ID nas saídas para rastreabilidade. Descartada pelos riscos acima; a entrada original continua disponível.

## 3. `HighBP == 9`

- **Problema / afetado:** `HighBP` deveria ser 0/1; apareceu o código 9.
- **Ação:** converter para NaN e imputar depois pela moda do treino.
- **Justificativa:** 9 não pertence ao domínio documentado (0 = não; 1 = sim). Em levantamentos como o BRFSS, 9 costuma indicar "não sabe/recusou", ou seja, informação ausente, e não um valor real.
- **Impacto:** 650 valores convertidos (após a remoção das duplicatas). No treino ficaram 529 ausentes e no teste 121. A moda aprendida no treino é 0.
- **Alternativa considerada:** excluir as linhas. Descartada: cada linha tem outros 21 campos válidos e a exclusão perderia informação do alvo.

## 4. `Age == 99`

- **Problema / afetado:** `Age` é categoria de 1 a 13 (não é idade em anos); apareceu o código 99.
- **Ação:** converter para NaN e imputar pela moda do treino.
- **Justificativa:** 99 está fora do domínio documentado. Por ser variável ordinal, a moda mantém um código válido, enquanto uma média ou mediana poderia gerar um valor sem sentido.
- **Impacto:** 400 valores convertidos. No treino ficaram 327 ausentes e no teste 73. A moda aprendida no treino é 9.
- **Alternativa considerada:** excluir as linhas, ou imputar pela mediana. Descartadas pelos mesmos motivos da seção 3 e pela natureza categórica da variável.

## 5. `BMI < 0` e `BMI > 100`

- **Problema / afetado:** `BMI` não tem faixa definida no `.docx` ("valor numérico, não diagnóstico"), mas o bruto trazia valores impossíveis: negativos (mínimo −5) e extremos de até 160.
- **Ação:** converter para NaN apenas `BMI < 0` e `BMI > 100`; valores de 0 a 100 foram preservados. Os ausentes foram imputados pela mediana do treino.
- **Justificativa:** BMI negativo é impossível. Na base original do BRFSS 2015 há extremos legítimos até 98, e o enunciado orienta a não tratar valores extremos automaticamente como erro; por isso o teto foi fixado em 100, e o BMI final vai de 12 a 98, coerente com a base original. Verificação adicional: o menor BMI acima de 100 no bruto é 120, então qualquer teto entre 98 e 119 produz o mesmo resultado.
- **Impacto:** 200 valores com `BMI < 0` e 500 com `BMI > 100` (700 no total) viraram NaN. Somados aos 5.000 ausentes originais (após a remoção das duplicatas), o BMI ficou com 5.700 ausentes: 4.531 no treino e 1.169 no teste. A mediana aprendida no treino é 27.
- **Alternativa considerada:** teto em 70. Atingiria 1.071 valores (após a remoção das duplicatas), ou seja, 571 a mais que o teto de 100, e apagaria extremos plausíveis. Também foi considerado excluir as linhas, descartado como nas seções anteriores.

## 6. Divisão 80/20 estratificada

- **Problema / afetado:** preparar treino e teste para avaliação futura sem vazamento.
- **Ação:** `train_test_split` com `test_size=0.2`, `random_state=42` e `stratify=HeartDiseaseorAttack`, feito depois da remoção das duplicatas e do ID, e antes da imputação.
- **Justificativa:** o alvo é desbalanceado (cerca de 9,4% com valor 1); estratificar mantém a mesma proporção nos dois conjuntos. A semente fixa garante a reprodutibilidade. Dividir antes da imputação impede que o teste influencie as estatísticas aprendidas.
- **Impacto:** treino = 202.944 e teste = 50.736 linhas (teste = 20,00%). A proporção do alvo é 0,0942 no treino e 0,0942 no teste.
- **Alternativa considerada:** divisão aleatória simples, descartada por não garantir a proporção do alvo. Também foi descartado dividir depois de imputar, por causar vazamento.

## 7. Imputação com `fit` só no treino

- **Problema / afetado:** ausentes em `BMI`, `MentHlth` e `PhysHlth` (originais) e em `HighBP`, `Age` e `BMI` (criados pela conversão em NaN).
- **Ação:** `LimpadorDados.fit` calcula as estatísticas apenas no treino; `transform` as aplica ao treino e ao teste. Mediana para `BMI`, `MentHlth` e `PhysHlth`; moda para `HighBP` e `Age`.
- **Justificativa:** `BMI`, `MentHlth` e `PhysHlth` são numéricas e assimétricas, e a mediana é robusta a extremos. `HighBP` e `Age` são categóricas/ordinais, para as quais a moda mantém um código válido. Aprender só no treino evita *data leakage*.
- **Impacto:** valores aprendidos no treino: `BMI` = 27, `MentHlth` = 0, `PhysHlth` = 0, `HighBP` = 0, `Age` = 9. Ausentes no treino antes da imputação: `HighBP` 529, `BMI` 4.531, `MentHlth` 638, `PhysHlth` 1.742 e `Age` 327. No teste: 121, 1.169, 162, 458 e 73. Depois da imputação, os dois conjuntos têm zero ausentes. Ao imputar `MentHlth` e `PhysHlth` com 0 (a mediana), as distribuições, concentradas no zero, ficam levemente mais concentradas.
- **Alternativa considerada:** excluir linhas com ausentes (cerca de 9.630 linhas, 3,8% da base, tinham algum ausente ou inválido, número obtido em verificação adicional) ou imputar pela média. A exclusão reduziria a base e poderia enviesá-la; a média é sensível aos extremos.

## 8. Padronização de tipos para `int64`

- **Problema / afetado:** a leitura trouxe 21 colunas como `float64` (por causa dos NaN), embora representem códigos inteiros.
- **Ação:** depois da imputação, converter para `int64` as colunas cujos valores são todos inteiros; qualquer falha é registrada como aviso no log.
- **Justificativa:** variáveis binárias, ordinais e contagens de dias são inteiras, e o tipo `int64` evita `1.0`/`0.0` nos arquivos exportados, preservando os códigos originais.
- **Impacto:** todas as 22 colunas (incluindo `BMI`, que só tinha valores inteiros) foram convertidas, em treino e teste, sem avisos nem falhas no log.
- **Alternativa considerada:** manter `float64`, o que deixaria os CSVs com códigos como `1.0`, menos legíveis. Para `BMI`, só se mantém `float64` caso apareçam valores fracionários.

---

## Conferência final (log)

- Treino: 202.944 × 22; teste: 50.736 × 22; zero nulos nos dois; `HeartDiseaseorAttack` preservada.
- Proporção do teste: 0,2000; alvo = 1 em 0,0942 no treino e 0,0942 no teste.
- CSV bruto preservado: o hash SHA-256 antes e depois da execução é idêntico.
- Reprodutibilidade: duas execuções seguidas geraram `treino_limpo.csv` e `teste_limpo.csv` com hashes idênticos.

## Observações e limitações

- Os gráficos de `saidas/` são gerados sobre os dados **brutos** (antes da limpeza), para evidenciar os problemas encontrados.
- A base é autorrelatada e codificada; `Sex` não descreve toda a diversidade de gênero e `HeartDiseaseorAttack` não indica ocorrência futura nem serve para decisões clínicas.
- A imputação por mediana/moda é simples. Técnicas como o KNN ou a imputação múltipla poderiam capturar melhor as relações entre variáveis.
