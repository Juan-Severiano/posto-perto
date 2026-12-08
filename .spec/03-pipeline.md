# Pipeline de dados

Python 3.11+ só com biblioteca padrão. Mora em `tools/pipeline/` (o Exact não considera `tools/` parte do app, então mexer ali não deixa o build desatualizado).

## Arquivos

```
tools/pipeline/
  run.py            # CLI: orquestra tudo
  anp.py            # acha os links na página, baixa o xlsx, lê as linhas
  xlsx.py           # leitor mínimo de xlsx (zipfile + xml.etree)
  normalize.py      # linha crua -> registro limpo; nomes, UF, produto, datas
  geocode.py        # Geocoder (Photon | Nominatim), encaixe no OSM, qualidade
  build.py          # médias, índice e shards por UF, relatório
  config.py         # UFs, URLs, UA, limites, apelidos de bandeira
  overrides.json    # correções manuais de coordenada por CNPJ
  tests/
    make_fixture.py # gera um xlsx mínimo (stdlib) para os testes
    test_xlsx.py
    test_anp_links.py
    test_normalize.py
    test_geocode.py
    test_build.py
```

## CLI

```
python3 tools/pipeline/run.py --uf CE --out out \
  [--cache-from https://juan-severiano.github.io/posto-perto/v1/] \
  [--photon http://127.0.0.1:2322] [--force]
```

- `--uf`: uma ou mais siglas (`--uf CE --uf PI`).
- `--out`: pasta de saída; é a raiz do site do Pages.
- `--cache-from`: URL da pasta `v1/` já publicada. Daí vêm `index.json` (para saber se a semana é nova), `cache/geocode.json` e `cache/cidades.json`. Sem ela, usa `out/v1/` se existir.
- `--photon`: usa o Photon local em vez de Nominatim e Overpass. Também lê `PHOTON_URL` do ambiente.
- `--force`: refaz mesmo se a semana publicada já for a mais nova.
- No GitHub Actions, escreve `mudou=true|false` em `$GITHUB_OUTPUT`.
- Código de saída: 0 ok (com ou sem mudança), 1 erro. Sem mudança não é erro.

## Passos do `run.py`

1. Baixa a página da ANP (GET, UA de `config.py`, timeout 30 s, 3 tentativas com espera 5/15/45 s).
2. Lista os `revendas_lpc_*.xlsx`, extrai (início, fim) de cada um e ordena por fim. Pega a mais nova (`atual`) e a anterior (`anterior`).
3. Lê `v1/index.json` publicado (pela `--cache-from`). Se `semana.fim` publicada == `atual.fim` e não há `--force`, escreve `mudou=false` e termina.
4. Baixa os dois xlsx; `xlsx.py` devolve linhas; `anp.py` acha o cabeçalho e devolve dicts por coluna.
5. `normalize.py` limpa e filtra pelas UFs pedidas; GLP e produto desconhecido saem.
6. Agrupa por CNPJ: um posto com `precos[chave] = {v, coleta}`. Da semana anterior pega só `ant` por CNPJ e chave.
7. `geocode.py` resolve as coordenadas de cada CNPJ (cache primeiro; ver abaixo).
8. `build.py` calcula médias e mínimos por cidade e combustível, escreve o índice, os shards, o cache e o relatório.
9. Escreve `mudou=true`.

## Normalização

