// Formatação para a tela e para as notificações. Puro: sem rede, sem relógio.

export const ROTULO: Record<string, string> = {
  gasolina: 'Gasolina',
  gasolina_aditivada: 'Gasolina aditivada',
  etanol: 'Etanol',
  diesel_s10: 'Diesel S10',
  diesel_s500: 'Diesel S500',
  gnv: 'GNV',
};

export const fmtPreco = (v: number) => `R$ ${v.toFixed(2).replace('.', ',')}`;

export const fmtDistancia = (km: number) =>
  km < 1 ? `${Math.round(km * 1000)} m` : km < 20 ? `${km.toFixed(1).replace('.', ',')} km` : `${Math.round(km)} km`;

export const fmtData = (iso: string) => {
  const [a, m, d] = iso.split('-');
  return `${d}/${m}/${a}`;
};

export const fmtCnpj = (c: string) => c.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5');

// "gasolina" e "gasolina aditivada" são femininas; o resto é masculino.
export const femininoComb = (comb: string) => comb === 'gasolina' || comb === 'gasolina_aditivada';

export function abaixoDaMedia(media: number | undefined, preco: number): string {
  if (media === undefined) return '';
  const diff = media - preco;
  if (diff >= 0.005) return `${fmtPreco(diff)} abaixo da média`;
  if (diff <= -0.005) return `${fmtPreco(-diff)} acima da média`;
  return 'na média';
}
