import type { Answer, Result, Sources, Storage } from './app.contract.d.ts';
import { abaixoDaMedia, fmtCnpj, fmtData, fmtDistancia, fmtPreco, ROTULO } from './lib/texto';
import {
  decidirCerca,
  decidirVigia,
  planejarCercas,
  type EntradaVigia,
  type EstadoCerca,
  type PostoVigia,
} from './lib/vigia';

// Onde estão os dados. Em desenvolvimento e nos testes é o servidor.ts (fixtures/);
// em produção, DATA_BASE_URL aponta para o GitHub Pages (ver .spec/03-pipeline.md).
export const DATA = import.meta.env.DATA_BASE_URL ?? 'http://127.0.0.1:8787';
// Permissões: localização (texto em strings/), localização em segundo plano para passar perto,
// avisos e a sincronização em segundo plano.
export const grants = `net.fetch ${DATA}
device.geolocation purpose.locationPurpose
device.geolocation-background purpose.backgroundLocationPurpose
device.notifications purpose.avisosPurpose
device.background-sync
device.periodic-background-sync
fs.read app:/data/vigia.json
fs.write app:/data/vigia.json`;

// Forma do JSON publicado pelo pipeline (tools/pipeline/build.py).
type CidadeJson = { id: string; nome: string; lat: number | null; lon: number | null; postos: number; medias: Record<string, number> };
type UfJson = { uf: string; arquivo: string; cidades: CidadeJson[] };
type IndexJson = { semana: { inicio: string; fim: string }; ufs: UfJson[] };
type PrecoJson = { v: number; ant: number | null; coleta: string };
type PostoJson = { id: string; nome: string; bandeira: string; endereco: string; cidade: string; lat: number; lon: number; qualidade: string; precos: Record<string, PrecoJson> };
type ShardJson = { postos: PostoJson[] };

