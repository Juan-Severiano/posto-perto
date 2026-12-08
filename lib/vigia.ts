// Regra dos alertas: semana nova, favorito que baixou, passar perto de um posto barato.
// Funções puras: sem rede, sem relógio, sem storage. O app.ts junta os dados e grava o estado.
// Ver .spec/06-vigia-alertas.md.
import { femininoComb, fmtDistancia, fmtPreco, ROTULO } from './texto';

export type PostoVigia = {
  id: string;
  nome: string;
  cidadeId: string;
  cidadeNome: string;
  distanciaKm: number;
  precos: Record<string, { v: number; ant: number | null }>;
};

export type EstadoVigia = { ultimaSemanaAvaliada: string };

export type EntradaVigia = {
  semanaFim: string;
  comb: string;
  raioKm: number;
  economiaMin: number;
  favoritos: string[];
  alertaSemana: boolean;
  alertaFavoritos: boolean;
  postos: PostoVigia[];
  media: (cidadeId: string, comb: string) => number | undefined;
  estado: EstadoVigia;
};

export type SaidaVigia = {
  mostrar: boolean;
  titulo: string;
  corpo: string;
  tag: string;
  rota: string;
  ultimaSemanaAvaliada: string;
};

const EPS_ECONOMIA = 0.0005; // tolerância de arredondamento no limiar da economia mínima
const QUEDA_MINIMA = 0.01; // favorito precisa cair pelo menos R$ 0,01

type Semana = { posto: PostoVigia; preco: number; media: number; economia: number; km: number };
type Queda = { posto: PostoVigia; v: number; ant: number; queda: number };

function melhorDaSemana(e: EntradaVigia): Semana | null {
  let melhor: Semana | null = null;
  for (const p of e.postos) {
    if (p.distanciaKm > e.raioKm) continue;
    const pr = p.precos[e.comb];
    if (!pr) continue;
    const media = e.media(p.cidadeId, e.comb);
    if (media === undefined) continue;
    const economia = media - pr.v;
    const cand: Semana = { posto: p, preco: pr.v, media, economia, km: p.distanciaKm };
    if (
      melhor === null ||
      cand.preco < melhor.preco ||
      (cand.preco === melhor.preco && cand.km < melhor.km)
    ) {
      melhor = cand;
    }
  }
  if (melhor === null || melhor.economia < e.economiaMin - EPS_ECONOMIA) return null;
  return melhor;
}

function favoritosQueCairam(e: EntradaVigia): Queda[] {
  const saida: Queda[] = [];
  for (const id of e.favoritos) {
    const p = e.postos.find((x) => x.id === id);
    const pr = p?.precos[e.comb];
    if (!p || !pr || pr.ant === null) continue;
    if (pr.v <= pr.ant - QUEDA_MINIMA) saida.push({ posto: p, v: pr.v, ant: pr.ant, queda: pr.ant - pr.v });
  }
  return saida.sort((a, b) => b.queda - a.queda);
}

function listaDeNomes(quedas: Queda[]): string {
  const ate3 = quedas.slice(0, 3).map((q) => `${q.posto.nome} (${fmtPreco(q.v)})`);
  const resto = quedas.length - ate3.length;
  if (ate3.length === 1) return ate3[0] + (resto > 0 ? ` e mais ${resto}` : '');
  const ultimo = ate3.pop();
  return `${ate3.join(', ')} e ${ultimo}` + (resto > 0 ? ` e mais ${resto}` : '');
}

function textoDaSemana(e: EntradaVigia, s: Semana): { titulo: string; corpo: string } {
  const rotulo = ROTULO[e.comb] ?? e.comb;
  const titulo = `${rotulo} ${femininoComb(e.comb) ? 'mais barata' : 'mais barato'} perto de você`;
  const corpo = `${fmtPreco(s.preco)} no ${s.posto.nome}, a ${fmtDistancia(s.km)}: ${fmtPreco(s.economia)} abaixo da média de ${s.posto.cidadeNome}.`;
  return { titulo, corpo };
}

export function decidirVigia(e: EntradaVigia): SaidaVigia {
  const vazio = { mostrar: false, titulo: '', corpo: '', tag: '', rota: '' };
  if (e.semanaFim === e.estado.ultimaSemanaAvaliada) {
    return { ...vazio, ultimaSemanaAvaliada: e.estado.ultimaSemanaAvaliada };
  }
  const ultima = e.semanaFim;
  const semana = e.alertaSemana ? melhorDaSemana(e) : null;
  const quedas = e.alertaFavoritos ? favoritosQueCairam(e) : [];

  if (!semana && quedas.length === 0) return { ...vazio, ultimaSemanaAvaliada: ultima };

  const rotaSemana = semana ? `/posto/${semana.posto.id}` : '';
  if (semana && quedas.length === 0) {
    const t = textoDaSemana(e, semana);
    return { mostrar: true, ...t, tag: `semana-${ultima}`, rota: rotaSemana, ultimaSemanaAvaliada: ultima };
  }
  if (!semana && quedas.length === 1) {
    const q = quedas[0];
    const rotulo = ROTULO[e.comb] ?? e.comb;
    return {
      mostrar: true,
      titulo: `${q.posto.nome} baixou o preço`,
      corpo: `${rotulo} de ${fmtPreco(q.ant)} para ${fmtPreco(q.v)}.`,
      tag: `favorito-${q.posto.id}-${ultima}`,
      rota: `/posto/${q.posto.id}`,
      ultimaSemanaAvaliada: ultima,
    };
  }
  if (!semana) {
    return {
      mostrar: true,
      titulo: `${quedas.length} favoritos baixaram o preço`,
      corpo: listaDeNomes(quedas) + '.',
      tag: `favoritos-${ultima}`,
      rota: '/alertas',
      ultimaSemanaAvaliada: ultima,
    };
  }
  // semana nova e favoritos no mesmo aviso: a semana vem primeiro, o favorito como "também"
  const t = textoDaSemana(e, semana);
  const q = quedas[0];
  return {
    mostrar: true,
    titulo: t.titulo,
    corpo: `${t.corpo} Também: ${q.posto.nome} baixou para ${fmtPreco(q.v)}.`,
    tag: `semana-${ultima}`,
    rota: rotaSemana,
    ultimaSemanaAvaliada: ultima,
  };
}

