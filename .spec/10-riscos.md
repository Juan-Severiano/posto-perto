# Riscos e pontos a conferir

## Riscos

| Risco | Efeito | Mitigação |
|---|---|---|
| A ANP é amostra semanal | A pessoa acha que vê todos os postos | Textos dizem "postos pesquisados"; semana e data da coleta sempre visíveis |
| O gov.br bloquear o runner do GitHub | Action falha, dados envelhecem | Retentativas; plano B rodando em casa; o app mostra a semana dos dados |
| O formato da planilha mudar | Pipeline quebra | Achar o cabeçalho pelo nome da coluna; teste com fixture; Action falha alto e o site fica na semana anterior |
| Qualidade de localização baixa: 32% com posto_osm ou endereço na carga de 07/12/2026 (meta 70%); 66 de 145 postos ficaram em `rua`, que é aceitável para mapa e geofence mas não é precisa | Posto no ponto da rua, não no lote; o app mostra o rótulo da qualidade. Caminhos: completar `overrides.json` à mão para os postos de Fortaleza, ou baixar o OSM do Ceará inteiro e ver se há mais postos mapeados. Decisão do dono: aceitar 32% na v1 ou gastar tempo nisso |
| Geocodificação errada | Pino no lugar errado, distância errada | Encaixe no OSM, `qualidade` visível, `overrides.json`, conferência de 20 pinos por carga |
| O iOS demorar a acordar o app | Aviso atrasa horas | Também avaliar ao abrir o app; aviso diz a semana |
| "Sempre" negado | Sem aviso de passando perto | Switch volta, seção de Permissões explica; o resto funciona |
| Mapa no Android pede chave no release | Mapa vazio no Android de release | Dono cria a chave e passa por `EXACT_GOOGLE_MAPS_API_KEY`; a lista não depende do mapa |
| Exact pré-1.0 muda todo dia | Sintaxe da spec fica velha | `contract migrate`, `update`; itens **[conferir]**; corrigir a spec quando mudar |
| Material 3 no Android ainda em polimento | Detalhes fora do padrão Android | Registrar o que o `verify android` apontar e o que for do framework |
| Uso de Nominatim/Overpass | Bloqueio por abuso | 1 req/s, cache por CNPJ, só CNPJ novo por semana, UA identificado |

## Pontos a conferir (suposições sobre o Exact ainda não testadas)

1. `exact new` numa pasta que já tem `.spec/`.
2. Caminho do `$schema` e nomes aceitos por `bun exact.mjs add`.
3. Como `test`/`verify` acham o servidor de fixtures com `DATA_BASE_URL` declarado em `env`.
4. `option<Posto>` dentro de shape; `SummaryCard` dentro de `section`.
5. `role="menuitemradio"` em menu; `share` e seu texto.
6. Selo do mapa (`MapBadge`) aceitando papel de cor; como o drive toca um marcador.
7. ~~Data module chamando `addGeofence`~~: resolvido em 08/12. Só o Contract envia nomes de pacote; `app.ts` só planeja (`planFences`, `onFence`). `showNotification` segue no Contract.
8. ~~`exactTime()` numa wake~~: resolvido. Não é usado: o limite diário usa o horário do evento de geofence, e a regra semanal não tem relógio.
9. ~~`for` dentro de ação~~: resolvido. Ações não têm laço; a fila de cercas virou um `every(2000, ...)` com guarda (ver 06).
10. `exactHost()` para escolher a URL de rota.
11. Canal de notificação do Android usado por `showNotification`.
12. Nome da permissão de notificação no drive (`prefer permission.notifications ...`).

Ao confirmar ou derrubar um item, atualize o arquivo da spec que o cita e risque aqui.

## Riscos da geofence (08/12)

| Risco | Efeito | Mitigação |
|---|---|---|
| `addGeofence` falhar por outro motivo que não a permissão | Tentativa a cada 2 s com o app aberto | A guarda para em `denied` e em `available` falso. Sem limite de tentativas; ver item aberto |
| `vigia.json` gravado por duas wakes ao mesmo tempo (semana e cerca) | Uma escrita pode apagar a outra; uma cerca avisa de novo no mesmo dia | Baixa chance: as wakes são raras. Aceito para a v1 |
| Fuso fixo UTC-3 | Limite diário muda à meia-noite errada se o aparelho estiver em outro fuso | Ceará não tem horário de verão; viagem curta não quebra o limite |
| Timer de 2 s só roda com o app aberto | Cerca nova só entra no sistema com o app em uso | Aceito: o sistema mantém as cercas já registradas quando o app fecha |

## Perguntas em aberto para o dono

- Nome final do app e ícone.
- Expandir para outras UFs: quais e quando (precisa de geocodificação, Photon do Brasil ou modo público).
- Publicar nas lojas (fora da v1).

## Desvios da spec encontrados na execução (07/12/2026)

Estes pontos mudaram o que a spec dizia. O texto acima foi corrigido quando era só texto; o que segue registra a decisão.

- **Busca de postos do OSM**: por nome perto do ponto (`postos_perto`), não por bbox da cidade. O bbox saturava o limite em Fortaleza. Ver `03-pipeline.md`.
- **Penalidade de distância**: -0,2 por 100 m (era -1). Com -1, um posto com o nome igual a 500 m já era rejeitado.
- **Photon**: não aceita `lang=pt`. Ver `03-pipeline.md`.
- **Servidor de exemplo**: `server.ts` na raiz (serve `fixtures/`), não `server/fixtures.ts`. A descoberta do `test` acha o arquivo da raiz; `app.json` declara `"server": {"database": false}`.
- **Dados de exemplo**: `fixtures/v1/` (índice e CE, 88 KB) é cópia da saída do pipeline. Em produção o app lê o Pages.
- **Layout no web**: a barra de abas nativa fica em fluxo, dentro de `main`, e o palco não se define em altura. O `verify` web acusa sobreposição com o título e alvos de toque pequenos. Ainda não resolvido; ver o relatório em `.exact/verify/web-findings.txt`.
- **Notificações e segundo plano** (P5): semana nova e favoritos feitos e verificados no Android (wake `completed` e aviso). Geofence ("passando perto") ainda não feito.
- **Mapa no Android**: o `verify android` lê a árvore de acessibilidade de forma incompleta na tela do mapa, porque a view nativa do mapa não é lida por `tree --ax`. Não é um defeito do app; fica registrado.
- **Pinos do mapa no web em 1280 px**: 3 achados de `verify` (pinos ficam sob a barra de abas ou fora da área visível). Limitação do layout largo do web; o iOS e o Android passam.
- **Qualidade de localização** continua em 32% (meta 70%), decisão pendente do Juan.
