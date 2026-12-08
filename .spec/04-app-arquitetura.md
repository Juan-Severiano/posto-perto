# Arquitetura do app

## Arquivos

```
posto-perto/
  app.json
  app.forma               # só os ícones próprios (sem cores de marca)
  app.contract            # view: rotas, estado, telas
  app.contract.d.ts       # gerado: bun exact.mjs contract types app.contract -o app.contract.d.ts
  app.ts                  # data module: lê o JSON, distância, vigia, arquivos
  lib/                    # módulos puros importados pelo app.ts (testáveis com bun test)
    dados.ts              # tipos do JSON, validação, cache
    geo.ts                # haversine, bbox, formatação de distância
    vigia.ts              # regras dos alertas (funções puras)
    texto.ts              # preço, datas, nomes de combustível, textos de notificação
  app.test.contract       # testes de UI
  app.test.ts             # bun test do app.ts e de lib/
  server/fixtures.ts      # servidor estático de fixtures para os testes
  server/fixtures/        # semana1/ e semana2/ com v1/index.json e v1/uf/CE.json
  strings/pt-BR.json      # textos de permissão e canal
  icons/bomba.svg         # template (Material Symbols "local_gas_station", Apache-2.0)
  icons/mapa.svg          # template (Material Symbols "map", Apache-2.0)
  assets/icon-1024.png    # ícone do app
  tools/pipeline/         # ver 03-pipeline.md
  .github/workflows/anp.yml
  .spec/
```

## `app.json`

```json
{
  "$schema": ".exact/checkout/scripts/app.schema.json",
  "name": "Posto Perto",
  "short_name": "Posto Perto",
  "app": { "id": "com.juansev.postoperto", "name": "Posto Perto" },
  "orientation": "portrait",
  "strings": { "base": "pt-BR" },
  "env": ["DATA_BASE_URL"],
  "commands": { "server": ["bun", "server/fixtures.ts"] },
  "server": { "database": false },
  "packages": {
    "@exact/maps": {
      "web": {
        "tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "attribution": "© colaboradores do OpenStreetMap",
        "maxZoom": 19
      },
      "android": { "apiKey": { "env": "EXACT_GOOGLE_MAPS_API_KEY" } }
    }
  },
  "host": {
    "ios": { "minimumOS": "17.0", "deviceFamily": ["iphone"] },
    "android": {
      "notificationChannels": [
        { "id": "precos", "name": "channel.precos", "importance": "default" }
      ]
    }
  },
  "icons": [{ "src": "assets/icon-1024.png", "purpose": "any maskable" }]
}
```

- **[conferir]** o caminho do `$schema` que o `exact new` gera; use o dele.
- `DATA_BASE_URL`: público, sem segredo. Em teste aponta para o servidor de fixtures; para uso real, `https://juan-severiano.github.io/posto-perto`. **[conferir]** em P2 como o `test`/`verify` descobrem o endereço quando `.env` define outro valor (ver "Onde o servidor mora" na receita `rest-backend`). Plano: não ter `.env` versionado; para rodar com dado real, `DATA_BASE_URL=https://... bun exact.mjs ios --run`.
- `EXACT_GOOGLE_MAPS_API_KEY`: só no ambiente de quem builda o Android de release. Nunca em arquivo.
- **[conferir]** se o canal `precos` é usado por `showNotification` sem opção extra; se houver opção de canal, usá-la.

Pacotes: `bun exact.mjs add geolocation`, `add notifications`, `add background`, `add geofencing`, `add maps` **[conferir]** os nomes aceitos pelo `add`.

## `app.forma`

Só ícones (D7):

```
icon.bomba = icon(sf "fuelpump", svg "icons/bomba.svg")
icon.mapa = icon(sf "map", svg "icons/mapa.svg")
```

Uso: `image "symbol:icon.bomba"`. Os outros ícones são papéis prontos: `symbol:notifications`, `symbol:star` / `symbol:star-fill`, `symbol:share`, `symbol:location`, `symbol:location-off`, `symbol:sort`, `symbol:search`, `symbol:forward-chevron`, `symbol:info`, `symbol:alert`, `symbol:lock`, `symbol:checkmark`.

## Grants (`app.ts`)

```ts
const BUILT = import.meta.env.DATA_BASE_URL ?? '';
export const DATA = BUILT.trim() || 'http://127.0.0.1:8787';
export const grants = [
  `net.fetch ${DATA}`,
  'fs.read app:/data', 'fs.write app:/data',
  'fs.read app:/cache', 'fs.write app:/cache',
  'device.geolocation locationPurpose',
  'device.geolocation-background purpose.backgroundLocationPurpose',
  'device.notifications',
  'device.periodic-background-sync',
].join('\n');
```