- **CNPJ**: só dígitos, `zfill(14)`. É o `id` do posto.
- **Nome de exibição**: FANTASIA se tiver letra e não for só `.`; senão RAZÃO sem sufixo societário (`LTDA`, `EIRELI`, `ME`, `EPP`, `S/A`, `S A`, `SA`, `S.A.`). Depois caixa de título em pt-BR: palavras `de da do das dos e` em minúscula (exceto a primeira), siglas de até 3 letras sem vogal ficam em maiúscula (`BR`, `TRR`). Ex.: `COMERCIO DE PETROLEO COLORADO LTDA` vira `Comercio de Petroleo Colorado`.
- **Endereço**: `<ENDEREÇO>, <NÚMERO>` em caixa de título; `S/N` e vazio viram `s/n`. Bairro e cidade em caixa de título.
- **Cidade**: `id` = slug sem acento + `-` + UF minúscula (`juazeiro-do-norte-ce`); `nome` = caixa de título com os acentos conhecidos aplicados por uma tabela pequena (`ICO` vira `Icó`, `CRATEUS` vira `Crateús`, `QUIXADA` vira `Quixadá`, `CANINDE` vira `Canindé`, `SAO` vira `São`, `JOAO` vira `João`...). A tabela fica em `normalize.py` e cresce com as UFs.
- **Data da coleta**: serial do Excel para ISO (`date(1899,12,30) + timedelta(days=n)`). Se vier texto `dd/mm/aaaa`, converte também.
- **Preço**: `float`, arredondado em 3 casas. Linha com preço <= 0 ou > 20 (litro) sai e entra no relatório como suspeita.
- **Bandeira**: tabela de `02-dados-anp.md`; guarda `bandeiraAnp` (crua) e `bandeira` (exibição).

## Geocodificação

Interface:

```python
class Geocoder:
    def endereco(self, rua: str, numero: str, bairro: str, cidade: str, uf: str) -> Ponto | None
    def bairro(self, bairro: str, cidade: str, uf: str) -> Ponto | None
    def cidade(self, cidade: str, uf: str) -> Ponto | None
    def postos_osm(self, bbox: tuple[float, float, float, float]) -> list[PostoOsm]

Ponto = (lat, lon, tipo)   # tipo: "house" | "street" | "district" | "city"
PostoOsm = (lat, lon, nome, marca, osm_id)
```

Duas implementações:

- **Photon local** (`--photon`): `GET /api?q=<texto>&limit=8` para endereço, bairro e cidade. **Sem `lang=pt`**: o Photon 1.3 só aceita `default, de, en, it, fr` e recusa o resto. Postos: `GET /api?q=<nome>&osm_tag=amenity:fuel&lat=..&lon=..&limit=30` (e também `q=posto`), ver "Candidatos do OSM" abaixo. O `type` do resultado (`house`, `street`, `district`, `city`) vira `tipo`. Sem limite de taxa.
- **Pública** (padrão no Action): Nominatim `https://nominatim.openstreetmap.org/search` com busca estruturada (`street=<numero> <rua>`, `city`, `state=Ceará`, `country=Brasil`, `format=jsonv2`, `addressdetails=1`, `limit=3`), **no máximo 1 requisição por segundo**, UA de `config.py`, sem e-mail pessoal. Postos via Overpass `https://overpass-api.de/api/interpreter` com `[out:json][timeout:60];nwr["amenity"="fuel"](around:700,<lat>,<lon>);out center tags;`, uma consulta por posto.

Algoritmo por posto (só para CNPJ sem cache válido; cache válido = mesmo CNPJ e mesmo hash de `rua|numero|bairro|cidade|uf`):

1. Se o CNPJ está em `overrides.json`: usa a coordenada de lá, `qualidade = "manual"`. Fim.
2. `p = endereco(...)`. Se `p` for nulo: `p = bairro(...)`; se nulo: `p = cidade(...)`.
3. Candidatos OSM: `postos_perto(nome, p)`, buscando o nome da ANP e "posto" com viés de localização em `p`. Só entram os que estão a até 250 m de `p` se `p.tipo == "house"`, 600 m se `"street"`, 1.500 m se `"district"`. Nenhum candidato se `"city"`. **Mudança em relação ao plano original**: a busca antes era um bbox da cidade, que saturava o limite de 50 em Fortaleza (47 postos da ANP, centenas no OSM espalhadas pela cidade). A busca por nome perto do ponto achou o posto de 'Nossa Senhora Aparecida' que o bbox perdia.
4. Pontuação de cada candidato: +3 se algum apelido da bandeira aparece em `marca` ou `nome` do OSM; +1 por palavra do nome de exibição (sem palavras genéricas: posto, postos, comercio, combustivel, combustiveis, derivados, petroleo, auto, servicos, ltda) presente no nome do OSM; -0,2 por 100 m de distância (-1 a cada 500 m: a distância desempata, não veta; com -1 por 100 m, um posto de nome igual a 500 m já era rejeitado).
5. Escolhe o de maior pontuação se for >= 1; ou, se `p.tipo == "house"` e houver exatamente um candidato a até 80 m, ele. Coordenada do candidato e `qualidade = "posto_osm"`.
6. Sem candidato: coordenada de `p` e `qualidade` por tipo: `house` vira `endereco`, `street` vira `rua`, `district` vira `bairro`, `city` vira `cidade`.
7. Grava no cache: `{cnpj: {hash, lat, lon, qualidade, osm_id, fonte, em}}`.