// --- Passar perto (geofence) ---

export const RAIO_CERCA_M = 300;
export const LIMITE_CERCAS = 15; // iOS aceita 20 regiões por app; deixa folga
export const LIMITE_AVISOS_DIA = 3;
// Qualidades de localização boas o bastante para uma cerca de 300 m. Bairro e cidade ficam de fora.
const QUALIDADES_CERCA = new Set(['manual', 'posto_osm', 'endereco', 'rua']);
// Ceará não tem horário de verão: o dia local é UTC-3 o ano todo.
const FUSO_CEARA_MS = -3 * 60 * 60 * 1000;

// Mesmos nomes e campos do Geofence de @exact/geofencing, para a cerca ir direto para addGeofence.
export type CercaPlano = { name: string; latitude: number; longitude: number; radius: number };

export type PostoCerca = {
  id: string;
  lat: number;
  lon: number;
  qualidade: string;
  distanciaKm: number;
  preco: number | undefined;
  media: number | undefined;
};

type PostoComPreco = PostoCerca & { preco: number; media: number };

// Os postos mais baratos, com economia mínima, dentro do raio: até LIMITE_CERCAS cercas.
export function planejarCercas(postos: PostoCerca[], raioKm: number, economiaMin: number): CercaPlano[] {
  return postos
    .filter((p): p is PostoComPreco =>
      p.distanciaKm <= raioKm &&
      QUALIDADES_CERCA.has(p.qualidade) &&
      p.preco !== undefined &&
      p.media !== undefined &&
      p.media - p.preco >= economiaMin - EPS_ECONOMIA)
    .sort((a, b) => a.preco - b.preco || a.distanciaKm - b.distanciaKm)
    .slice(0, LIMITE_CERCAS)
    .map((p) => ({ name: `posto:${p.id}`, latitude: p.lat, longitude: p.lon, radius: RAIO_CERCA_M }));
}

export type EstadoCerca = EstadoVigia & {
  cercasAvisadas: Record<string, string>; // CNPJ -> semana do último aviso desse posto
  dia: string; // dia local (AAAA-MM-DD) do último aviso de cerca
  avisosNoDia: number;
};

export type EntradaCerca = {
  nome: string; // "posto:<CNPJ>", o nome da cerca
  quandoMs: number; // horário da entrada, em ms desde a época (timestamp do evento)
  semanaFim: string;
  comb: string;
  economiaMin: number;
  posto: PostoVigia | null;
  media: number | undefined;
  estado: EstadoCerca;
};

export type SaidaCerca = {
  mostrar: boolean;
  titulo: string;
  corpo: string;
  tag: string;
  rota: string;
  estado: EstadoCerca;
};

export function diaLocal(quandoMs: number): string {
  return new Date(quandoMs + FUSO_CEARA_MS).toISOString().slice(0, 10);
}

// Entrou numa cerca: avisa se o posto ainda está barato nesta semana, uma vez por semana
// e até LIMITE_AVISOS_DIA avisos por dia.
export function decidirCerca(e: EntradaCerca): SaidaCerca {
  const cnpj = e.nome.replace(/^posto:/, '');
  const semAviso = (estado: EstadoCerca): SaidaCerca => ({ mostrar: false, titulo: '', corpo: '', tag: '', rota: '', estado });
  const estado = e.estado;
  if (estado.cercasAvisadas[cnpj] === e.semanaFim) return semAviso(estado);

  const dia = diaLocal(e.quandoMs);
  const avisosHoje = estado.dia === dia ? estado.avisosNoDia : 0;
  if (avisosHoje >= LIMITE_AVISOS_DIA) return semAviso(estado);

  const pr = e.posto?.precos[e.comb];
  if (!e.posto || !pr || e.media === undefined) return semAviso(estado);
  const economia = e.media - pr.v;
  if (economia < e.economiaMin - EPS_ECONOMIA) return semAviso(estado);

  const rotulo = ROTULO[e.comb] ?? e.comb;
  // Guarda só os avisos desta semana: a semana anterior não precisa mais ser lembrada.
  const cercasAvisadas = Object.fromEntries(
    Object.entries({ ...estado.cercasAvisadas, [cnpj]: e.semanaFim }).filter(([, semana]) => semana === e.semanaFim),
  );
  return {
    mostrar: true,
    titulo: 'Posto barato aqui perto',
    corpo: `${e.posto.nome}: ${rotulo} ${fmtPreco(pr.v)}, ${fmtPreco(economia)} abaixo da média de ${e.posto.cidadeNome}.`,
    tag: `perto-${cnpj}`,
    rota: `/posto/${cnpj}`,
    estado: { ultimaSemanaAvaliada: estado.ultimaSemanaAvaliada, cercasAvisadas, dia, avisosNoDia: avisosHoje + 1 },
  };
}