`strings/pt-BR.json`:

```json
{
  "locationPurpose": "Para mostrar os postos mais baratos perto de você. A localização não sai do aparelho.",
  "purpose.backgroundLocationPurpose": "Para avisar quando você passar perto de um posto barato, mesmo com o app fechado. A localização não sai do aparelho.",
  "channel.precos": "Preços perto de você"
}
```

## Rotas

```
routes nav
  tab perto "/"
    posto "/posto/:id"
    cidades "/cidades"           # folha (navigationPresentation="modal")
  tab mapa "/mapa"
    postoMapa "/mapa/posto/:id"
  tab alertas "/alertas"
    postoAlertas "/alertas/posto/:id"
```

A notificação usa `navigate="/posto/<cnpj>"`, que abre na aba Perto. A boas-vindas não é rota: é o conteúdo da raiz enquanto `boasVindas == false` (receita `first-launch`).

## Estado raiz (`component App`)

Preferências (`persist`, valores pequenos):

```
state boasVindas = false persist
state combustivel = "gasolina" persist      // gasolina | gasolina_aditivada | etanol | diesel_s10 | diesel_s500 | gnv
state ordem = "preco" persist               // preco | distancia
state raioKm = 10 persist                   // 2 | 5 | 10 | 20 | 50
state economiaMin = 0.1 persist             // 0.05 | 0.1 | 0.2 | 0.3
state alertaSemana = false persist
state alertaFavoritos = false persist
state alertaPerto = false persist
state favoritos = [] persist                // CNPJs (string[])
state lat = 0 persist
state lon = 0 persist
state temLocal = false persist
state origemLocal = "" persist              // "gps" | "<cidade-id>"
```

Transitórios:

```
state selecionadoMapa = ""
state zoomMapa = 13
state cidadeBusca = ""
state mira = ""                             // linha do menu de toque longo
```

Recursos e mutações:

```
resource local = geolocationStatus() as shape GeolocationStatus else empty()
resource avisosStatus = notificationStatus() as shape NotificationStatus else empty()
resource fundo = backgroundSyncStatus() as shape BackgroundSyncStatus else empty()
resource cerca = geofencingStatus() as shape GeofencingStatus else empty()
resource cidades = loadCities() as shape Cidade[] else empty()
resource perto = loadNearby(lat, lon, combustivel, raioKm, ordem, favoritos) as shape Perto else empty() when temLocal
resource historico = loadAlertLog() as shape Aviso[] else empty()

mutation localizado as shape GeolocationPosition then chegouPosicao
mutation vigiado as shape Vigia refreshes historico then avisarVigia
mutation cercado as shape Vigia refreshes historico then avisarCerca
mutation cercasSync as shape Resposta
mutation permissaoAviso as shape NotificationStatus      // requestNotificationPermission
```

O detalhe é um componente filho (`PostoDetalhe`) com seu próprio `resource detalhe = loadStation(id, lat, lon, combustivel) when id != ""`, para cada instância cuidar do seu pedido.

## Shapes (do `app.ts` para o Contract)

```
shape Cidade
  id: string
  nome: string
  uf: string
  lat: number
  lon: number
  postos: number

shape Posto
  id: string
  nome: string
  bandeira: string
  cidadeNome: string
  lat: number
  lon: number
  qualidade: string
  noMapa: bool
  distanciaKm: number
  distanciaTexto: string        // "850 m", "2,3 km", "~12 km"
  preco: number
  precoTexto: string            // "R$ 6,59"
  variacao: number              // preco - ant; 0 se não há ant
  variacaoTexto: string         // "caiu R$ 0,10", "subiu R$ 0,05", ""
  abaixoMedia: number           // media - preco (positivo = mais barato)
  abaixoMediaTexto: string      // "R$ 0,31 abaixo da média", "na média", "R$ 0,12 acima da média"
  maisBarato: bool
  favorito: bool
  acessivel: string             // rótulo completo para leitor de tela

shape Perto
  dono: string                  // `${lat},${lon},${combustivel},${raioKm},${ordem}` (receita fetch-loading-error)
  estado: string                // "ok" | "vazio" | "fora"
  semanaTexto: string           // "29/11 a 05/12"
  cidadeNome: string            // cidade mais próxima da localização
  offline: bool
  postos: Posto[]
  maisBarato: option<Posto>     // [conferir] option de shape em shape; se não der, campo `temMaisBarato: bool` + Posto vazio
  maisProximoTexto: string      // "O mais próximo fica em Sobral, a 34 km."
  proximoRaio: number           // próximo raio que tem posto, 0 se nenhum

shape PrecoLinha
  chave: string
  rotulo: string
  precoTexto: string
  variacaoTexto: string
  unidade: string

shape Detalhe
  posto: Posto
  precos: PrecoLinha[]
  mediaTexto: string            // "Média em Sobral: R$ 6,90"
  enderecoCompleto: string
  avisoLocal: string            // "" ou o texto da tabela de qualidade
  coletaTexto: string           // "Coletado pela ANP em 01/12/2026"
  cnpjTexto: string             // "00.198.451/0001-85"
  rotaUrl: string
  compartilharTexto: string

shape Vigia
  mostrar: bool
  titulo: string
  corpo: string
  tag: string
  rota: string

shape Aviso
  id: string
  titulo: string
  corpo: string
  rota: string
  quandoMs: number

shape Resposta
  ok: bool
  erro: string
```

