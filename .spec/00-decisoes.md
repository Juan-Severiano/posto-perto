# Decisões

Cada decisão tem o porquê e o que foi descartado. Uma decisão nova entra no fim, com número novo; não reescreva as antigas, marque como substituída.

**D1 - Exact, nativo no iOS e no Android.** Pedido do autor. O Exact desenha UIKit no iOS e Material 3 no Android a partir de um só Contract, e o visual nativo sai de "dizer menos" (não pintar controles). A web serve só para desenvolvimento e testes e não é alvo de publicação. Descartado: React Native/Expo clássico e Flutter.

**D2 - Fonte única: ANP, planilha semanal por posto.** O arquivo `revendas_lpc_*.xlsx` da página "Levantamento de preços de combustíveis - últimas semanas pesquisadas" tem preço por posto com CNPJ e endereço. É dado público, e o app cita a fonte. Descartado: raspar apps de terceiros ou preço informado por usuário (fica para depois, se fizer sentido).

**D3 - JSON estático no GitHub Pages, gerado por um GitHub Action.** A planilha tem ~2 MB, não tem coordenadas e o gov.br pode bloquear clientes. Processar uma vez por semana, fora do aparelho, e servir alguns KB por UF é mais rápido e não custa nada. Descartado: o app baixar o xlsx (pesado, frágil), servidor próprio (custo) e dados embutidos no app (envelhecem).

**D4 - Ceará primeiro.** 145 postos em 11 cidades na semana de referência. A lista de UFs é configuração do pipeline (`--uf CE`), e o app já lê um índice com várias UFs; expandir não muda o app.

**D5 - Geocodificar no pipeline, com cache por CNPJ e encaixe no posto do OSM.** O endereço da ANP vira coordenada; se houver um `amenity=fuel` do OpenStreetMap perto e com nome ou bandeira compatível, o pino vai para ele. Correção manual em `overrides.json`. Cada posto leva um campo `qualidade` que o app mostra.

**D6 - Alertas locais, sem push remoto.** O app acorda pela sincronização periódica do sistema, baixa o índice (poucos KB), decide e mostra uma notificação local. Geofences cuidam do "passando perto". Assim não há Firebase, APNs nem servidor. Uma notificação-resumo por semana no máximo, mais os avisos de geofence com limite diário.

**D7 - Visual: dizer menos.** Nenhuma cor, fonte, borda ou fundo em controle da plataforma. Cores só por papel (`-exact-secondary-label`, `-exact-system-green`). Ícones são papéis de símbolo do Exact; os dois que faltam (bomba de combustível e mapa) entram no `app.forma` com SF Symbol no Apple e SVG de template nos outros.

**D8 - Pipeline em Python só com a biblioteca padrão.** Zero dependência para instalar no Action; o xlsx é lido com `zipfile` + `xml.etree` (já testado na planilha real).

**D9 - Preferências em `state ... persist`; registros em arquivos JSON.** Preferência é valor pequeno (combustível, raio, switches, favoritos como lista de CNPJ). Histórico de avisos, controle do vigia e cache dos dados ficam em `app:/data` e `app:/cache` pelo `app.ts`.

**D10 - Privacidade.** Sem conta, sem analytics. A localização só é usada no aparelho; o app só faz GET de arquivos públicos. Isso aparece na tela de boas-vindas.

**D11 - Combustíveis.** Entram gasolina comum, gasolina aditivada, etanol, diesel S10, diesel S500 e GNV (R$/m³). GLP (botijão) fica de fora.

**D12 - Nome e identificador.** Nome provisório "Posto Perto"; id `com.juansev.postoperto`; repo `posto-perto`; dados em `https://juan-severiano.github.io/posto-perto/v1/`.