const ORDEM_COMBUSTIVEIS = Object.keys(ROTULO);
const NO_MAPA = new Set(['manual', 'posto_osm', 'endereco', 'rua', 'bairro']);
const AVISO_LOCAL: Record<string, string> = {
  rua: 'Localização aproximada (pela rua)',
  bairro: 'Localização aproximada (pelo bairro)',
  cidade: 'Localização aproximada (centro da cidade)',
};
const VIGIA = 'app:/data/vigia.json';

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${DATA}${path}`, { exactTimeout: 10000 });
  if (!res.ok) throw new Error(`O servidor respondeu ${res.status} em ${path}.`);
  return (await res.json()) as T;
}

// Tudo que a semana publicada tem: índice e a lista de postos de cada UF.
async function semana(): Promise<{ index: IndexJson; postos: Array<{ uf: string; p: PostoJson }> }> {
  const index = await getJson<IndexJson>('/v1/index.json');
  if (!Array.isArray(index.ufs)) throw new Error('O índice de preços veio num formato inesperado.');
  const postos: Array<{ uf: string; p: PostoJson }> = [];
  for (const uf of index.ufs) {
    const shard = await getJson<ShardJson>(`/v1/${uf.arquivo}`);
    if (!Array.isArray(shard.postos)) throw new Error(`A lista de postos de ${uf.uf} veio num formato inesperado.`);
    for (const p of shard.postos) postos.push({ uf: uf.uf, p });
  }
  return { index, postos };
}

function distanciaKm(aLat: number, aLon: number, bLat: number, bLon: number): number {
  const raio = 6371;
  const p1 = (aLat * Math.PI) / 180;
  const p2 = (bLat * Math.PI) / 180;
  const dp = p2 - p1;
  const dl = ((bLon - aLon) * Math.PI) / 180;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * raio * Math.asin(Math.sqrt(h));
}

function mediaDaCidade(index: IndexJson, cidadeId: string, comb: string): number | undefined {
  for (const uf of index.ufs) {
    const c = uf.cidades.find((x) => x.id === cidadeId);
    if (c) return c.medias[comb];
  }
  return undefined;
}

function nomeDaCidade(index: IndexJson, cidadeId: string): string {
  for (const uf of index.ufs) {
    const c = uf.cidades.find((x) => x.id === cidadeId);
    if (c) return c.nome;
  }
  return cidadeId;
}

function cidadeMaisProxima(index: IndexJson, lat: number, lon: number): string {
  let melhor = { nome: '', d: Infinity };
  for (const uf of index.ufs) {
    for (const c of uf.cidades) {
      if (c.lat === null || c.lon === null) continue;
      const d = distanciaKm(lat, lon, c.lat, c.lon);
      if (d < melhor.d) melhor = { nome: c.nome, d };
    }
  }
  return melhor.nome;
}

// Como o preço fica perto da média da cidade: dá a cor da linha.
function faixaDePreco(media: number | undefined, preco: number): string {
  if (media === undefined) return 'medio';
  if (media - preco >= 0.005) return 'barato';
  if (preco - media >= 0.05) return 'caro';
  return 'medio';
}

function paraPostoVigia(index: IndexJson, p: PostoJson, km: number): PostoVigia {
  return {
    id: p.id,
    nome: p.nome,
    cidadeId: p.cidade,
    cidadeNome: nomeDaCidade(index, p.cidade),
    distanciaKm: km,
    precos: Object.fromEntries(Object.entries(p.precos).map(([k, v]) => [k, { v: v.v, ant: v.ant }])),
  };
}

// Estado do vigia: a última semana avaliada e os avisos de passar perto. Sem arquivo, está vazio.
function estadoVazio(): EstadoCerca {
  return { ultimaSemanaAvaliada: '', cercasAvisadas: {}, dia: '', avisosNoDia: 0 };
}

async function lerEstado(storage: Storage): Promise<EstadoCerca> {
  try {
    const bytes = await storage.fs.readFile(VIGIA);
    const obj = JSON.parse(new TextDecoder().decode(bytes)) as Partial<EstadoCerca>;
    return {
      ultimaSemanaAvaliada: typeof obj.ultimaSemanaAvaliada === 'string' ? obj.ultimaSemanaAvaliada : '',
      cercasAvisadas: obj.cercasAvisadas && typeof obj.cercasAvisadas === 'object' ? obj.cercasAvisadas : {},
      dia: typeof obj.dia === 'string' ? obj.dia : '',
      avisosNoDia: typeof obj.avisosNoDia === 'number' ? obj.avisosNoDia : 0,
    };
  } catch (e) {
    if ((e as { code?: string }).code === 'ENOENT') return estadoVazio();
    throw e;
  }
}

async function gravarEstado(storage: Storage, estado: EstadoCerca): Promise<void> {
  await storage.fs.atomicWriteFile(VIGIA, new TextEncoder().encode(JSON.stringify(estado)));
}

const sources: Sources = {
  loadCities: async (): Promise<Result<'loadCities'>> => {
    const { index } = await semana();
    const saida = [];
    for (const uf of index.ufs) {
      for (const c of uf.cidades) {
        if (c.lat === null || c.lon === null) continue;
        saida.push({ id: c.id, nome: c.nome, postos: c.postos, lat: c.lat, lon: c.lon });
      }
    }
    return saida.sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));
  },

  loadNearby: async ([lat, lon, comb, raioKm, ordem]): Promise<Result<'loadNearby'>> => {
    const { index, postos } = await semana();
    const todos = [];
    for (const { p } of postos) {
      const preco = p.precos[comb];
      if (!preco) continue;
      todos.push({ p, preco, km: distanciaKm(lat, lon, p.lat, p.lon) });
    }
    const dentro = todos.filter((x) => x.km <= raioKm);
    dentro.sort((a, b) =>
      ordem === 'distancia'
        ? a.km - b.km || a.preco.v - b.preco.v
        : a.preco.v - b.preco.v || a.km - b.km);
    const menor = dentro.reduce<number | null>((m, x) => (m === null || x.preco.v < m ? x.preco.v : m), null);

    const postosSaida = dentro.map((x, i) => ({
      posicao: i + 1,
      faixa: faixaDePreco(mediaDaCidade(index, x.p.cidade, comb), x.preco.v),
      id: x.p.id,
      nome: x.p.nome,
      bandeira: x.p.bandeira,
      endereco: x.p.endereco,
      cidade: nomeDaCidade(index, x.p.cidade),
      lat: x.p.lat,
      lon: x.p.lon,
      qualidade: x.p.qualidade,
      preco: x.preco.v,
      precoTexto: fmtPreco(x.preco.v),
      distanciaTexto: fmtDistancia(x.km),
      abaixoMediaTexto: abaixoDaMedia(mediaDaCidade(index, x.p.cidade, comb), x.preco.v),
      economiza: (mediaDaCidade(index, x.p.cidade, comb) ?? 0) - x.preco.v >= 0.005,
      maisBarato: menor !== null && x.preco.v === menor && dentro.filter((y) => y.preco.v === menor).indexOf(x) === 0,
      noMapa: NO_MAPA.has(x.p.qualidade),
      acessivel: `${x.p.nome}, ${x.p.bandeira}, a ${fmtDistancia(x.km)}, ${ROTULO[comb] ?? comb} ${fmtPreco(x.preco.v)}`,
    }));

    const melhor = postosSaida.find((p) => p.maisBarato);
    let proximo = '';
    let proximoRaio = 0;
    if (dentro.length === 0) {
      const todosComPreco = todos.slice().sort((a, b) => a.km - b.km);
      if (todosComPreco.length > 0) {
        const perto = todosComPreco[0];
        proximo = `O mais próximo fica em ${nomeDaCidade(index, perto.p.cidade)}, a ${fmtDistancia(perto.km)}.`;
        proximoRaio = perto.km <= 20 ? 20 : perto.km <= 50 ? 50 : 0;
      }
    }

    const sem = index.semana;
    return {
      temMelhor: melhor !== undefined,
      melhorId: melhor?.id ?? '',
      melhorNome: melhor?.nome ?? '',
      melhorPrecoTexto: melhor?.precoTexto ?? '',
      melhorTexto: melhor ? `${melhor.precoTexto} · ${melhor.distanciaTexto} · ${melhor.abaixoMediaTexto}` : '',
      cidade: cidadeMaisProxima(index, lat, lon),
      semanaTexto: `${fmtData(sem.inicio).slice(0, 5)} a ${fmtData(sem.fim).slice(0, 5)}`,
      total: dentro.length,
      postos: postosSaida,
      proximo,
      proximoRaio,
    };
  },

  loadStation: async ([id, lat, lon, comb]): Promise<Result<'loadStation'>> => {
    const { index, postos } = await semana();
    const achado = postos.find((x) => x.p.id === id);
    if (!achado) {
      return { id: '', nome: '', bandeira: '', endereco: '', cidade: '', cnpjTexto: '', coletaTexto: '',
        avisoLocal: '', mediaTexto: '', rotaUrl: '', linhas: [], encontrado: false };
    }
    const { p } = achado;
    const cidade = nomeDaCidade(index, p.cidade);
    const media = mediaDaCidade(index, p.cidade, comb);
    const chaves = [comb, ...ORDEM_COMBUSTIVEIS.filter((c) => c !== comb)].filter((c) => p.precos[c]);
    const linhas = chaves.map((c) => {
      const pr = p.precos[c];
      let variacao = 'sem preço da semana anterior';
      if (pr.ant !== null) {
        const diff = pr.v - pr.ant;
        variacao = diff <= -0.005 ? `caiu ${fmtPreco(-diff)}` : diff >= 0.005 ? `subiu ${fmtPreco(diff)}` : 'sem mudança';
      }
      return { rotulo: ROTULO[c] ?? c, precoTexto: fmtPreco(pr.v), variacaoTexto: variacao, principal: c === comb };
    });
    const coleta = p.precos[comb]?.coleta ?? Object.values(p.precos)[0]?.coleta ?? '';
    return {
      id: p.id,
      nome: p.nome,
      bandeira: p.bandeira,
      endereco: p.endereco,
      cidade,
      cnpjTexto: fmtCnpj(p.id),
      coletaTexto: coleta ? `Coletado pela ANP em ${fmtData(coleta)}` : '',
      avisoLocal: AVISO_LOCAL[p.qualidade] ?? '',
      mediaTexto: media !== undefined ? `Média em ${cidade}: ${fmtPreco(media)}` : '',
      rotaUrl: `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lon}&travelmode=driving`,
      linhas,
      encontrado: true,
    };
  },

  // A wake do vigia: decide se há aviso desta semana e grava a semana avaliada.
  checkWatch: async ([lat, lon, comb, raioKm, economiaMin, favoritos, alertaSemana, alertaFavoritos], _store, storage): Promise<Result<'checkWatch'>> => {
    const { index, postos } = await semana();
    const estado = await lerEstado(storage);
    const lista: PostoVigia[] = postos.map(({ p }) => paraPostoVigia(index, p, distanciaKm(lat, lon, p.lat, p.lon)));
    const entrada: EntradaVigia = {
      semanaFim: index.semana.fim,
      comb,
      raioKm,
      economiaMin,
      favoritos,
      alertaSemana,
      alertaFavoritos,
      postos: lista,
      media: (cidadeId, c) => mediaDaCidade(index, cidadeId, c),
      estado,
    };
    const saida = decidirVigia(entrada);
    await gravarEstado(storage, { ...estado, ultimaSemanaAvaliada: saida.ultimaSemanaAvaliada });
    return { mostrar: saida.mostrar, titulo: saida.titulo, corpo: saida.corpo, tag: saida.tag, rota: saida.rota };
  },

  // As cercas de "passar perto": os postos baratos do raio, pelos mesmos dados da lista.
  planFences: async ([lat, lon, comb, raioKm, economiaMin, ligado]): Promise<Result<'planFences'>> => {
    if (!ligado) return [];
    const { index, postos } = await semana();
    return planejarCercas(
      postos.map(({ p }) => ({
        id: p.id,
        lat: p.lat,
        lon: p.lon,
        qualidade: p.qualidade,
        distanciaKm: distanciaKm(lat, lon, p.lat, p.lon),
        preco: p.precos[comb]?.v,
        media: mediaDaCidade(index, p.cidade, comb),
      })),
      raioKm,
      economiaMin,
    );
  },

  // Entrou numa cerca: decide o aviso e grava o que já foi avisado.
  onFence: async ([nome, quandoMs, comb, economiaMin], _store, storage): Promise<Result<'onFence'>> => {
    const { index, postos } = await semana();
    const estado = await lerEstado(storage);
    const cnpj = nome.replace(/^posto:/, '');
    const achado = postos.find((x) => x.p.id === cnpj);
    const saida = decidirCerca({
      nome,
      quandoMs,
      semanaFim: index.semana.fim,
      comb,
      economiaMin,
      posto: achado ? paraPostoVigia(index, achado.p, 0) : null,
      media: achado ? mediaDaCidade(index, achado.p.cidade, comb) : undefined,
      estado,
    });
    await gravarEstado(storage, saida.estado);
    return { mostrar: saida.mostrar, titulo: saida.titulo, corpo: saida.corpo, tag: saida.tag, rota: saida.rota };
  },
};

export const answer: Answer = (source, args, store, storage, native) => sources[source](args, store, storage, native);
