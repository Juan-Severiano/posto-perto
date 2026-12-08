# Telas

Regras para todas:

- Nada de cor, fonte, borda ou fundo em controle de plataforma (`button`, campos, barras). Botão principal da tela: `buttonStyle="filled"`. Ação destrutiva: `destructive=true`.
- Cores só por papel. Verde de economia: `-exact-system-green`. Texto secundário: `-exact-secondary-label`.
- Preço com `font-variant-numeric="tabular-nums"`. Título é `role="heading"`, nunca `font-size` grande.
- Listas: `list appearance="auto" listStyle="inset-grouped"`; linhas não desenham separador nem efeito de toque.
- Cada tela é rota; nada de `if pagina == ...` em estado.
- Todo controle só com símbolo tem `aria-label`. Símbolo ao lado de texto que diz o mesmo leva `aria-hidden=true`.
- `haptic("selection")` ao trocar combustível ou ordem; `haptic("success")` ao favoritar.
- Os esboços abaixo mostram estrutura e atributos que importam. Sintaxe exata: `bun exact.mjs contract vocab <nome>`.

## Barra de abas

Nativa (UITabBar / barra de navegação do Material), a partir do `row role="tablist"` do pattern `tabs`:

| Aba | testId | Símbolo | Texto |
|---|---|---|---|
| perto | `tab-perto` | `symbol:icon.bomba` | Perto |
| mapa | `tab-mapa` | `symbol:icon.mapa` | Mapa |
| alertas | `tab-alertas` | `symbol:notifications` | Alertas |

Selo na aba Alertas: número de avisos ainda não vistos (zera ao abrir a aba) **[conferir]** se vale a pena na v1; se complicar, sem selo.

## Boas-vindas (raiz enquanto `boasVindas == false`)

```
column navigationKey=... navigationBar="none" position="absolute" inset=0
  scroll flex=1 min-height=0
    column min-height="100%" padding=24 gap=20 justify-content="center"
      image "symbol:icon.bomba" font="-exact-large-title" aria-hidden=true
      text "Posto Perto" role="heading" aria-level=1 font="-exact-large-title"
      text "Os postos mais baratos perto de você, com os preços que a ANP pesquisa toda semana." color="-exact-secondary-label"
      (3 linhas: símbolo + texto) location / notifications / lock
  column gap=8 padding=24
    button press=usarLocalizacao buttonStyle="filled" testId="bv-localizacao"  -> "Usar minha localização"
    button press=escolherCidade testId="bv-cidade"                             -> "Escolher cidade"
```

- `usarLocalizacao`: `send localizado = getCurrentPosition(maximumAge=600000, timeout=15000)`. Em `chegouPosicao`: grava `lat`, `lon`, `temLocal=true`, `origemLocal="gps"`, `boasVindas=true`.
- Negado: a tela fica, aparece o texto "Sem localização, escolha uma cidade." e o botão principal vira "Escolher cidade".
- `escolherCidade`: `boasVindas=true` e abre `/cidades`.

## Aba Perto (`/`)

