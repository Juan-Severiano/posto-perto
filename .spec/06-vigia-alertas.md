# Vigia e alertas

> **Estado (08/12/2026):** semana nova, favoritos e "passar perto" implementados. As regras estão em `lib/vigia.ts` (funções puras, 22 testes em `app.test.ts`). Testes de UI: `app.test.contract`, 9 testes; na web, 7 passam e os 2 de cerca são pulados (`on ios, android`); no iOS, 9 passam. A wake periódica foi verificada no emulador Pixel_10 (`completed`, com notificação). **Não implementado ainda:** histórico de avisos (aba Alertas, F11) e o teste de "uma vez por semana" na UI (coberto só pelos testes unitários).

O app "fica de olho" com três gatilhos: a sincronização periódica do sistema (semana nova e favoritos), a entrada numa cerca de localização (passar perto) e a abertura do app (que também avalia, caso a wake não tenha rodado).

## Permissões, na ordem em que aparecem

1. **Localização em uso**: na boas-vindas, ao tocar "Usar minha localização" (`getCurrentPosition`).
2. **Notificações**: ao ligar o primeiro switch de alerta, `send permissaoAviso = requestNotificationPermission()`. Negado: o switch volta para desligado e a seção "Permissões" aparece.
3. **Localização em segundo plano ("Sempre")**: ao ligar "Quando eu passar perto". O primeiro `addGeofence` pede (`request: true` no pacote). No Android, o pacote exige a localização em uso antes. Negado: `geofencing.state` vira `denied`, o switch mostra desligado e a seção "Permissões" explica com "Abrir Ajustes".

Nenhuma permissão é pedida sem um toque da pessoa.

## Ligando e desligando

Os três switches da aba Alertas só mudam estado. O que existe no sistema é reconciliado depois, por ticks de timer.

```
action ligarSemana(on: bool)              // alertaSemana = on; pede notificação se ligou; sincronizarVigia
action ligarFavoritos(on: bool)           // igual, com alertaFavoritos
action ligarPerto(on: bool)
  alertaPerto = on                        // só isso: as cercas seguem o estado (ver Geofences)

action sincronizarVigia(semana: bool, favoritos: bool)
  if semana or favoritos
    registerPeriodicSync(tag="vigia", minInterval=21600000)     // 6 h
  else
    unregisterPeriodicSync(tag="vigia")
```

## Wake periódica

```
main ... periodicsync=vigiar geofenceenter=chegouPerto

action vigiar(tag: string)
  if tag == "vigia" and temLocal
    send vigiado = checkWatch(lat, lon, combustivel, raioKm, economiaMin, favoritos, alertaSemana, alertaFavoritos)

action avisarVigia
  match vigiado
    case some(v)
      if v.mostrar
        showNotification(title=v.titulo, body=v.corpo, tag=v.tag, navigate=v.rota)
    case none
      lat = lat
```

- A wake usa a **última localização salva** (`lat`, `lon` persistidos); nunca pede posição em segundo plano.
- Não usa relógio: `checkWatch` decide só pela semana (`semanaFim` do índice). O limite diário é das cercas e usa o horário do próprio evento.
- Também rodar `checkWatch` quando o app abre e `perto` carrega uma semana nova: **não implementado**; hoje só a wake e o `periodicsync` do sistema avaliam. Fica para depois se o aviso atrasar.

## Regra do `checkWatch` (`lib/vigia.ts`, função pura + leitura/gravação no `app.ts`)

```
entrada: idx, shards, estado (vigia.json), lat, lon, comb, raioKm, economiaMin, favoritos, alertaSemana, alertaFavoritos
se idx.semana.fim == estado.ultimaSemanaAvaliada: devolve {mostrar: false}
partes = []
se alertaSemana:
  candidatos = postos com precos[comb] e distância <= raioKm
  melhor = menor preço (desempate: menor distância)
  media = média da cidade do melhor, para comb
  se melhor e media - melhor.v >= economiaMin - 0.0005: partes.semana = melhor
se alertaFavoritos:
  caidos = favoritos que estão nos shards, com precos[comb].ant não nulo e v <= ant - 0.01
  ordenados pela maior queda; partes.favoritos = caidos
estado.ultimaSemanaAvaliada = idx.semana.fim        // grava mesmo sem aviso: uma avaliação por semana
se partes vazia: devolve {mostrar: false}
monta título e corpo (abaixo); devolve {mostrar: true, ..., tag: "semana-" + fim}
```

Textos (`<Comb>` é o rótulo: Gasolina, Etanol...):

| Caso | Título | Corpo | Rota |
|---|---|---|---|
| só semana | `<Comb> mais barata perto de você` | `R$ 6,59 no <Nome>, a 2,3 km: R$ 0,31 abaixo da média de <Cidade>.` | `/posto/<melhor>` |
| só 1 favorito | `<Nome> baixou o preço` | `<Comb> de R$ 6,69 para R$ 6,59.` | `/posto/<fav>` |
| só n favoritos | `<n> favoritos baixaram o preço` | `<Nome1> (R$ 6,59) e <Nome2> (R$ 6,71).` (até 3 nomes, depois "e mais <k>") | `/alertas` |
| semana + favoritos | igual "só semana" | corpo da semana + ` Também: <Nome> baixou para R$ 6,71.` | `/posto/<melhor>` |

