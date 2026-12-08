"""Pipeline: ANP -> JSON estático do Posto Perto.

Uso:
  python3 tools/pipeline/run.py --uf CE --out out [--photon http://127.0.0.1:2322]
                                [--cache-from https://.../v1/] [--force]

--cache-from aponta para a pasta v1 já publicada: daí vêm o índice (para saber
se a semana é nova) e o cache de geocodificação (para não refazer postos).

Código de saída: 0 ok (com ou sem semana nova), 1 erro.
Com GITHUB_OUTPUT definido, escreve mudou=true|false.
"""
import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import anp  # noqa: E402
import build  # noqa: E402
import config  # noqa: E402
import geocode  # noqa: E402
import normalize  # noqa: E402
import xlsx  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _ler_url_json(url: str):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
        with urllib.request.urlopen(req, timeout=config.TIMEOUT_S) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        log(f"aviso: não consegui ler {url}: {e}")
        return None


def _ler_json_local(caminho: pathlib.Path):
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))
    return None


def carregar_publicado(cache_from, saida_v1: pathlib.Path):
    """(índice publicado, cache de geocodificação, centros de cidade, cache de OSM)."""
    if cache_from:
        base = cache_from.rstrip("/") + "/"
        indice = _ler_url_json(base + "index.json")
        geo = _ler_url_json(base + "cache/geocode.json") or {}
        cidades = _ler_url_json(base + "cache/cidades.json") or {}
        return indice, geo, cidades
    return (_ler_json_local(saida_v1 / "index.json"),
            _ler_json_local(saida_v1 / "cache" / "geocode.json") or {},
            _ler_json_local(saida_v1 / "cache" / "cidades.json") or {})


def carregar_overrides() -> dict:
    caminho = HERE / "overrides.json"
    if not caminho.exists():
        return {}
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    return {k: v for k, v in dados.items() if not k.startswith("_")}


def _centro_de_json(d):
    return geocode.Ponto(d["lat"], d["lon"], d.get("tipo", "city")) if d and d.get("lat") is not None else None


