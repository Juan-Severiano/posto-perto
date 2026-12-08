# Dados da ANP

## Onde

- Página: `https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas`
- Arquivos por semana, dois por semana: `resumo_semanal_lpc_*.xlsx` (médias, não usamos) e `revendas_lpc_*.xlsx` (preço por posto, usamos).
- Exemplo real: `.../precos/arquivos-lpc/2026/revendas_lpc_2026_11_29-2026_12_05.xlsx` (1.825.770 bytes).
- **Os nomes não seguem um padrão**: aparecem `2026_11_29-2026_12_05`, `2026-10-04_2026-10-10`, `2026-08-30_2026-09-05` e o resumo até com `2026-08-30-2026-09-5`. Nunca monte a URL. Leia os `href` da página, filtre `revendas_lpc_` e extraia as duas datas com a regex `(\d{4})[-_](\d{1,2})[-_](\d{1,2})` (primeira ocorrência é o início, segunda o fim).
- Acesso testado em 07/12/2026: GET com User-Agent honesto (`posto-perto-pipeline/0.1 (+https://github.com/Juan-Severiano/posto-perto)`) devolve 200; GET com o UA padrão do curl também; **HEAD devolve 403**. Use só GET.

## Formato da planilha `revendas_lpc`

Uma aba (`sheet1`). Linhas 1 a 7 são título:

```
AGÊNCIA NACIONAL DO PETRÓLEO, GÁS NATURAL E BIOCOMBUSTÍVEIS - ANP
SUPERINTENDÊNCIA DE DEFESA DA CONCORRÊNCIA
SISTEMA DE LEVANTAMENTO DE PREÇOS
INTERVALO DE TEMPO: SEMANAL
PERÍODO: 29/11/2026 A 05/12/2026
COMBUSTÍVEL: TODOS
TIPO RELATÓRIO: MUNICÍPIO
```

A linha 8 é o cabeçalho. Não confie no número da linha: procure a primeira linha que tem uma célula `CNPJ`.

| Coluna | Exemplo | Observação |
|---|---|---|
| CNPJ | `198451000185` | Número sem zeros à esquerda (10 a 14 dígitos). Preencher com zeros até 14. |
| RAZÃO | `COMERCIO DE PETROLEO COLORADO LTDA` | Maiúsculas. |
| FANTASIA | `TRR COLORADO` | **Vazia ou `.` em 82 dos 145 postos do CE.** |
| ENDEREÇO | `RUA DOMINGOS CALAZANS` | Logradouro com o tipo por extenso, às vezes abreviado. |
| NÚMERO | `518` | Pode vir vazio ou `S/N`. |
| COMPLEMENTO | `LOTE 01/02/03` | Quase sempre vazio. |
| BAIRRO | `TRIANGULO` | Sem acento na maioria. |
| CEP | `63041130` | Em cidade pequena é o CEP geral da cidade (`62700000` em Itapipoca): não serve para localizar. |
| MUNICÍPIO | `JUAZEIRO DO NORTE` | Maiúsculas, sem acento. |
| ESTADO | `CEARA` | Nome por extenso sem acento, não a sigla. |
| BANDEIRA | `VIBRA` | Distribuidora, não a marca da fachada. Ver tabela abaixo. |
| PRODUTO | `GASOLINA COMUM` | Ver tabela abaixo. |
| UNIDADE DE MEDIDA | `R$ / litro` | `R$ / litro`, `R$ / 13 kg` (GLP), `R$ / m³` (GNV). |
| PREÇO DE REVENDA | `7.19` | Número com ponto. |
| DATA DA COLETA | `46357` | Serial do Excel, base 1899-12-30: `46356` = 2026-11-30. |

Células podem vir como string compartilhada (`t="s"`), número ou string inline (`t="inlineStr"`). O leitor trata os três.

## Produtos

| PRODUTO na ANP | Chave no JSON | Rótulo no app | Unidade |
|---|---|---|---|
| GASOLINA COMUM | `gasolina` | Gasolina | litro |
| GASOLINA ADITIVADA | `gasolina_aditivada` | Gasolina aditivada | litro |
| ETANOL | `etanol` | Etanol | litro |
| DIESEL S10 | `diesel_s10` | Diesel S10 | litro |
| DIESEL S500 | `diesel_s500` | Diesel S500 | litro |
| GNV | `gnv` | GNV | m³ |
| GLP | (descartado) | | 13 kg |

Produto desconhecido: o pipeline registra um aviso no relatório e descarta a linha.

## Bandeiras (CE, semana de referência)

| BANDEIRA | Exibir como | Apelidos para casar com o OSM |
|---|---|---|
| VIBRA | Petrobras | petrobras, br, vibra |
| RAIZEN | Shell | shell, raizen |
| IPIRANGA | Ipiranga | ipiranga |
| ALE | ALE | ale |
| BRANCA | Bandeira branca | (nenhum) |
| SP | SP | sp |
| outra | o texto em caixa de título | o texto normalizado |

Contagem por posto no CE: BRANCA 44, VIBRA 38, RAIZEN 32, IPIRANGA 18, SP 12, ALE 1.

## Números da semana de referência (29/11 a 05/12/2026)

- Brasil: 19.922 linhas de dados, ~7.500 CNPJs, 393 cidades, 27 UFs.
- Ceará, sem GLP: 531 linhas, 145 postos. Por cidade: Fortaleza 47, Juazeiro do Norte 15, Caucaia 14, Limoeiro do Norte 11, Iguatu 10, Icó 9, Itapipoca 9, Canindé 8, Crateús 8, Sobral 8, Quixadá 6.
- Linhas por produto no CE: gasolina 140, aditivada 125, etanol 122, diesel S10 118, diesel S500 19, GNV 7.
- Gasolina no CE: de R$ 5,74 a R$ 7,29.
- Datas de coleta espalhadas pela semana (30/11 a 04/12).

## Limites que o app precisa mostrar

- É **amostra**: Fortaleza tem centenas de postos, e 47 entram na semana. O conjunto muda de semana para semana.
- O preço tem a data da coleta e pode ter mudado.
- O endereço nem sempre localiza o posto com precisão (ver `qualidade` em `03-pipeline.md`).

## UF por extenso para sigla

ACRE AC, ALAGOAS AL, AMAPA AP, AMAZONAS AM, BAHIA BA, CEARA CE, DISTRITO FEDERAL DF, ESPIRITO SANTO ES, GOIAS GO, MARANHAO MA, MATO GROSSO MT, MATO GROSSO DO SUL MS, MINAS GERAIS MG, PARA PA, PARAIBA PB, PARANA PR, PERNAMBUCO PE, PIAUI PI, RIO DE JANEIRO RJ, RIO GRANDE DO NORTE RN, RIO GRANDE DO SUL RS, RONDONIA RO, RORAIMA RR, SANTA CATARINA SC, SAO PAULO SP, SERGIPE SE, TOCANTINS TO.

Compare sem acento e em maiúsculas.

## Atribuição

Dados públicos da ANP. O app mostra "Fonte: ANP - Levantamento de Preços de Combustíveis" com link para a página. Mapas e pinos usam dados do OpenStreetMap: "© colaboradores do OpenStreetMap" onde houver mapa da web e no "Sobre os dados".
