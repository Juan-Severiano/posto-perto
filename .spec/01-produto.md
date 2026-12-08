# Produto

## Para quem e para quê

Quem abastece no Ceará e quer pagar menos sem ficar abrindo app toda semana. O app responde a uma pergunta ("onde está mais barato perto de mim?") e depois trabalha sozinho, avisando só quando vale a pena.

## Princípios

1. **Honesto sobre o dado.** A ANP pesquisa uma amostra de postos por semana. O app sempre diz "postos pesquisados pela ANP" e mostra a semana e a data da coleta. Nunca diz "todos os postos" nem "preço de agora".
2. **Pouco aviso, aviso bom.** Uma notificação-resumo por semana no máximo. Geofence com limite diário. Só avisa quando a economia passa do mínimo escolhido.
3. **Nativo.** Cada plataforma com seus controles, barras, tipografia, modo escuro e gestos.
4. **Privado.** A localização não sai do aparelho.

## Funcionalidades da v1

Cada uma tem critério de aceite verificável.

**F1 - Boas-vindas.** Na primeira abertura, uma tela curta explica o app e oferece "Usar minha localização" (botão principal) e "Escolher cidade".
- Aceite: com a permissão concedida, cai na aba Perto já com a lista; depois de um `reload`, a tela não aparece de novo.

**F2 - Lista de postos perto.** Postos pesquisados dentro do raio (padrão 10 km), para o combustível escolhido, ordenados por menor preço (padrão) ou mais perto. No topo, um cartão com o mais barato e quanto está abaixo da média da cidade.
- Aceite: na fixture de Fortaleza, a ordem por preço e por distância bate com o esperado no teste; o cartão mostra o mais barato.

**F3 - Troca de combustível.** Controle segmentado com Gasolina, Etanol e Diesel (S10). Se o combustível escolhido nos Alertas for outro (aditivada, S500, GNV), ele aparece como quarta opção, selecionada.
- Aceite: trocar recalcula a lista; posto sem preço daquele combustível some da lista.

**F4 - Detalhe do posto.** Nome, bandeira, mapa pequeno, preço de cada combustível com a variação na semana, média da cidade, endereço, data da coleta, aviso de localização aproximada quando for o caso, "Como chegar", favoritar e compartilhar.
- Aceite: abrir pela lista, pelo mapa, pelos favoritos e pela notificação (`/posto/<cnpj>`) mostra o mesmo conteúdo.

**F5 - Mapa.** Pinos com o preço do combustível escolhido, o mais barato destacado; tocar no pino mostra um cartão que leva ao detalhe.
- Aceite: um pino por posto com localização confiável no raio; selecionar abre o cartão com o mesmo preço da lista.

**F6 - Escolher cidade.** Sem GPS ou por escolha, a pessoa escolhe uma das cidades cobertas; o centro da cidade vira a "minha localização".
- Aceite: escolher Itapipoca mostra os postos de Itapipoca, e o subtítulo diz "Itapipoca".

**F7 - Favoritos.** Estrela no detalhe; lista de favoritos na aba Alertas, com swipe para remover.
- Aceite: favoritar persiste depois de `reload`; o swipe remove.

**F8 - Alerta de semana nova.** Quando sai semana nova e o mais barato no raio está pelo menos a "economia mínima" abaixo da média da cidade dele, chega uma notificação que abre o detalhe.
- Aceite: com a fixture da semana 2 e a wake disparada pelo drive, `state.notifications` tem a notificação com título e corpo esperados; disparar de novo na mesma semana não cria outra.

**F9 - Alerta de favorito.** Na mesma notificação-resumo, os favoritos que baixaram de preço na semana.
- Aceite: na fixture, um favorito que caiu R$ 0,10 aparece no corpo.

**F10 - Passando perto.** Com "Sempre" permitido, o app vigia até 15 postos baratos do raio; ao entrar a 300 m de um deles, notifica. No máximo um aviso por posto por semana e três por dia.
- Aceite: o drive simula a entrada na geofence e a notificação aparece; uma segunda entrada no mesmo posto na mesma semana não notifica.

**F11 - Avisos recentes.** A aba Alertas lista o que o app avisou (título, corpo, quando), os 50 mais novos.
- Aceite: cada notificação dos testes F8 a F10 aparece no histórico.

**F12 - Funciona sem rede.** Sem conexão, mostra o último dado salvo com o aviso "Sem conexão: mostrando os dados de <semana>".
- Aceite: com `fail fetch` na origem dos dados, depois de uma carga bem-sucedida, a lista continua e o aviso aparece.

## Fora da v1

Preço informado por usuário, histórico em gráfico, outras UFs (é só configuração do pipeline, mas precisa de geocodificação), widget, Apple Watch, CarPlay/Android Auto, conta e sincronização entre aparelhos, publicação nas lojas.

## Textos principais

- Boas-vindas: título "Posto Perto"; texto "Os postos mais baratos perto de você, com os preços que a ANP pesquisa toda semana."; itens: "Veja o mais barato no seu raio", "Receba um aviso quando sair preço bom", "Sua localização não sai do aparelho"; botões "Usar minha localização" e "Escolher cidade".
- Aba Perto: título "Perto de você"; subtítulo "<Cidade> · semana de <dd/mm> a <dd/mm>"; cartão: rótulo "Mais barato em <raio> km", valor "R$ 6,59", detalhe "<Nome> · <distância> · R$ 0,31 abaixo da média".
- Rodapé da lista: "Fonte: ANP. Postos pesquisados de <dd/mm> a <dd/mm>; o preço na bomba pode ter mudado."
- Vazio, sem posto no raio: "Nenhum posto pesquisado em <raio> km" / "O mais próximo fica em <Cidade>, a <n> km." / botão "Aumentar para <próximo raio> km".
- Vazio, sem permissão: "Onde você está?" / "Permita a localização ou escolha uma cidade." / botões "Usar minha localização" e "Escolher cidade". Se negado: "Abrir Ajustes".
- Erro sem dado salvo: "Não deu para carregar os preços" / "Confira a conexão e tente de novo." / botão "Tentar de novo".
- Notificações: ver `06-vigia-alertas.md`.

## Glossário

- **Semana**: período da pesquisa da ANP (domingo a sábado), identificado pela data de fim (`2026-12-05`).
- **Média da cidade**: média simples dos preços pesquisados naquela cidade e semana, para aquele combustível.
- **Economia mínima**: diferença mínima entre a média da cidade e o preço do posto para valer um aviso (padrão R$ 0,10).
- **Raio**: distância em linha reta, em km, a partir da última localização conhecida.