```
header
  text "Perto de você" role="heading" aria-level=1
  text perto.cidadeNome + " · semana de " + perto.semanaTexto    // subtítulo
  button press=atualizarLocal aria-label="Atualizar localização" testId="perto-local"  image "symbol:location"
  button popovertarget="menu-ordem" aria-label="Ordenar" testId="perto-ordem"        image "symbol:sort"
row role="radiogroup" aria-label="Combustível" testId="perto-comb"      // segmentado nativo
  button role="radio" aria-checked=(combustivel == "gasolina") press=escolherComb("gasolina") testId="comb-gasolina"  "Gasolina"
  button role="radio" ... "etanol"      "Etanol"
  button role="radio" ... "diesel_s10"  "Diesel"
  if combustivel fora dos três: quarto botão com o rótulo dele, marcado
list id="lista-perto" refresh=recarregar refreshing=(pending(perto) and current(perto)) flex=1 min-height=0
  section
    link href=path("posto", melhor.id) testId="perto-melhor"
      SummaryCard(label="Mais barato em 10 km", value=melhor.precoTexto,
                  detail=melhor.nome + " · " + melhor.distanciaTexto + " · " + melhor.abaixoMediaTexto,
                  progress=none, symbol=some("symbol:icon.bomba"))
  section
    header  text "Postos pesquisados"
    for p in perto.postos key=p.id
      link href=path("posto", p.id) testId=`posto-${p.id}` contextmenu=mirar(p.id) contextPopover="menu" aria-label=p.acessivel
        column flex=1 min-width=0 gap=2
          text p.nome
          text p.bandeira + " · " + p.distanciaTexto  font="-exact-subheadline" color="-exact-secondary-label"
        column align-items="flex-end" gap=2
          text p.precoTexto  font="-exact-headline" font-variant-numeric="tabular-nums" testId=`preco-${p.id}`
          if p.maisBarato  Badge(label="Mais barato", tint=some("-exact-system-green"))
          else if p.variacao < 0  Badge(label=p.variacaoTexto, tint=some("-exact-system-green"))
    footer
      text "Fonte: ANP. Postos pesquisados de ...; o preço na bomba pode ter mudado." testId="perto-fonte"
      if perto.offline  text "Sem conexão: mostrando os dados de ..." testId="perto-offline"
column id="menu-ordem" popover="auto" role="menu"
  button role="menuitemradio" aria-checked=(ordem == "preco") press=escolherOrdem("preco") testId="ordem-preco"  "Menor preço"
  button role="menuitemradio" aria-checked=(ordem == "distancia") press=escolherOrdem("distancia") testId="ordem-distancia"  "Mais perto"
column id="menu" popover="auto" role="menu"          // toque longo numa linha
  button press=alternarFavorito(mira) testId="menu-favoritar"  "Favoritar" / "Tirar dos favoritos"
  button press=abrirRota(mira) testId="menu-rota"  "Como chegar"
```

- **[conferir]** se `SummaryCard` renderiza bem dentro de `section` de lista; se não, colocá-lo numa `row` simples com o mesmo conteúdo (título "Mais barato em 10 km", preço grande, detalhe).
- **[conferir]** `role="menuitemradio"`; se não existir, usar `menuitem` com `symbol:checkmark` no ativo.
- O link da linha leva o chevron de detalhe da plataforma? No pattern `tabs` a linha desenha `image "symbol:forward-chevron"`; aqui o preço fica à direita, então o chevron vai depois do preço só se o `verify ios` reclamar.

Estados (no lugar da lista, com `EmptyState` e botões indentados embaixo):

| Condição | testId | Título | Mensagem | Botões |
|---|---|---|---|---|
| `not temLocal` | `perto-sem-local` | Onde você está? | Permita a localização ou escolha uma cidade. | Usar minha localização (filled); Escolher cidade |
| `local.state == "denied"` e `origemLocal == "gps"` | `perto-negado` | Localização desligada | Ligue nos Ajustes ou escolha uma cidade. | Abrir Ajustes; Escolher cidade |
| `not current(perto)` | `perto-carregando` | (só `progress` com `aria-label="Carregando"`) | | |
| `failed(perto)` e sem lista | `perto-erro` | Não deu para carregar os preços | Confira a conexão e tente de novo. | Tentar de novo |
| `perto.estado == "vazio"` | `perto-vazio` | Nenhum posto pesquisado em 10 km | `perto.maisProximoTexto` | Aumentar para `proximoRaio` km (se > 0); Escolher cidade |

`Abrir Ajustes`: `openURL("app-settings:")`.

## Escolher cidade (`/cidades`, folha)

```
column navigationPresentation="modal"
  header
    button id="voltar" press=voltar aria-label="Cancelar"  image "symbol:close"
    text "Escolher cidade" role="heading"
    input type="search" value=cidadeBusca input=buscarCidade placeholder="Buscar" aria-label="Buscar cidade" testId="cidade-busca"
  list
    section
      header text "Ceará"
      for c in cidades filtradas key=c.id
        button press=escolherCidadeId(c.id) testId=`cidade-${c.id}`
          text c.nome
          text `${c.postos} postos` color="-exact-secondary-label"
          if origemLocal == c.id  image "symbol:checkmark" aria-label="Escolhida"
    footer text "Só aparecem cidades com postos pesquisados pela ANP nesta semana."
```