Gênero do título: "mais barata" para gasolina e gasolina aditivada; "mais barato" para o resto. Em `lib/vigia.ts`.

## Geofences (passar perto)

Os dois lados são separados porque o Contract não deixa `app.ts` chamar `addGeofence`:

- **`planFences`** (fonte de `app.ts`): `planejarCercas(postos, raioKm, economiaMin)`, função pura. Entram só postos dentro do raio, com `qualidade` em `manual`, `posto_osm`, `endereco` ou `rua`, e `media - preco >= economiaMin`. Ordena por preço (desempate: distância) e pega os 15 primeiros. Cada cerca: `name = "posto:<CNPJ>"`, `latitude`, `longitude`, `radius = 300`. Sem `ligado` (`alertaPerto and temLocal`), devolve lista vazia.
- **Reconciliação no Contract** (`app.contract`): `cercasDesejadas` é um `resource` sobre `planFences(lat, lon, combustivel, raioKm, economiaMin, alertaPerto and temLocal)`; `cercasAtivas` é o `geofences()` do pacote. Então:
  - `faltam` = desejadas que não estão ativas;
  - `sobram` = ativas que não estão desejadas;
  - ambas só valem com `current(...)` nos dois, para não remover nada enquanto a lista ainda carrega.
- **Aplicação**: `task vigiaCercas when (faltam.length > 0 or sobram.length > 0) and cerca.available and cerca.state != "denied"` com `every(2000, sincronizarCercas)`. A ação faz **uma** coisa por tick: se nada está pendente (`not pending(cercaAdicionada)`), manda `addGeofence` do primeiro que falta, ou `removeGeofence` do primeiro que sobra.

Por que tick e não fila por `change`: o compilador recusa `change` cuja ação escreve uma entrada do próprio gatilho (`analyze-change-cycle`). `addGeofence` atualiza a lista de cercas, que é entrada do gatilho. Um timer com guarda lê o estado atual a cada passo e não tem esse ciclo. Custo: até 2 s de atraso e um tick por cerca.

Limites: iOS aceita 20 regiões por app e o teto aqui é 15. O Android aceita 100. Cerca de localização `bairro` e `cidade` não entram (ver tabela de `qualidade` em `03-pipeline.md`).

Quando a entrada acontece:

```
action chegouPerto(e: GeofenceEvent)
  send cercado = onFence(e.geofence.name, e.timestamp, combustivel, economiaMin)

action avisarCerca
  match cercado
    case some(v)
      if v.mostrar
        showNotification(title=v.titulo, body=v.corpo, tag=v.tag, navigate=v.rota)
    case none
      lat = lat
```

`onFence(nome, quandoMs, comb, economiaMin)` em `app.ts` chama `decidirCerca` (`lib/vigia.ts`), que aplica estas regras, nesta ordem:

1. `cnpj` = `nome` sem `posto:`. Se `cercasAvisadas[cnpj]` é a semana atual: não avisa.
2. `dia` = data de `quandoMs` em UTC-3 (Ceará não tem horário de verão). Se `dia` é o último dia de aviso e `avisosNoDia >= 3`: não avisa.
3. O posto precisa estar nos dados da semana, com preço do combustível e média da cidade, e a economia tem que passar de `economiaMin`. Senão, não avisa.
4. Avisa: título `Posto barato aqui perto`; corpo `<Nome>: <Comb> R$ 6,59, R$ 0,31 abaixo da média de <Cidade>.`; tag `perto-<CNPJ>`; rota `/posto/<CNPJ>`. Grava `cercasAvisadas[cnpj] = semana`, `dia` e `avisosNoDia`. Entradas de outras semanas são descartadas.

Estado em `app:/data/vigia.json`, o mesmo arquivo da regra semanal: `{ultimaSemanaAvaliada, cercasAvisadas, dia, avisosNoDia}`. `checkWatch` preserva os campos de cerca ao gravar.

## Histórico

**Não implementado.** A especificação previa `app:/data/avisos.json` (até 50 itens) e a seção "Avisos recentes" na aba Alertas. Fica para depois da v1 de cerca.

## Como testar sem esperar o sistema

- **Cerca**: no teste de UI, `tap listed geofences "posto:08286434000292"` dispara `geofenceenter` com o evento da cerca. Depois `expect state.notifications.0.title == "Posto barato aqui perto"`. Para a lista de cercas: `expect state.geofences.0.name == "posto:..."` (com a cerca) e `expect state.geofences == []` (sem).
- **Permissões de teste**: `prefer permission.geolocation-background granted`, `prefer permission.notifications granted`.
- **Wake periódica**: no drive, `state backgroundSync` lista o registro; `tap @<ref>` roda a wake (recusada como `not due` antes da hora: usar `clock +21600000` antes). Depois `state notifications`.
- **Posição**: escolher uma cidade (o teste usa `cidade-fortaleza-ce`); a localização de cidade é o centro, e as cercas são calculadas a partir dele.
- **Quando o teste não pode mostrar absência**: `expect state.<lista>.<n>` com índice inexistente é erro, mesmo com `!=`. Para lista vazia, usar `expect state.<lista> == []`.
