import { describe, expect, test } from 'bun:test';
import {
  decidirCerca,
  decidirVigia,
  diaLocal,
  planejarCercas,
  type EntradaCerca,
  type EntradaVigia,
  type PostoCerca,
  type PostoVigia,
} from './lib/vigia';
import { abaixoDaMedia, fmtCnpj, fmtDistancia, fmtPreco } from './lib/texto';

const posto = (over: Partial<PostoVigia> & { id: string; gas: number; ant?: number | null; km?: number }): PostoVigia => ({
  id: over.id,
  nome: over.nome ?? `Posto ${over.id}`,
  cidadeId: over.cidadeId ?? 'fortaleza-ce',
  cidadeNome: over.cidadeNome ?? 'Fortaleza',
  distanciaKm: over.km ?? 2,
  precos: { gasolina: { v: over.gas, ant: over.ant === undefined ? over.gas : over.ant } },
});

const base = (over: Partial<EntradaVigia> = {}): EntradaVigia => ({
  semanaFim: '2026-12-05',
  comb: 'gasolina',
  raioKm: 10,
  economiaMin: 0.1,
  favoritos: [],
  alertaSemana: true,
  alertaFavoritos: true,
  postos: [
    posto({ id: 'A', gas: 6.59, ant: 6.59, nome: 'Posto Benfica', km: 2.3 }),
    posto({ id: 'B', gas: 6.85, km: 1 }),
  ],
  media: () => 6.9,
  estado: { ultimaSemanaAvaliada: '2026-11-28' },
  ...over,
});

describe('semana nova', () => {
  test('avisa o mais barato quando a economia passa do mínimo', () => {
    const r = decidirVigia(base());
    expect(r.mostrar).toBe(true);
    expect(r.titulo).toBe('Gasolina mais barata perto de você');
    expect(r.corpo).toBe('R$ 6,59 no Posto Benfica, a 2,3 km: R$ 0,31 abaixo da média de Fortaleza.');
    expect(r.rota).toBe('/posto/A');
    expect(r.tag).toBe('semana-2026-12-05');
    expect(r.ultimaSemanaAvaliada).toBe('2026-12-05');
  });

  test('economia abaixo do mínimo não avisa, mas a semana conta como avaliada', () => {
    const r = decidirVigia(base({ media: () => 6.6 }));
    expect(r.mostrar).toBe(false);
    expect(r.ultimaSemanaAvaliada).toBe('2026-12-05');
  });

  test('exatamente no mínimo avisa (tolerância de arredondamento)', () => {
    const r = decidirVigia(base({ media: () => 6.69, economiaMin: 0.1 }));
    expect(r.mostrar).toBe(true);
  });

  test('a mesma semana não avisa de novo', () => {
    const r = decidirVigia(base({ estado: { ultimaSemanaAvaliada: '2026-12-05' } }));
    expect(r.mostrar).toBe(false);
  });

  test('posto fora do raio não conta', () => {
    const r = decidirVigia(base({ raioKm: 1, postos: [posto({ id: 'A', gas: 6.5, km: 3 })] }));
    expect(r.mostrar).toBe(false);
  });

  test('com o alerta desligado, a semana não avisa', () => {
    const r = decidirVigia(base({ alertaSemana: false, alertaFavoritos: false }));
    expect(r.mostrar).toBe(false);
  });

  test('empate de preço: vence o posto mais perto', () => {
    const r = decidirVigia(base({
      postos: [posto({ id: 'longe', gas: 6.5, km: 8 }), posto({ id: 'perto', gas: 6.5, km: 1 })],
    }));
    expect(r.rota).toBe('/posto/perto');
  });
});