`escolherCidadeId`: `lat`, `lon` = centro da cidade; `temLocal=true`; `origemLocal=c.id`; fecha a folha. Uma seção por UF quando houver mais de uma.

## Detalhe do posto (`/posto/:id`, `/mapa/posto/:id`, `/alertas/posto/:id`)

Componente `PostoDetalhe(id, lat, lon, combustivel, favorito, alternar)`.

```
header
  text d.posto.nome role="heading" aria-level=2          // título inline
  button press=alternar(id) aria-label=(favorito ? "Tirar dos favoritos" : "Favoritar") testId="det-favorito"
    image (favorito ? "symbol:star-fill" : "symbol:star")
  button press=compartilhar aria-label="Compartilhar" testId="det-compartilhar"  image "symbol:share"
list
  section
    exact-map latitude=d.posto.lat longitude=d.posto.lon zoomLevel=16 markers=[um marcador] height=180 aria-label=("Mapa: " + d.posto.nome)
  section
    header text "Preços nesta semana"
    for l in d.precos key=l.chave
      row testId=`det-preco-${l.chave}`
        text l.rotulo
        column align-items="flex-end"
          text l.precoTexto font-variant-numeric="tabular-nums"
          if l.variacaoTexto != ""  text l.variacaoTexto font="-exact-footnote" color=(caiu ? "-exact-system-green" : "-exact-secondary-label")
    footer text d.mediaTexto + ". " + d.posto.abaixoMediaTexto
  section
    header text "Endereço"
    row  text d.enderecoCompleto testId="det-endereco"
    if d.avisoLocal != ""  footer text d.avisoLocal testId="det-aviso-local"
  section
    row
      button press=abrirRota buttonStyle="filled" testId="det-rota" flex=1  "Como chegar"
    footer text d.coletaTexto + ". CNPJ " + d.cnpjTexto
```

- O combustível escolhido vem primeiro em `d.precos`; depois a ordem da tabela de produtos.
- `compartilhar`: idioma `share` do Exact **[conferir]** com o texto `d.compartilharTexto`, por exemplo "Gasolina a R$ 6,59 no Trr Colorado (Juazeiro do Norte), segundo a ANP na semana de 29/11 a 05/12."
- `abrirRota`: `openURL(d.rotaUrl)`.
- Posto que não está mais no shard (saiu da amostra): `EmptyState(title="Posto fora da pesquisa desta semana", message="A ANP não pesquisou este posto na semana de ...")`; o favorito continua.

## Aba Mapa (`/mapa`)

```
header  text "Mapa" role="heading" aria-level=1
        button press=centralizar aria-label="Centralizar" testId="mapa-centro"  image "symbol:location"
column flex=1 min-height=0 position="relative"
  exact-map testId="mapa" flex=1 min-height=0 width="100%"
    latitude=lat longitude=lon zoomLevel=zoomMapa
    markers=marcadores selected=selecionadoMapa change=selecionar moveend=moveu
    aria-label="Mapa dos postos pesquisados; a lista na aba Perto tem os mesmos postos"
  if selecionadoMapa != ""
    link href=path("postoMapa", sel.id) testId="mapa-cartao" position="absolute" left=16 right=16 bottom=16
      padding=12 border-radius=12 background-color="-exact-secondary-background"
      column flex=1  text sel.nome / text sel.bandeira + " · " + sel.distanciaTexto (secundário)
      text sel.precoTexto font="-exact-title3" font-variant-numeric="tabular-nums"
```

