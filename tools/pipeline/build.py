"""Monta os arquivos publicados: índice, um arquivo por UF e o relatório.

Saída determinística: mesma entrada, mesmos bytes, exceto `geradoEm`.
"""
import datetime as dt
import json
import random
import statistics

import config


def montar_postos(atuais: list, anteriores: list, localizacoes: dict) -> dict:
    """cnpj -> posto publicado. Postos sem coordenada não entram."""
    anterior = {(r["cnpj"], r["produto"]): r["preco"] for r in anteriores}
    postos = {}
    for r in sorted(atuais, key=lambda r: (r["cidade_id"], r["cnpj"], r["produto"], r["coleta"])):
        loc = localizacoes.get(r["cnpj"])
        if not loc or loc.get("lat") is None:
            continue
        p = postos.get(r["cnpj"])
        if p is None:
            p = postos[r["cnpj"]] = {
                "id": r["cnpj"],
                "nome": r["nome"],
                "razao": r["razao"],
                "bandeira": r["bandeira"],
                "bandeiraAnp": r["bandeiraAnp"],
                "endereco": r["endereco"],
                "bairro": r["bairro"],
                "cidade": r["cidade_id"],
                "lat": round(loc["lat"], 5),
                "lon": round(loc["lon"], 5),
                "qualidade": loc["qualidade"],
                "precos": {},
            }
        if r["produto"] in p["precos"]:
            continue  # linha repetida do mesmo posto e produto: fica a primeira
        ant = anterior.get((r["cnpj"], r["produto"]))
        p["precos"][r["produto"]] = {
            "v": r["preco"],
            "ant": None if ant is None else round(ant, 3),
            "coleta": r["coleta"],
        }
    return postos


def _centro(lista: list, centro_fallback):
    bons = [p for p in lista if p["qualidade"] != "cidade"]
    if bons:
        return round(statistics.median(p["lat"] for p in bons), 5), round(statistics.median(p["lon"] for p in bons), 5)
    if centro_fallback is not None:
        return round(centro_fallback.lat, 5), round(centro_fallback.lon, 5)
    return None, None


def montar_uf(uf: str, postos: list, nomes_cidades: dict, centros: dict, semana: dict) -> tuple:
    """Devolve (shard da UF, entrada da UF no índice)."""
    postos = sorted(postos, key=lambda p: (p["cidade"], p["id"]))
    por_cidade = {}
    for p in postos:
        por_cidade.setdefault(p["cidade"], []).append(p)

    cidades = []
    for cid, lista in por_cidade.items():
        medias, minimos, contagens = {}, {}, {}
        for prod in sorted({k for p in lista for k in p["precos"]}):
            vals = [p["precos"][prod]["v"] for p in lista if prod in p["precos"]]
            medias[prod] = round(sum(vals) / len(vals), 3)
            minimos[prod] = round(min(vals), 3)
            contagens[prod] = len(vals)
        lat, lon = _centro(lista, centros.get(cid))
        cidades.append({
            "id": cid,
            "nome": nomes_cidades.get(cid, cid),
            "lat": lat,
            "lon": lon,
            "postos": len(lista),
            "medias": medias,
            "minimos": minimos,
            "contagens": contagens,
        })
    cidades.sort(key=lambda c: c["nome"])

    shard = {"versao": 1, "uf": uf, "semana": semana, "postos": postos}
    entrada = {
        "uf": uf,
        "arquivo": f"uf/{uf}.json",
        "postos": len(postos),
        "bbox": [
            round(min(p["lat"] for p in postos), 5), round(min(p["lon"] for p in postos), 5),
            round(max(p["lat"] for p in postos), 5), round(max(p["lon"] for p in postos), 5),
        ] if postos else None,
        "cidades": cidades,
    }
    return shard, entrada


def montar_indice(semana: dict, anterior: dict, fonte: dict, ufs: list, gerado_em: str) -> dict:
    return {
        "versao": 1,
        "semana": semana,
        "semanaAnterior": anterior,
        "geradoEm": gerado_em,
        "fonte": fonte,
        "ufs": ufs,
    }


def json_texto(obj, indentado: bool) -> str:
    if indentado:
        return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n"


def amostra_para_conferir(postos: list, semana_fim: str, n: int = 20) -> list:
    """Sorteio com semente fixa (data de fim da semana): quem confere sempre vê os mesmos."""
    if not postos:
        return []
    rng = random.Random(semana_fim)
    return rng.sample(postos, min(n, len(postos)))


def relatorio_md(info: dict) -> str:
    linhas = [
        f"# Relatório do pipeline (semana {info['semana']['inicio']} a {info['semana']['fim']})",
        "",
        f"- Gerado em: {info['geradoEm']}",
        f"- Linhas lidas (dados): {info['linhas_lidas']}",
        f"- Postos publicados: {info['postos_publicados']}",
        f"- Postos sem coordenada: {info['sem_coordenada']}",
        "",
        "## Linhas descartadas",
        "",
    ]
    for motivo, n in sorted(info["descartes"].items(), key=lambda kv: -kv[1]):
        linhas.append(f"- {motivo}: {n}")
    linhas += ["", "## Qualidade da localização", ""]
    for q, n in sorted(info["qualidades"].items(), key=lambda kv: -kv[1]):
        linhas.append(f"- {q}: {n}")
    pct = info["pct_boa_qualidade"]
    linhas += ["", f"Postos com posto_osm, endereco ou manual: {pct:.0f}% (meta: 70%).", "",
               "## Amostra para conferir no mapa", "",
               "| Posto | Cidade | Qualidade | Ver no OpenStreetMap |", "|---|---|---|---|"]
    for p in info["amostra"]:
        link = f"https://www.openstreetmap.org/?mlat={p['lat']}&mlon={p['lon']}#map=18/{p['lat']}/{p['lon']}"
        linhas.append(f"| {p['nome']} | {p['cidade']} | {p['qualidade']} | [abrir]({link}) |")
    return "\n".join(linhas) + "\n"