## Fontes do `app.ts`

Todas validam o JSON recebido antes de usar (receita `fetch-loading-error`): forma errada lança erro e o recurso mantém a resposta anterior.

| Fonte | Argumentos | Faz | Devolve |
|---|---|---|---|
| `loadCities` | - | índice (cache ou rede) | `Cidade[]` em ordem alfabética |
| `loadNearby` | lat, lon, comb, raioKm, ordem, favoritos | índice; UFs cujo `bbox` + raio contém o ponto; shard de cada; filtra por preço do comb e distância; ordena (`preco`: preço, depois distância; `distancia`: distância, depois preço); marca `maisBarato` e `favorito` | `Perto` |
| `loadStation` | id, lat, lon, comb | acha o posto nos shards em cache (ou baixa) | `Detalhe` |
| `checkWatch` | lat, lon, comb, raioKm, economiaMin, favoritos, alertaSemana, alertaFavoritos | regra de `06-vigia-alertas.md`; grava o estado | `Vigia` |
| `planFences` | lat, lon, comb, raioKm, economiaMin, ligado | os até 15 postos baratos do raio, como cercas de 300 m (`planejarCercas`); a aplicação é do Contract (ver 06) | `Cerca[]` |
| `onFence` | nome, quandoMs, comb, economiaMin | regra de passar perto (`decidirCerca`); grava o estado | `Vigia` |
| `loadAlertLog` | - | lê `app:/data/avisos.json` | `Aviso[]`, mais novo primeiro |
| `clearAlertLog` | - | apaga o histórico | `Resposta` |

Cache e rede:

- Toda chamada que precisa de dados busca `${DATA}/v1/index.json` com `exactTimeout: 8000`. Se o `semana.fim` for o mesmo do `app:/cache/v1/index.json`, usa os shards do cache; senão baixa o shard e regrava o cache. Mantém também um cache em memória por processo.
- Falha de rede com cache: usa o cache e marca `offline: true`. Sem cache: lança erro (o recurso falha e a tela mostra o erro).
- O `app.ts` não lê relógio (o Exact recusa): `agoraMs` vem do Contract (`relogio.epochAtZero + performanceNow()`).

Formatação (`lib/texto.ts`): `Intl.NumberFormat('pt-BR', {style: 'currency', currency: 'BRL'})` para preço; distância "850 m" abaixo de 1 km, "2,3 km" com uma casa até 20 km, "34 km" sem casa acima disso, prefixo "~" quando `qualidade == "cidade"`; datas com `Intl.DateTimeFormat('pt-BR')`; CNPJ formatado `00.000.000/0000-00`.

Rota "Como chegar" (`rotaUrl`), escolhida por plataforma com `exactHost()` **[conferir]** o valor devolvido:
- iOS: `https://maps.apple.com/?daddr=<lat>,<lon>&dirflg=d`
- Android: `geo:<lat>,<lon>?q=<lat>,<lon>(<nome codificado>)` (abre o seletor: Maps, Waze...)
- web: `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lon>`

Arquivos no aparelho:

| Caminho | Conteúdo |
|---|---|
| `app:/cache/v1/index.json` | último índice |
| `app:/cache/v1/uf/<UF>.json` | último shard de cada UF usada |
| `app:/data/vigia.json` | `{ultimaSemanaAvaliada, cercasAvisadas: {cnpj: semanaFim}, dia, avisosNoDia}`; `dia` é AAAA-MM-DD em UTC-3 |
| `app:/data/avisos.json` | histórico, até 50 itens (**não implementado**, ver 06) |

Gravação com `atomicWriteFile`. `ENOENT` vira valor vazio. Durante o build (`bake`) não há storage: deixe passar.
