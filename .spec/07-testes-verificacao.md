# Testes e verificação

## Fixtures (`server/fixtures/`)

Dados pequenos e fixos para os testes de UI. O servidor `server/fixtures.ts` (Bun) serve a pasta escolhida em `/v1/...` na porta de `PORT`, com a semana trocável por `POST /__semana {"semana": "semana2"}` para o teste da wake **[conferir]** se o `request POST` do teste alcança o servidor; senão, duas portas ou `answer fetch` com o JSON da semana 2.

`semana1` (29/11 a 05/12), Ceará:

| id | nome | cidade | lat, lon | gasolina (ant) | etanol | qualidade |
|---|---|---|---|---|---|---|
| 11111111000101 | Posto Aldeota | Fortaleza | -3.7350, -38.5000 | 6,79 (6,89) | 4,89 | posto_osm |
| 22222222000102 | Posto Centro | Fortaleza | -3.7270, -38.5270 | 6,95 (6,95) | 4,99 | endereco |
| 33333333000103 | Posto Benfica | Fortaleza | -3.7400, -38.5400 | 6,69 (6,75) | - | posto_osm |
| 44444444000104 | Posto Messejana | Fortaleza | -3.8300, -38.4900 | 6,59 (6,59) | 4,79 | rua |
| 55555555000105 | Posto Caucaia | Caucaia | -3.7360, -38.6530 | 6,85 (6,85) | 4,95 | cidade |
| 66666666000106 | Posto São Tomé | Itapipoca | -3.4940, -39.5780 | 7,19 (7,19) | 5,29 | endereco |

Média de gasolina em Fortaleza na fixture: (6,79 + 6,95 + 6,69 + 6,59) / 4 = 6,755.

`semana2` (06/12 a 12/12): igual, menos Posto Centro, que cai para 6,85 (ant 6,95), e Posto Benfica, que cai para 6,49 (ant 6,69). Média nova em Fortaleza: (6,79 + 6,85 + 6,49 + 6,59) / 4 = 6,68.

Posição de teste: Fortaleza, `-3.7319, -38.5267` (perto do Posto Centro).

## `app.test.contract` (UI, roda em web, iOS e Android)

Cada teste começa com armazenamento vazio. Nomes e o que conferem:

1. **"a boas-vindas some depois de permitir a localização"**: `tap "bv-localizacao"`, permissão `allow`, posição de teste, `clock data`; `expect tree has "perto-melhor"`; `reload`; `expect tree missing "bv-localizacao"`.
2. **"escolher cidade sem GPS"**: `tap "bv-cidade"`, `tap "cidade-itapipoca-ce"`, `clock data`; `expect text "posto-66666666000106"` contém o nome; subtítulo com "Itapipoca".
3. **"ordena por preço e por distância"**: com raio 20 km, `expect state perto.postos.0.id == "44444444000104"` (6,59); `tap "perto-ordem"`, `tap "ordem-distancia"`; `expect state perto.postos.0.id == "22222222000102"`.
4. **"trocar combustível tira quem não vende"**: `tap "comb-etanol"`; `expect tree missing "posto-33333333000103"`.
5. **"raio pequeno mostra o vazio com o próximo raio"**: raio 2 km com posição longe (`-3.60, -38.70`); `expect tree has "perto-vazio"`; tocar "Aumentar" muda `raioKm`.
6. **"detalhe mostra preços, média e aviso de localização"**: `tap "posto-44444444000104"`; `expect text "det-preco-gasolina"` com R$ 6,59; `expect tree has "det-aviso-local"` (qualidade `rua`).
7. **"favoritar persiste e aparece nos Alertas"**: detalhe, `tap "det-favorito"`, `reload`, `tap "tab-alertas"`, `expect tree has "fav-44444444000104"`; swipe `tap "fav-44444444000104-delete"`; `expect state favoritos == []`.
8. **"sem rede mostra os dados salvos"**: carrega, `fail fetch "<DATA>"`, puxa para atualizar; `expect tree has "perto-offline"` e a lista continua.
9. **"semana nova avisa o mais barato e os favoritos"**: favorita Posto Centro, liga "Semana nova" e "Favoritos" (permissão `allow`), troca o servidor para `semana2`, roda a wake (`tap @<ref>`), `clock data`; `expect state notifications` com título "Gasolina mais barata perto de você" e corpo citando Posto Benfica e "Também: Posto Centro baixou para R$ 6,85"; rodar a wake de novo não cria segunda notificação; `tap "tab-alertas"`, `expect tree has` o aviso.
10. **"passar perto cria a cerca do posto barato e avisa ao entrar"** (iOS e Android; web pula): liga "Quando eu passar perto" com `prefer permission.geolocation-background granted`, avança o relógio 2,5 s; `expect state.geofences.0.name == "posto:08286434000292"`; `tap listed geofences "posto:08286434000292"`; `expect state.notifications.0.title == "Posto barato aqui perto"`. Não cobre "uma vez por semana" na UI (absência de um segundo aviso não é expressável; coberto por `decidirCerca` em `app.test.ts`).
11. **"desligar passar perto tira as cercas"** (iOS e Android): liga, confere a cerca, desliga, avança o relógio; `expect state.geofences == []`.
11. **"negar notificação devolve o switch e explica"**: liga "Semana nova", `deny`; `expect state alertaSemana == false`; `expect tree has "al-perm-avisos"`.

