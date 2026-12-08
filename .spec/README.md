# Posto Perto - especificação

Posto Perto mostra os postos de combustível mais baratos perto de você, com os preços que a ANP pesquisa toda semana, e avisa sozinho quando aparece preço bom: quando sai a pesquisa nova, quando um posto favorito baixa o preço e quando você passa perto de um posto barato.

App nativo iOS e Android feito com [Exact](https://github.com/expo/exact). Os dados vêm de um pipeline em Python que roda num GitHub Action e publica JSON estático no GitHub Pages. Não tem servidor, conta nem login, e a localização não sai do aparelho.

## Estado

Marque cada parte quando o "Pronto quando" dela em `09-tarefas.md` for verdade.

- [x] P0 - Ambiente (Rust, Bun 1.4.2, checkout e setup do Exact)
- [ ] P1 - Pipeline de dados (ANP para JSON, Ceará)
- [x] P2 - Esqueleto do app (abas, rotas, servidor de fixtures, primeiro teste)
- [ ] P3 - Aba Perto, detalhe e escolha de cidade
- [ ] P4 - Aba Mapa
- [ ] P5 - Aba Alertas e o vigia (sincronização periódica, favoritos, geofences)
- [ ] P6 - Verificação em web, iOS e Android
- [ ] P7 - Publicação (repo, Pages, Action) - precisa de ok do dono

## Como retomar

1. Leia este arquivo e veja a primeira parte sem marca.
2. Abra `09-tarefas.md` nessa parte. Cada parte lista entradas, passos, saídas e "Pronto quando".
3. Antes de mexer no app, rode o que `08-ambiente.md` manda conferir (`setup --check`).
4. Dúvidas de comportamento: `01-produto.md` (o quê), `05-app-telas.md` (como aparece), `06-vigia-alertas.md` (quando avisa). Dúvidas de dados: `02-dados-anp.md` e `03-pipeline.md`.
5. Itens marcados **[conferir]** são suposições sobre o Exact que ainda não foram testadas. Confirme com `bun exact.mjs contract vocab <nome>` antes de usar e corrija a spec se estiver errada.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `00-decisoes.md` | Decisões e o motivo de cada uma |
| `01-produto.md` | O que o app faz, funcionalidades com critério de aceite, textos |
| `02-dados-anp.md` | Formato da planilha da ANP, manias e limites |
| `03-pipeline.md` | Pipeline Python, geocodificação, esquema do JSON, Action |
| `04-app-arquitetura.md` | Estrutura do app Exact, rotas, estado, fontes do `app.ts` |
| `05-app-telas.md` | Cada tela: layout, testIds, estados vazios, acessibilidade |
| `06-vigia-alertas.md` | Regras dos alertas, permissões, sincronização e geofences |
| `07-testes-verificacao.md` | Testes, comandos de verificação, definição de pronto |
| `08-ambiente.md` | Instalação e comandos do dia a dia |
| `09-tarefas.md` | Passo a passo P0 a P7 |
| `10-riscos.md` | Riscos, mitigação e pontos a conferir |

## Convenções

- Texto do app e da spec em pt-BR. Separador é hífen simples, sem travessão.
- Nenhuma chave, token ou senha em arquivo do repo. Chave entra só por variável de ambiente, e a spec cita só o nome da variável.
- Commit e push só quando o dono do projeto pedir.
- Comandos do Exact rodam da raiz do app: `bun exact.mjs ...` (o launcher acha o checkout).