describe('favoritos que baixaram', () => {
  test('um favorito que caiu R$ 0,10 vira aviso próprio', () => {
    const r = decidirVigia(base({
      alertaSemana: false,
      favoritos: ['C'],
      postos: [posto({ id: 'C', gas: 6.69, ant: 6.79, nome: 'Posto Centro' })],
    }));
    expect(r.mostrar).toBe(true);
    expect(r.titulo).toBe('Posto Centro baixou o preço');
    expect(r.corpo).toBe('Gasolina de R$ 6,79 para R$ 6,69.');
    expect(r.rota).toBe('/posto/C');
  });

  test('queda de R$ 0,005 não conta (mínimo de R$ 0,01)', () => {
    const r = decidirVigia(base({
      alertaSemana: false,
      favoritos: ['C'],
      postos: [posto({ id: 'C', gas: 6.785, ant: 6.79 })],
    }));
    expect(r.mostrar).toBe(false);
  });

  test('favorito sem preço da semana anterior não conta', () => {
    const r = decidirVigia(base({
      alertaSemana: false,
      favoritos: ['C'],
      postos: [posto({ id: 'C', gas: 6.5, ant: null })],
    }));
    expect(r.mostrar).toBe(false);
  });

  test('dois ou mais favoritos: lista até três nomes, depois "e mais"', () => {
    const r = decidirVigia(base({
      alertaSemana: false,
      favoritos: ['P', 'Q', 'R', 'S'],
      postos: [
        posto({ id: 'P', gas: 6.5, ant: 6.7, nome: 'Alfa' }),
        posto({ id: 'Q', gas: 6.6, ant: 6.8, nome: 'Beta' }),
        posto({ id: 'R', gas: 6.7, ant: 6.9, nome: 'Gama' }),
        posto({ id: 'S', gas: 6.8, ant: 7.0, nome: 'Delta' }),
      ],
    }));
    expect(r.titulo).toBe('4 favoritos baixaram o preço');
    expect(r.corpo).toBe('Alfa (R$ 6,50), Beta (R$ 6,60) e Gama (R$ 6,70) e mais 1.');
    expect(r.rota).toBe('/alertas');
  });

  test('semana nova e favorito no mesmo aviso: a semana vem primeiro', () => {
    const r = decidirVigia(base({
      favoritos: ['C'],
      postos: [
        posto({ id: 'A', gas: 6.59, ant: 6.59, nome: 'Posto Benfica', km: 2.3 }),
        posto({ id: 'C', gas: 6.71, ant: 6.95, nome: 'Posto Centro', km: 1 }),
      ],
    }));
    expect(r.titulo).toBe('Gasolina mais barata perto de você');
    expect(r.corpo.endsWith('Também: Posto Centro baixou para R$ 6,71.')).toBe(true);
    expect(r.rota).toBe('/posto/A');
  });
});

describe('textos auxiliares', () => {
  test('preço, distância, CNPJ e média', () => {
    expect(fmtPreco(6.59)).toBe('R$ 6,59');
    expect(fmtDistancia(0.85)).toBe('850 m');
    expect(fmtDistancia(2.3)).toBe('2,3 km');
    expect(fmtDistancia(34.4)).toBe('34 km');
    expect(fmtCnpj('00198451000185')).toBe('00.198.451/0001-85');
    expect(abaixoDaMedia(6.9, 6.59)).toBe('R$ 0,31 abaixo da média');
    expect(abaixoDaMedia(6.5, 6.59)).toBe('R$ 0,09 acima da média');
    expect(abaixoDaMedia(undefined, 6.59)).toBe('');
  });
});

const pc = (over: Partial<PostoCerca> & { id: string }): PostoCerca => ({
  lat: -3.73,
  lon: -38.52,
  qualidade: 'posto_osm',
  distanciaKm: 1,
  preco: 6.5,
  media: 6.9,
  ...over,
});

describe('cercas: quais postos vigiar', () => {
  test('pega só os postos baratos do raio, com economia mínima e localização boa', () => {
    const cercas = planejarCercas(
      [
        pc({ id: 'A' }),
        pc({ id: 'B', preco: 6.85 }), // economia de R$ 0,05: abaixo de R$ 0,10
        pc({ id: 'C', qualidade: 'cidade' }), // localização fraca demais
        pc({ id: 'D', distanciaKm: 12 }), // fora do raio de 10 km
        pc({ id: 'E', media: undefined }), // sem média da cidade
        pc({ id: 'F', preco: undefined }), // sem preço desse combustível
      ],
      10,
      0.1,
    );
    expect(cercas).toEqual([{ name: 'posto:A', latitude: -3.73, longitude: -38.52, radius: 300 }]);
  });

  test('ordena por preço e para em 15 cercas', () => {
    const postos = Array.from({ length: 20 }, (_, i) => pc({ id: `P${i}`, preco: 6 + i / 100 }));
    const cercas = planejarCercas(postos, 10, 0.1);
    expect(cercas).toHaveLength(15);
    expect(cercas[0].name).toBe('posto:P0');
    expect(cercas[14].name).toBe('posto:P14');
  });
});