Os passos exatos de permissão, wake e geofence seguem `06-vigia-alertas.md` ("Como testar").

## `app.test.ts` (`bun test`)

Com `fetch` falso e `mock.module` para os pacotes `@exact/*` (receita `unit-tests`):

- `lib/geo`: haversine Fortaleza-Itapipoca ~ 125 km (tolerância 2 km); formatação "850 m", "2,3 km", "34 km", "~12 km".
- `lib/texto`: "R$ 6,59"; gênero do título; corpo com 1, 2 e 5 favoritos; CNPJ formatado.
- `lib/vigia`: semana igual não avisa; economia abaixo do mínimo não avisa; exatamente no mínimo avisa; favorito com `ant` nulo não conta; queda de R$ 0,005 não conta; geofence repetida na semana não avisa; quarto aviso no dia não avisa.
- `app.ts`: `loadNearby` com índice e shard falsos (ordem, filtro de raio, `maisBarato`, `offline` quando a rede falha com cache, erro quando falha sem cache); JSON com forma errada é rejeitado.

## Pipeline

`python3 -m unittest discover -s tools/pipeline/tests` (lista em `03-pipeline.md`).

## Comandos de verificação

```bash
bun exact.mjs contract build app.contract --json --errors-only   # []
bun test
bun exact.mjs verify                    # web
bun exact.mjs verify ios                # simulador
bun exact.mjs verify android            # emulador (AVD Pixel_10)
bun .exact/checkout/scripts/no-tells.mjs .
```

Ler o relatório inteiro de cada `verify`: achados contados podem vir com saída 0. Até três rodadas de correção; o que sobrar vai para `10-riscos.md` com o motivo, sem enfraquecer teste.

## Definição de pronto da v1

- Todos os testes acima passando em web, iOS e Android (ou o alvo marcado como não testado, com motivo).
- `verify ios` e `verify android` sem achados do app (claro, escuro, duas larguras, maior tamanho de texto, árvore de acessibilidade, rolagem "like UIKit").
- `no-tells` sem literais de cor ou tamanho fora das exceções anotadas.
- Capturas das telas principais em `docs/capturas/` (iOS e Android, claro e escuro): boas-vindas, Perto, detalhe, Mapa, Alertas, uma notificação.
- O app real (com `DATA_BASE_URL` do Pages) carrega Fortaleza e Itapipoca.
