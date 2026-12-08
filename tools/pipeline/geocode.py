"""Coordenadas dos postos, com encaixe no posto do OpenStreetMap.

Duas fontes com a mesma interface:
- PhotonGeocoder: Photon (local ou público), sem limite de taxa;
- NominatimGeocoder: Nominatim e Overpass públicos, 1 requisição por segundo.

A decisão de qual posto do OSM é o certo fica em escolher_posto_osm, função
pura e testada. Ver .spec/03-pipeline.md, seção "Geocodificação".
"""
import hashlib
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import NamedTuple, Optional

import config
from normalize import chave


class Ponto(NamedTuple):
    lat: float
    lon: float
    tipo: str  # house | street | district | city


class PostoOsm(NamedTuple):
    lat: float
    lon: float
    nome: str
    marca: str
    osm_id: str


TIPOS_ACEITOS = {"house", "street", "district", "locality", "city"}
PRIORIDADE_TIPO = {"house": 0, "street": 1, "district": 2, "locality": 3, "city": 3}


def distancia_m(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    raio = 6371000.0
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp = p2 - p1
    dl = math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * raio * math.asin(math.sqrt(h))


def _get_json(url: str):
    ultimo = None
    for i in range(config.TENTATIVAS):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
            with urllib.request.urlopen(req, timeout=config.TIMEOUT_S) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as e:
            ultimo = e
            if i < config.TENTATIVAS - 1:
                time.sleep(config.ESPERAS_S[min(i, len(config.ESPERAS_S) - 1)])
    raise RuntimeError(f"falha em {url}: {ultimo}")


def _tokens(texto: str) -> set:
    return {t for t in re.split(r"\W+", chave(texto)) if t}


def _tokens_da_via(rua: str) -> list:
    return [t for t in re.split(r"\W+", chave(rua))
            if t and t not in config.PALAVRAS_DE_VIA and not t.isdigit()]


def _mesma_cidade(props: dict, cidade: str, uf_nome: str) -> bool:
    if chave(props.get("state") or "") != chave(uf_nome):
        return False
    alvo = chave(cidade)
    nomes = {chave(props.get(k) or "") for k in ("city", "county", "locality", "district")}
    if props.get("type") in ("city", "locality", "district"):
        nomes.add(chave(props.get("name") or ""))
    return alvo in nomes


def _mesma_rua(rua: str, props: dict) -> bool:
    via = chave(props.get("street") or props.get("name") or "")
    toks = _tokens_da_via(rua)
    return bool(toks) and all(t in via for t in toks)


def escolher_endereco(features: list, rua: str, numero: str, cidade: str, uf_nome: str) -> Optional[Ponto]:
    melhor = None
    for f in features:
        p = f.get("properties", {})
        tipo = p.get("type")
        if tipo not in ("house", "street") or not _mesma_cidade(p, cidade, uf_nome):
            continue
        if not _mesma_rua(rua, p):
            continue
        if tipo == "house" and numero and p.get("housenumber") and chave(p["housenumber"]) != chave(numero):
            tipo = "street"
        ordem = PRIORIDADE_TIPO[tipo]
        if melhor is None or ordem < melhor[0]:
            lon, lat = f["geometry"]["coordinates"]
            melhor = (ordem, Ponto(lat, lon, tipo))
    return melhor[1] if melhor else None


def escolher_lugar(features: list, texto: str, cidade: str, uf_nome: str, tipos: tuple) -> Optional[Ponto]:
    """Bairro (tipo district) ou centro da cidade (tipo city). Nome precisa bater."""
    melhor = None
    for f in features:
        p = f.get("properties", {})
        tipo = p.get("type")
        if tipo not in tipos or not _mesma_cidade(p, cidade, uf_nome):
            continue
        nome = chave(p.get("name") or "")
        if tipo == "district" and nome != chave(texto):
            continue
        if tipo in ("city", "locality") and nome != chave(cidade):
            continue
        ordem = tipos.index(tipo)
        if melhor is None or ordem < melhor[0]:
            lon, lat = f["geometry"]["coordinates"]
            melhor = (ordem, Ponto(lat, lon, tipo))
    return melhor[1] if melhor else None


def escolher_posto_osm(ponto: Ponto, candidatos: list, nome_posto: str, bandeira: str) -> Optional[PostoOsm]:
    """Posto do OSM que corresponde ao posto da ANP, ou None.

    Regra: só dentro do raio do tipo de localização; pontua marca (+3),
    palavras do nome (+1 cada) e distância (-1 a cada 100 m); aceita se
    chegar a 1. Exceção: casa exata com um único posto a até 80 m.
    """
    raio = config.RAIO_POSTO_M.get(ponto.tipo)
    if raio is None or not candidatos:
        return None
    perto = []
    for c in candidatos:
        d = distancia_m(ponto.lat, ponto.lon, c.lat, c.lon)
        if d <= raio:
            perto.append((d, c))
    if not perto:
        return None

    apelidos = {chave(a) for a in config.APELIDOS_BANDEIRA.get(bandeira, [])}
    tokens_nome = {t for t in _tokens(nome_posto)
                   if t not in config.PALAVRAS_GENERICAS and len(t) > 2}

    def pontuacao(d: float, c: PostoOsm) -> float:
        tok_osm = _tokens(c.marca + " " + c.nome)
        s = config.PONTOS_MARCA if apelidos & tok_osm else 0.0
        s += sum(1 for t in tokens_nome if t in tok_osm)
        return s - d / 100 * config.PENALIDADE_POR_100M

    melhor_d, melhor = max(perto, key=lambda dc: pontuacao(*dc))
    if pontuacao(melhor_d, melhor) >= config.PONTUACAO_MINIMA:
        return melhor
    if ponto.tipo == "house":
        perto_casa = [c for d, c in perto if d <= config.RAIO_CASA_EXATA_M]
        if len(perto_casa) == 1:
            return perto_casa[0]
    return None


def hash_endereco(rua: str, numero: str, bairro: str, cidade: str, uf: str) -> str:
    bruto = "|".join([rua, numero, bairro, cidade, uf])
    return hashlib.sha1(bruto.encode("utf-8")).hexdigest()[:16]


QUALIDADE_POR_TIPO = {"house": "endereco", "street": "rua", "district": "bairro", "city": "cidade"}


class PhotonGeocoder:
    fonte = "photon"

    def __init__(self, base_url: str):
        self.base = base_url.rstrip("/")

    def _busca(self, q: str, **extra) -> list:
        params = {"q": q, "limit": 8}
        params.update(extra)
        data = _get_json(f"{self.base}/api?{urllib.parse.urlencode(params)}")
        return data.get("features", [])

    def endereco(self, rua: str, numero: str, cidade: str, uf: str) -> Optional[Ponto]:
        uf_nome = config.UF_NOME[uf]
        q = ", ".join(x for x in [rua, numero, cidade, uf_nome] if x)
        return escolher_endereco(self._busca(q), rua, numero, cidade, uf_nome)

    def lugar(self, texto: str, cidade: str, uf: str, tipos: tuple) -> Optional[Ponto]:
        uf_nome = config.UF_NOME[uf]
        return escolher_lugar(self._busca(f"{texto}, {cidade}, {uf_nome}"), texto, cidade, uf_nome, tipos)

    def postos_perto(self, nome: str, ponto: Ponto) -> list:
        """Postos de combustível do OSM perto do ponto: pelo nome da ANP e por "posto".

        Busca de nome com viés de localização: uma busca por bbox da cidade
        saturava o limite em Fortaleza (ver .spec/03-pipeline.md).
        """
        achados = {}
        for consulta in (nome, "posto"):
            if not consulta:
                continue
            feats = self._busca(consulta, osm_tag="amenity:fuel", lat=ponto.lat, lon=ponto.lon,
                                limit=config.LIMITE_BUSCA_OSM)
            for f in feats:
                p = f.get("properties", {})
                if p.get("osm_value") != "fuel":
                    continue
                lon, lat = f["geometry"]["coordinates"]
                oid = f"{p.get('osm_type', '')}{p.get('osm_id', '')}"
                achados[oid] = PostoOsm(lat, lon, p.get("name") or "", p.get("brand") or "", oid)
        return list(achados.values())


class NominatimGeocoder:
    """Serviços públicos. Respeita 1 requisição por segundo."""
    fonte = "nominatim"
    _ultimo = 0.0

    def _pausa(self) -> None:
        espera = config.PAUSA_NOMINATIM_S - (time.monotonic() - NominatimGeocoder._ultimo)
        if espera > 0:
            time.sleep(espera)
        NominatimGeocoder._ultimo = time.monotonic()

    def _nominatim(self, **params) -> list:
        self._pausa()
        params.update({"format": "jsonv2", "addressdetails": 1, "limit": 3, "countrycodes": "br"})
        return _get_json(f"{config.NOMINATIM_URL}?{urllib.parse.urlencode(params)}") or []

    @staticmethod
    def _para_feature(item: dict) -> dict:
        tipo_addr = item.get("addresstype") or ""
        if tipo_addr in ("house", "building") and item.get("address", {}).get("house_number"):
            tipo = "house"
        elif tipo_addr in ("road", "street", "highway"):
            tipo = "street"
        elif tipo_addr in ("suburb", "neighbourhood", "quarter"):
            tipo = "district"
        elif tipo_addr in ("city", "town", "village", "municipality"):
            tipo = "city"
        else:
            tipo = "street" if item.get("class") == "highway" else tipo_addr
        addr = item.get("address", {})
        cidade = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or ""
        return {"type": tipo, "geometry": {"coordinates": [float(item["lon"]), float(item["lat"])]},
                "properties": {"type": tipo, "name": item.get("name") or addr.get(tipo_addr, ""),
                               "street": addr.get("road", ""), "housenumber": addr.get("house_number", ""),
                               "city": cidade, "state": addr.get("state", ""),
                               "county": addr.get("county", "")}}

    def endereco(self, rua: str, numero: str, cidade: str, uf: str) -> Optional[Ponto]:
        uf_nome = config.UF_NOME[uf]
        itens = self._nominatim(street=f"{numero} {rua}".strip(), city=cidade, state=uf_nome, country="Brasil")
        return escolher_endereco([self._para_feature(i) for i in itens], rua, numero, cidade, uf_nome)

    def lugar(self, texto: str, cidade: str, uf: str, tipos: tuple) -> Optional[Ponto]:
        uf_nome = config.UF_NOME[uf]
        itens = self._nominatim(q=f"{texto}, {cidade}, {uf_nome}, Brasil")
        return escolher_lugar([self._para_feature(i) for i in itens], texto, cidade, uf_nome, tipos)

    def postos_perto(self, nome: str, ponto: Ponto) -> list:
        if getattr(self, "_overpass_indisponivel", False):
            return []
        consulta = (f'[out:json][timeout:60];nwr["amenity"="fuel"]'
                    f"(around:{config.RAIO_BUSCA_OSM_M},{ponto.lat},{ponto.lon});out center tags;")
        self._pausa()
        req = urllib.request.Request(config.OVERPASS_URL, data=urllib.parse.urlencode({"data": consulta}).encode(),
                                     headers={"User-Agent": config.USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                dados = json.loads(r.read().decode("utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            # O Overpass só refina a coordenada do endereço; sua indisponibilidade
            # não deve impedir a publicação de uma semana inteira de preços.
            self._overpass_indisponivel = True
            print(f"aviso: Overpass indisponível; mantendo coordenadas de endereço ({e})", file=sys.stderr)
            return []
        saida = []
        for el in dados.get("elements", []):
            ponto = el if "lat" in el else el.get("center")
            if not ponto:
                continue
            tags = el.get("tags", {})
            saida.append(PostoOsm(ponto["lat"], ponto["lon"], tags.get("name", ""),
                                  tags.get("brand", ""), f"{el['type']}{el['id']}"))
        return saida


def localizar(posto: dict, geocoder, cache: dict, centros: dict, overrides: dict, hoje: str) -> dict:
    """Coordenada de um posto: override, cache, endereço, bairro, cidade, ou OSM.

    cache e centros são mutados.
    """
    cnpj = posto["cnpj"]
    if cnpj in overrides:
        o = overrides[cnpj]
        return {"lat": o["lat"], "lon": o["lon"], "qualidade": "manual", "osm_id": None,
                "fonte": "overrides", "em": hoje, "hash": ""}

    h = hash_endereco(posto["rua"], posto["numero"], posto["bairro"], posto["cidade"], posto["uf"])
    existente = cache.get(cnpj)
    if existente and existente.get("hash") == h:
        return existente

    rua, numero, bairro, cidade, uf = posto["rua"], posto["numero"], posto["bairro"], posto["cidade"], posto["uf"]
    ponto = geocoder.endereco(rua, numero, cidade, uf)
    if ponto is None and bairro:
        ponto = geocoder.lugar(bairro, cidade, uf, ("district",))
    if ponto is None:
        ponto = centros.get(posto["cidade_id"])
    if ponto is None:
        entrada = {"hash": h, "lat": None, "lon": None, "qualidade": "nao-localizado",
                   "osm_id": None, "fonte": geocoder.fonte, "em": hoje}
        cache[cnpj] = entrada
        return entrada

    if isinstance(ponto, tuple) and not isinstance(ponto, Ponto):
        ponto = Ponto(*ponto)
    qualidade = QUALIDADE_POR_TIPO.get(ponto.tipo, "cidade")
    lat, lon, osm_id = ponto.lat, ponto.lon, None
    escolhido = None
    if ponto.tipo != "city":
        candidatos = geocoder.postos_perto(posto["nome"], ponto)
        escolhido = escolher_posto_osm(ponto, candidatos, posto["nome"], posto["bandeiraAnp"])
    if escolhido is not None:
        lat, lon, osm_id, qualidade = escolhido.lat, escolhido.lon, escolhido.osm_id, "posto_osm"

    entrada = {"hash": h, "lat": round(lat, 5), "lon": round(lon, 5), "qualidade": qualidade,
               "osm_id": osm_id, "fonte": geocoder.fonte, "em": hoje}
    cache[cnpj] = entrada
    return entrada