def _centro_para_json(p):
    return {"lat": p.lat, "lon": p.lon, "tipo": p.tipo} if p else {"lat": None, "lon": None, "tipo": None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uf", action="append", help="sigla da UF (pode repetir). Padrão: CE")
    ap.add_argument("--out", default="out", help="pasta de saída (raiz do site do Pages)")
    ap.add_argument("--photon", help="URL do Photon (local ou público). Sem isso usa Nominatim e Overpass")
    ap.add_argument("--cache-from", help="URL da pasta v1 publicada (índice e cache)")
    ap.add_argument("--force", action="store_true", help="refaz mesmo sem semana nova")
    args = ap.parse_args(argv)

    ufs = tuple(args.uf) if args.uf else config.UFS_PADRAO
    saida = pathlib.Path(args.out)
    saida_v1 = saida / "v1"
    hoje = dt.date.today().isoformat()
    gerado_em = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        log("baixando a página da ANP")
        pagina = anp.baixar(config.PAGINA_ANP).decode("utf-8", errors="replace")
        semanas = anp.semanas_da_pagina(pagina)
        if not semanas:
            raise RuntimeError("nenhuma planilha de revendas na página da ANP")
        ini_at, fim_at, url_at = semanas[-1]
        anterior_sem = semanas[-2] if len(semanas) >= 2 else None
        semana = {"inicio": ini_at.isoformat(), "fim": fim_at.isoformat()}

        publicado, geo_cache, centros_json = carregar_publicado(args.cache_from, saida_v1)
        if publicado and publicado.get("semana", {}).get("fim") == fim_at.isoformat() and not args.force:
            log(f"semana {fim_at} já publicada; nada a fazer")
            _avisar_saida(False)
            return 0

        log(f"semana {ini_at} a {fim_at}: {url_at.rsplit('/', 1)[-1]}")
        regs_at = anp.registros(xlsx.ler_linhas(anp.baixar(url_at)))
        atuais, descartes = [], collections.Counter()
        for reg in regs_at:
            norm, motivo = normalize.normalizar(reg, ufs)
            if norm is None:
                descartes[motivo] += 1
            else:
                atuais.append(norm)

        anteriores = []
        if anterior_sem:
            try:
                regs_ant = anp.registros(xlsx.ler_linhas(anp.baixar(anterior_sem[2])))
                anteriores = [n for n, _ in (normalize.normalizar(r, ufs) for r in regs_ant) if n]
            except RuntimeError as e:
                log(f"aviso: sem semana anterior ({e}); variação fica vazia")
        sem_ant = ({"inicio": anterior_sem[0].isoformat(), "fim": anterior_sem[1].isoformat()}
                   if anterior_sem else None)

        if not atuais:
            raise RuntimeError("nenhuma linha válida para as UFs pedidas")
        log(f"linhas válidas: {len(atuais)}; descartadas: {sum(descartes.values())}")

        geocoder = geocode.PhotonGeocoder(args.photon) if args.photon else geocode.NominatimGeocoder()
        cache = {k: v for k, v in geo_cache.items()}
        centros = {}
        for cid, v in centros_json.items():
            centros[cid] = _centro_de_json(v)
        overrides = carregar_overrides()

        # centro de cada cidade (usado para o bbox do OSM e como fallback)
        cidades_vistas = {}
        for r in atuais:
            cidades_vistas.setdefault(r["cidade_id"], (r["cidade"], r["uf"]))
        for cid, (nome, uf) in cidades_vistas.items():
            if centros.get(cid) is None:
                centros[cid] = geocoder.lugar(nome, nome, uf, ("city", "locality"))

        cnpjs_vistos = {}
        for r in atuais:
            cnpjs_vistos.setdefault(r["cnpj"], r)
        log(f"localizando {len(cnpjs_vistos)} postos com {geocoder.fonte}")
        localizacoes = {}
        for i, (cnpj, posto) in enumerate(sorted(cnpjs_vistos.items()), 1):
            localizacoes[cnpj] = geocode.localizar(posto, geocoder, cache, centros, overrides, hoje)
            if i % 25 == 0:
                log(f"  {i}/{len(cnpjs_vistos)}")

        postos = build.montar_postos(atuais, anteriores, localizacoes)
        sem_coord = len(cnpjs_vistos) - len(postos)

        nomes_cidades = {r["cidade_id"]: r["cidade"] for r in atuais}
        saida_v1.mkdir(parents=True, exist_ok=True)
        (saida_v1 / "uf").mkdir(exist_ok=True)
        (saida_v1 / "cache").mkdir(exist_ok=True)

        ufs_indice = []
        for uf in ufs:
            do_uf = [p for p in postos.values() if p["cidade"].endswith("-" + uf.lower())]
            shard, entrada = build.montar_uf(uf, do_uf, nomes_cidades, centros, semana)
            (saida_v1 / "uf" / f"{uf}.json").write_text(build.json_texto(shard, False), encoding="utf-8")
            ufs_indice.append(entrada)

        fonte = {
            "nome": "ANP - Levantamento de Preços de Combustíveis",
            "pagina": config.PAGINA_ANP,
            "arquivo": url_at.rsplit("/", 1)[-1],
        }
        indice = build.montar_indice(semana, sem_ant, fonte, ufs_indice, gerado_em)
        (saida_v1 / "index.json").write_text(build.json_texto(indice, True), encoding="utf-8")

        (saida_v1 / "cache" / "geocode.json").write_text(build.json_texto(cache, True), encoding="utf-8")
        cidades_cache = {cid: _centro_para_json(p) for cid, p in centros.items()}
        (saida_v1 / "cache" / "cidades.json").write_text(build.json_texto(cidades_cache, True), encoding="utf-8")

        qualidades = collections.Counter(p["qualidade"] for p in postos.values())
        boa = qualidades["posto_osm"] + qualidades["endereco"] + qualidades["manual"]
        pct = 100.0 * boa / len(postos) if postos else 0.0
        info = {
            "semana": semana,
            "geradoEm": gerado_em,
            "linhas_lidas": len(regs_at),
            "postos_publicados": len(postos),
            "sem_coordenada": sem_coord,
            "descartes": dict(descartes),
            "qualidades": dict(qualidades),
            "pct_boa_qualidade": pct,
            "amostra": [{"nome": p["nome"], "cidade": nomes_cidades.get(p["cidade"], p["cidade"]),
                         "qualidade": p["qualidade"], "lat": p["lat"], "lon": p["lon"]}
                        for p in build.amostra_para_conferir(list(postos.values()), semana["fim"])],
        }
        (saida_v1 / "relatorio.json").write_text(build.json_texto(info, True), encoding="utf-8")
        (saida_v1 / "relatorio.md").write_text(build.relatorio_md(info), encoding="utf-8")
        (saida / "index.html").write_text(_pagina_inicial(semana, ufs), encoding="utf-8")

        log(f"publicados {len(postos)} postos; qualidade boa {pct:.0f}%; sem coordenada {sem_coord}")
        _avisar_saida(True)
        return 0
    except Exception as e:  # erro vira código 1 e mensagem clara
        log(f"erro: {e}")
        return 1


def _avisar_saida(mudou: bool) -> None:
    caminho = os.environ.get("GITHUB_OUTPUT")
    if caminho:
        with open(caminho, "a", encoding="utf-8") as f:
            f.write(f"mudou={'true' if mudou else 'false'}\n")


def _pagina_inicial(semana: dict, ufs) -> str:
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Posto Perto - dados</title></head>
<body style="font-family: system-ui; max-width: 40rem; margin: 2rem auto; padding: 0 1rem;">
<h1>Posto Perto: dados publicados</h1>
<p>Preços de combustível da ANP, semana de {semana['inicio']} a {semana['fim']}.
Postos pesquisados pela ANP em {', '.join(ufs)}. Não são todos os postos.</p>
<ul>
<li><a href="v1/index.json">Índice (v1/index.json)</a></li>
<li><a href="v1/relatorio.md">Relatório da última carga</a></li>
</ul>
<p>Fonte: ANP. Mapas: © colaboradores do OpenStreetMap.</p>
</body></html>
"""


if __name__ == "__main__":
    sys.exit(main())
