# Tarefas

Cada parte tem: entradas, passos, saídas e "Pronto quando". Faça em ordem. Ao terminar, marque no `README.md`.

## P0 - Ambiente

Entradas: `08-ambiente.md`.

1. Instalar rustup e Bun 1.4.2 (comandos em `08-ambiente.md`).
2. Clonar o Exact em `~/Developer/OpenSource/exact` e rodar `setup` em segundo plano.
3. `setup --check --platform ios --device` e `--platform android`; resolver o que faltar ou anotar em `10-riscos.md`.

Pronto quando: os dois `--check` passam (ou o que falta está anotado), e `bun scripts/exact.mjs new /tmp/exact-smoke && cd /tmp/exact-smoke && bun exact.mjs verify` passa no app de exemplo.

## P1 - Pipeline

Entradas: `02-dados-anp.md`, `03-pipeline.md`.

1. `xlsx.py` e `tests/make_fixture.py`, com `test_xlsx`.
2. `anp.py` (links e leitura), com `test_anp_links`.
3. `normalize.py` e `config.py`, com `test_normalize`.
4. `geocode.py` (Photon e público atrás da mesma interface; inclui a busca de postos do OSM, `osm.py` foi unido a ele), com `test_geocode` usando Geocoder falso.
5. `build.py` e `run.py`, com `test_build`.
6. Subir o Photon local e rodar `run.py --uf CE --photon ... --force`.
7. Abrir `out/v1/relatorio.md`; conferir os 20 pinos sorteados; corrigir o que estiver errado em `overrides.json` e rodar de novo.
8. Criar `.github/workflows/anp.yml` (sem ativar: só arquivo).

Saídas: `tools/pipeline/**`, `out/v1/*` (não versionado: `out/` no `.gitignore`), `.github/workflows/anp.yml`.

Pronto quando: testes do pipeline passam; `out/v1/index.json` e `uf/CE.json` gerados com 145 postos (ou o número da semana corrente); pelo menos 70% com qualidade `manual`/`posto_osm`/`endereco` (**primeira carga: 32%, não atingido; decisão pendente, ver `10-riscos.md`**); 20 pinos conferidos; rodar duas vezes gera arquivos idênticos.

## P2 - Esqueleto do app

Entradas: `04-app-arquitetura.md`, receitas `tabs`, `first-launch`, `rest-backend`, `phone-manifest`.

1. `exact new` + `pattern tabs` (ver `08-ambiente.md`), preservando `.spec/`.
2. `app.json` como em `04`; `strings/pt-BR.json`; `app.forma` com os dois ícones e os SVGs.
3. `bun exact.mjs add` dos cinco pacotes.
4. `server/fixtures.ts` + `server/fixtures/semana1|semana2` (dados de `07`).
5. `lib/dados.ts`, `lib/geo.ts`, `lib/texto.ts` e `app.ts` com `loadCities` e `loadNearby`; `app.test.ts` dessas partes.
6. Rotas e as três abas vazias com cabeçalho; boas-vindas (`first-launch`).
7. Confirmar como `test`/`verify` acham o servidor de fixtures com `DATA_BASE_URL` (ver o **[conferir]** em `04`); ajustar a spec.
8. Teste 1 de `07` passando na web.

Pronto quando: `contract build` sem erros; `bun test` passa; teste 1 passa em `test web`; `bun exact.mjs ios --prebuild` terminou (em segundo plano, começar cedo).

## P3 - Aba Perto, detalhe e cidades

Entradas: `05-app-telas.md` (Perto, Escolher cidade, Detalhe).

1. Lista, segmentado, menu de ordem, cartão do mais barato, rodapé.
2. Estados vazios e de erro.
3. `/cidades` com busca.
4. `PostoDetalhe` com `loadStation`, favoritar, compartilhar, como chegar.
5. Menu de toque longo nas linhas.
6. Testes 2 a 8 de `07`.

Pronto quando: testes 1 a 8 passam na web e no iOS (`test ios`); captura da Perto e do detalhe no iOS, claro e escuro, sem nada pintado à mão.

## P4 - Aba Mapa

1. `exact-map` com marcadores, seleção e cartão.
2. Conferir o selo do mais barato (o **[conferir]** em `05`).
3. Conferir o Android sem chave em desenvolvimento e anotar.

Pronto quando: no iOS os pinos mostram preço e o cartão abre o detalhe; no Android o mapa abre ou a limitação está anotada; teste de seleção (`tap` no marcador **[conferir]** como o drive toca um marcador) passando.

## P5 - Alertas e vigia

Entradas: `06-vigia-alertas.md`.

1. ~~Spike~~: feito pelo próprio `contract build` em 08/12. `addGeofence` só pode ser enviado pelo Contract, não por `app.ts`; ações não têm laço; `change` que escreve a própria entrada é recusado. `06` foi atualizado com o que valeu.
2. Formulário da aba Alertas; preferências ligadas ao `state persist`.
3. Permissão de notificação e de "Sempre", com a seção de Permissões.
4. `checkWatch`, `avisarVigia`, registro periódico; histórico.
5. `planFences`, `onFence`, `chegou`.
6. Favoritos na aba, com swipe; `loadFavorites` se decidido.
7. `lib/vigia` com os testes de unidade; testes 9 a 11 de `07`.

Pronto quando: testes 1 a 11 passam na web (o que a web não suporta, como `periodicsync`, roda no iOS) e no iOS; histórico mostra os avisos dos testes.

## P6 - Verificação

1. `verify` (web), `verify ios`, `verify android`; corrigir achados (até três rodadas).
2. `no-tells`.
3. Ícone do app (`assets/icon-1024.png`: bomba simples sobre fundo de cor sólida, sem texto).
4. Capturas para `docs/capturas/`.
5. Rodar no simulador e no emulador para o dono ver (`ios --run`, `dev --android`).

Pronto quando: a "Definição de pronto da v1" de `07` vale, menos o item de dados reais (que é P7).

## P7 - Publicação (só com ok do dono)

1. Criar o repo público `Juan-Severiano/posto-perto` e fazer o primeiro push (sem `out/`, sem `.exact/`, sem `.env*`).
2. Ligar o GitHub Pages com origem "GitHub Actions".
3. Primeira publicação: rodar `run.py` em casa com Photon (carga inicial, cache) e publicar; ou `workflow_dispatch` com `force`.
4. Conferir `https://juan-severiano.github.io/posto-perto/v1/index.json`.
5. Deixar o cron ativo e acompanhar a primeira rodada agendada. Se o gov.br bloquear o runner, ir para o plano B de `03-pipeline.md` com o dono.
6. Rodar o app com `DATA_BASE_URL` do Pages em iOS e Android; capturas com dados reais.

Pronto quando: Action verde, JSON no ar, app real carregando Fortaleza e Itapipoca.