Como o app usa a `qualidade`:

| qualidade | No mapa | Em geofence | Aviso no detalhe |
|---|---|---|---|
| `manual`, `posto_osm`, `endereco` | sim | sim | nenhum |
| `rua` | sim | sim | "Localização aproximada (pela rua)" |
| `bairro` | sim | não | "Localização aproximada (pelo bairro)" |
| `cidade` | não | não | "Localização aproximada (centro da cidade)"; distância com "~" |

**Meta de qualidade no CE**: pelo menos 70% dos postos com `posto_osm`, `endereco` ou `manual`. Se ficar abaixo, conferir os piores no relatório e completar `overrides.json`.

## Saída

```
out/
  v1/
    index.json
    uf/CE.json
    cache/geocode.json
    cache/osm-<cidade-id>.json
    relatorio.json
    relatorio.md
  index.html          # página simples: o que é, a fonte, a semana, links para os JSON
```

### `v1/index.json`

```json
{
  "versao": 1,
  "semana": { "inicio": "2026-11-29", "fim": "2026-12-05" },
  "semanaAnterior": { "inicio": "2026-11-22", "fim": "2026-11-28" },
  "geradoEm": "2026-12-07T12:03:11Z",
  "fonte": {
    "nome": "ANP - Levantamento de Preços de Combustíveis",
    "pagina": "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas",
    "arquivo": "revendas_lpc_2026_11_29-2026_12_05.xlsx"
  },
  "ufs": [
    {
      "uf": "CE",
      "arquivo": "uf/CE.json",
      "postos": 145,
      "bbox": [-7.6, -41.2, -2.8, -37.5],
      "cidades": [
        {
          "id": "fortaleza-ce",
          "nome": "Fortaleza",
          "lat": -3.7631,
          "lon": -38.5247,
          "postos": 47,
          "medias": { "gasolina": 6.884, "etanol": 4.951, "diesel_s10": 6.402 },
          "minimos": { "gasolina": 6.77, "etanol": 4.79, "diesel_s10": 6.29 },
          "contagens": { "gasolina": 46, "etanol": 40, "diesel_s10": 38 }
        }
      ]
    }
  ]
}
```

- `geradoEm` muda a cada rodada. O resto dos arquivos é igual byte a byte entre rodadas com a mesma entrada (conferido no Ceará em 07/12/2026).
- `bbox` = `[minLat, minLon, maxLat, maxLon]` dos postos da UF.
- Centro da cidade = mediana das coordenadas dos postos dela com qualidade melhor que `cidade`; se não houver, a coordenada de `cidade(...)`.
- Só entram em `medias` combustíveis com 1 preço ou mais; `contagens` diz quantos.

### `v1/uf/CE.json`

```json
{
  "versao": 1,
  "uf": "CE",
  "semana": { "inicio": "2026-11-29", "fim": "2026-12-05" },
  "postos": [
    {
      "id": "00198451000185",
      "nome": "TRR Colorado",
      "razao": "Comercio de Petroleo Colorado",
      "bandeira": "Bandeira branca",
      "bandeiraAnp": "BRANCA",
      "endereco": "Rua Domingos Calazans, 518",
      "bairro": "Triangulo",
      "cidade": "juazeiro-do-norte-ce",
      "lat": -7.2153,
      "lon": -39.3152,
      "qualidade": "posto_osm",
      "precos": {
        "gasolina": { "v": 6.79, "ant": 6.89, "coleta": "2026-12-01" },
        "etanol": { "v": 4.99, "ant": null, "coleta": "2026-12-01" }
      }
    }
  ]
}
```