- `marcadores` (derive): `perto.postos.filter(p => p.noMapa).map(p => MapMarker(id=p.id, latitude=p.lat, longitude=p.lon, title=some(p.nome), badge=some(MapBadge(label=p.precoTexto, backgroundColor=none, color=none, borderColor=none, selected=none)), zIndex=some(p.maisBarato ? 100 : 1)))`.
- O mais barato: `backgroundColor=some("-exact-system-green")` e `color=some("white")` **[conferir]** se o selo aceita papel de cor; se só aceitar cor literal, deixar o padrão e usar só o `zIndex` maior.
- `moveu(c: MapCamera)`: `zoomMapa = c.zoom`.
- Sem `temLocal`: o mesmo `EmptyState` da aba Perto.
- Android sem `EXACT_GOOGLE_MAPS_API_KEY` em desenvolvimento: anotar o que aparece; não é bloqueio da v1.

## Aba Alertas (`/alertas`)

Formulário agrupado (receita `grouped-form`):

```
header  text "Alertas" role="heading" aria-level=1
list id="form-alertas"
  section
    header text "Ficar de olho"
    row  text "Semana nova: mais barato perto"   input type="checkbox" switch checked=alertaSemana change=ligarSemana testId="al-semana"
    row  text "Favoritos baixaram o preço"       input type="checkbox" switch checked=alertaFavoritos change=ligarFavoritos testId="al-favoritos"
    row  text "Quando eu passar perto"           input type="checkbox" switch checked=alertaPerto change=ligarPerto testId="al-perto"
    footer text "O Posto Perto confere sozinho quando sai a pesquisa nova da ANP e avisa só se a economia passar do mínimo."
  section
    header text "Preferências"
    row  text "Combustível"     select value=combustivel change=escolherComb testId="al-comb"   (6 options)
    row  text "Raio"            select value=`${raioKm}` change=escolherRaio testId="al-raio"   2, 5, 10, 20, 50 km
    row  text "Economia mínima" select value=... change=escolherEconomia testId="al-economia"  R$ 0,05 / 0,10 / 0,20 / 0,30
  if alguma permissão negada
    section
      header text "Permissões"
      row  text "Notificações desligadas"         button press=abrirAjustes "Abrir Ajustes"   testId="al-perm-avisos"
      row  text "Localização 'Sempre' desligada"  button press=abrirAjustes "Abrir Ajustes"   testId="al-perm-sempre"
      footer text "Sem isso, o Posto Perto não consegue avisar."
  section
    header text "Favoritos"
    for f in favoritosComDados key=f.id
      link href=path("postoAlertas", f.id) delete=alternarFavorito(f.id) testId=`fav-${f.id}`
        text f.nome / text f.precoTexto (tabular)
    if favoritos.length == 0  footer text "Toque na estrela de um posto para acompanhar o preço."
  section
    header text "Avisos recentes"
    for a in historico key=a.id
      link href=a.rota testId=`aviso-${a.id}`
        column  text a.titulo / text a.corpo (secundário) / text formatDay(a.quandoMs, agora, offset, "list") (footnote)
    if historico.length == 0  footer text "Nada por enquanto. Quando houver preço bom perto de você, aparece aqui."
    else  row  button press=limparHistorico destructive=true testId="al-limpar"  "Limpar avisos"   (com confirmação em dialog)
  section
    header text "Sobre os dados"
    row  text "Fonte"   link "ANP" (openURL da página)
    row  text "Semana"  text perto.semanaTexto
    row  text "Cobertura"  text "Ceará, 11 cidades"
    footer text "Mapas © colaboradores do OpenStreetMap. A localização não sai do aparelho."
```

- `favoritosComDados`: o `loadNearby` só tem os postos do raio; para favoritos fora do raio, usar uma fonte `loadFavorites(favoritos, lat, lon, comb)` **[decidir em P5]**, ou mostrar só o nome salvo. Preferência: a fonte, que é barata (os shards estão em cache).
- Os handlers dos switches e das preferências estão em `06-vigia-alertas.md`.

## Acessibilidade

- `p.acessivel` de cada linha: "Trr Colorado, bandeira branca, a 2,3 km, gasolina R$ 6,79, R$ 0,31 abaixo da média, mais barato".
- Preço grande do cartão com `aria-label` dizendo o que é.
- O `verify` lê a árvore de acessibilidade e testa o maior tamanho de texto: nada de `line-clamp` em linha de lista; nome longo quebra linha.