const cerca = (over: Partial<EntradaCerca> = {}): EntradaCerca => ({
  nome: 'posto:08286434000292',
  quandoMs: Date.UTC(2026, 11, 6, 12, 0), // 09:00 em Fortaleza, dia 06/12
  semanaFim: '2026-12-05',
  comb: 'gasolina',
  economiaMin: 0.1,
  posto: {
    id: '08286434000292',
    nome: 'Posto Centro',
    cidadeId: 'fortaleza-ce',
    cidadeNome: 'Fortaleza',
    distanciaKm: 0.2,
    precos: { gasolina: { v: 6.77, ant: 6.89 } },
  },
  media: 6.9,
  estado: { ultimaSemanaAvaliada: '2026-11-28', cercasAvisadas: {}, dia: '', avisosNoDia: 0 },
  ...over,
});

describe('cercas: passar perto', () => {
  test('avisa o posto barato na primeira entrada da semana', () => {
    const r = decidirCerca(cerca());
    expect(r.mostrar).toBe(true);
    expect(r.titulo).toBe('Posto barato aqui perto');
    expect(r.corpo).toBe('Posto Centro: Gasolina R$ 6,77, R$ 0,13 abaixo da média de Fortaleza.');
    expect(r.rota).toBe('/posto/08286434000292');
    expect(r.tag).toBe('perto-08286434000292');
    expect(r.estado.cercasAvisadas).toEqual({ '08286434000292': '2026-12-05' });
    expect(r.estado.dia).toBe('2026-12-06');
    expect(r.estado.avisosNoDia).toBe(1);
  });

  test('o mesmo posto não avisa de novo na semana', () => {
    const r = decidirCerca(cerca({
      estado: { ultimaSemanaAvaliada: '2026-11-28', cercasAvisadas: { '08286434000292': '2026-12-05' }, dia: '', avisosNoDia: 0 },
    }));
    expect(r.mostrar).toBe(false);
  });

  test('no máximo três avisos por dia', () => {
    const doDia = (avisosNoDia: number, posto = '08286434000292') => decidirCerca(cerca({
      nome: `posto:${posto}`,
      posto: { ...cerca().posto!, id: posto },
      estado: { ultimaSemanaAvaliada: '2026-11-28', cercasAvisadas: {}, dia: '2026-12-06', avisosNoDia },
    }));
    expect(doDia(2).mostrar).toBe(true);
    expect(doDia(2).estado.avisosNoDia).toBe(3);
    expect(doDia(3).mostrar).toBe(false);
  });

  test('um dia novo zera a contagem', () => {
    const r = decidirCerca(cerca({
      estado: { ultimaSemanaAvaliada: '2026-11-28', cercasAvisadas: {}, dia: '2026-12-05', avisosNoDia: 3 },
    }));
    expect(r.mostrar).toBe(true);
    expect(r.estado.dia).toBe('2026-12-06');
    expect(r.estado.avisosNoDia).toBe(1);
  });

  test('economia abaixo do mínimo, posto sumido ou média desconhecida não avisam', () => {
    expect(decidirCerca(cerca({ media: 6.8 })).mostrar).toBe(false);
    expect(decidirCerca(cerca({ posto: null })).mostrar).toBe(false);
    expect(decidirCerca(cerca({ media: undefined })).mostrar).toBe(false);
  });

  test('semana nova descarta os avisos de semanas anteriores', () => {
    const r = decidirCerca(cerca({
      estado: { ultimaSemanaAvaliada: '2026-11-28', cercasAvisadas: { '11111111000101': '2026-11-28' }, dia: '', avisosNoDia: 0 },
    }));
    expect(r.estado.cercasAvisadas).toEqual({ '08286434000292': '2026-12-05' });
  });

  test('o dia é o de Fortaleza, UTC-3', () => {
    expect(diaLocal(Date.UTC(2026, 11, 6, 2, 30))).toBe('2026-12-05');
    expect(diaLocal(Date.UTC(2026, 11, 6, 3, 30))).toBe('2026-12-06');
  });
});