- `ant` é o preço da semana anterior para o mesmo CNPJ e combustível, ou `null`.
- Postos ordenados por `cidade` e depois `id`, para diffs estáveis.
- Números com no máximo 3 casas (preço) e 5 casas (coordenada).

### `v1/relatorio.md`

Para conferência humana: semana, contagens por UF/cidade/produto, distribuição de `qualidade`, linhas descartadas com motivo, e uma tabela de 20 postos sorteados (semente = data de fim da semana) com link `https://www.openstreetmap.org/?mlat=<lat>&mlon=<lon>#map=18/<lat>/<lon>` para olhar o pino.

## Testes (`python3 -m unittest discover -s tools/pipeline/tests`)

- `test_xlsx`: lê string compartilhada, número e inlineStr; célula vazia no meio da linha (referência `r="C9"` pulando coluna) vira `""` na posição certa.
- `test_anp_links`: HTML de exemplo com os quatro formatos de nome reais; devolve as semanas em ordem e ignora `resumo_semanal`.
- `test_normalize`: CNPJ com 11 dígitos vira 14; nome com FANTASIA `.` cai para a razão sem `LTDA`; `ICO` vira `Icó`; serial 46356 vira `2026-11-30`; GLP descartado; preço 0 vira suspeito.
- `test_geocode`: com um `Geocoder` falso, encaixa no posto OSM de mesma bandeira a 120 m; ignora posto sem relação a 400 m quando o tipo é `house`; respeita `overrides.json`; usa o cache quando o hash bate e refaz quando o endereço muda.
- `test_build`: médias e mínimos certos; `ant` preenchido a partir da semana anterior; JSON segue o esquema (chaves e tipos) e é determinístico (duas rodadas, mesmo byte a byte).
- Fixture: `make_fixture.py` escreve um xlsx de verdade (estrutura OOXML mínima com `zipfile`), com 7 linhas de título, cabeçalho e ~15 linhas de 3 cidades do CE e 1 de outra UF.

## GitHub Action (`.github/workflows/anp.yml`)

```yaml
name: ANP semanal
on:
  schedule:
    - cron: "0 12 * * *"      # 09:00 em Fortaleza
  workflow_dispatch:
    inputs:
      force:
        description: "Refazer mesmo sem semana nova"
        type: boolean
        default: false
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  build:
    runs-on: ubuntu-latest
    outputs:
      mudou: ${{ steps.run.outputs.mudou }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python3 -m unittest discover -s tools/pipeline/tests
      - id: run
        run: >
          python3 tools/pipeline/run.py --uf CE --out out
          --cache-from https://juan-severiano.github.io/posto-perto/v1/
          ${{ inputs.force && '--force' || '' }}
      - if: steps.run.outputs.mudou == 'true'
        uses: actions/upload-pages-artifact@v3
        with: { path: out }
  deploy:
    needs: build
    if: needs.build.outputs.mudou == 'true'
    runs-on: ubuntu-latest
    environment: { name: github-pages, url: "${{ steps.d.outputs.page_url }}" }
    steps:
      - id: d
        uses: actions/deploy-pages@v4
```

Use as versões estáveis mais novas das actions na hora de criar. O deploy do Pages troca o site inteiro, então `out/` sempre leva o cache republicado.

## Rodar em casa (carga inicial ou plano B)

```bash
java -jar ~/geocode-measure/photon-1.3.0.jar serve -data-dir ~/geocode-measure/photon-data   # escuta em 127.0.0.1:2322
python3 tools/pipeline/run.py --uf CE --out out --photon http://127.0.0.1:2322 --force
open out/v1/relatorio.md
```

O Photon local foi importado de `ceara-bbox.osm.pbf` (só o Ceará). Para outra UF, importar o PBF dela ou usar o modo público.

Plano B, se o gov.br bloquear o runner do GitHub: rodar o comando acima em casa e publicar `out/` no Pages (branch `gh-pages` ou o mesmo artifact via `gh workflow`). Decidir com o dono antes.
