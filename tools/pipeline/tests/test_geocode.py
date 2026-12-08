import pathlib
import sys
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import geocode as g  # noqa: E402


def feat(tipo, lon, lat, **props):
    p = {"type": tipo, "state": "Ceará", "city": "Sobral", "name": props.pop("name", "x")}
    p.update(props)
    return {"geometry": {"coordinates": [lon, lat]}, "properties": p}


class FakeGeocoder:
    fonte = "fake"

    def __init__(self, endereco=None, bairro=None, cidade=None, osm=None):
        self._end, self._bairro, self._cidade = endereco, bairro, cidade
        self._osm = osm or []
        self.chamadas = {"endereco": 0, "lugar": 0, "postos_perto": 0}

    def endereco(self, rua, numero, cidade, uf):
        self.chamadas["endereco"] += 1
        return self._end

    def lugar(self, texto, cidade, uf, tipos):
        self.chamadas["lugar"] += 1
        return self._bairro if tipos == ("district",) else self._cidade

    def postos_perto(self, nome, ponto):
        self.chamadas["postos_perto"] += 1
        return self._osm


def posto(**kw):
    base = {"cnpj": "00198451000185", "nome": "Posto Colorado", "rua": "Rua Domingos Calazans",
            "numero": "518", "bairro": "Triangulo", "cidade": "Juazeiro do Norte",
            "cidade_id": "juazeiro-do-norte-ce", "uf": "CE", "bandeiraAnp": "VIBRA"}
    base.update(kw)
    return base


class Distancia(unittest.TestCase):
    def test_zero_e_ordem_de_grandeza(self):
        self.assertAlmostEqual(g.distancia_m(-3.7, -38.5, -3.7, -38.5), 0.0, places=3)
        d = g.distancia_m(-3.7319, -38.5267, -3.4940, -39.5780)  # Fortaleza -> Itapipoca, ~120 km em linha reta
        self.assertTrue(115_000 < d < 125_000, d)


class EscolhaDeEndereco(unittest.TestCase):
    def test_casa_com_rua_certa_e_mesmo_numero(self):
        f = [feat("house", -40.35, -3.69, street="Rua Domingos Calazans", housenumber="518",
                  city="Juazeiro do Norte", state="Ceará", name="Casa")]
        p = g.escolher_endereco(f, "RUA DOMINGOS CALAZANS", "518", "Juazeiro do Norte", "Ceará")
        self.assertEqual(p.tipo, "house")

    def test_numero_diferente_rebaixa_para_rua(self):
        f = [feat("house", -40.35, -3.69, street="Rua Domingos Calazans", housenumber="999",
                  city="Juazeiro do Norte", state="Ceará")]
        p = g.escolher_endereco(f, "RUA DOMINGOS CALAZANS", "518", "Juazeiro do Norte", "Ceará")
        self.assertEqual(p.tipo, "street")

    def test_rua_de_outra_cidade_nao_serve(self):
        f = [feat("street", -40.35, -3.69, street="Rua Domingos Calazans", city="Crato", state="Ceará")]
        self.assertIsNone(g.escolher_endereco(f, "RUA DOMINGOS CALAZANS", "518", "Juazeiro do Norte", "Ceará"))


class EscolhaDePostoOsm(unittest.TestCase):
    def ponto_rua(self):
        return g.Ponto(0.0, 0.0, "street")

    def test_marca_e_distancia_escolhem_o_posto(self):
        perto_marca = g.PostoOsm(0.0, 0.00108, "Posto Qualquer", "Petrobras", "n1")  # ~120 m, marca
        perto_sem_nada = g.PostoOsm(0.0, 0.00027, "Mercadinho", "", "n2")          # ~30 m, nada
        r = g.escolher_posto_osm(self.ponto_rua(), [perto_sem_nada, perto_marca],
                                 "Posto Colorado", "VIBRA")
        self.assertEqual(r.osm_id, "n1")

    def test_sem_sinal_nenhum_nao_encaixa(self):
        longe = g.PostoOsm(0.0, 0.0045, "Outro", "", "n3")  # ~500 m, sem marca
        self.assertIsNone(g.escolher_posto_osm(self.ponto_rua(), [longe], "Posto Colorado", "VIBRA"))

    def test_casa_exata_com_um_posto_a_ate_80_metros(self):
        ponto = g.Ponto(0.0, 0.0, "house")
        um = g.PostoOsm(0.0, 0.00027, "Sem nome", "", "n4")  # ~30 m
        self.assertEqual(g.escolher_posto_osm(ponto, [um], "Posto Colorado", "BRANCA").osm_id, "n4")

    def test_cidade_nao_encaixa_em_posto(self):
        ponto = g.Ponto(0.0, 0.0, "city")
        c = g.PostoOsm(0.0, 0.0, "Posto", "Petrobras", "n5")
        self.assertIsNone(g.escolher_posto_osm(ponto, [c], "Posto Colorado", "VIBRA"))


class Localizar(unittest.TestCase):
    def test_override_vence_e_nao_chama_o_geocoder(self):
        geo = FakeGeocoder()
        cache, centros = {}, {}
        r = g.localizar(posto(), geo, cache, centros,
                        {"00198451000185": {"lat": -7.2, "lon": -39.3}}, "2026-12-07")
        self.assertEqual(r["qualidade"], "manual")
        self.assertEqual(geo.chamadas["endereco"], 0)

    def test_cache_com_mesmo_endereco_nao_consulta_de_novo(self):
        geo = FakeGeocoder(endereco=g.Ponto(-7.2, -39.3, "street"))
        cache, centros = {}, {}
        g.localizar(posto(), geo, cache, centros, {}, "2026-12-07")
        g.localizar(posto(), geo, cache, centros, {}, "2026-12-07")
        self.assertEqual(geo.chamadas["endereco"], 1)

    def test_endereco_mudou_refaz(self):
        geo = FakeGeocoder(endereco=g.Ponto(-7.2, -39.3, "street"))
        cache, centros = {}, {}
        g.localizar(posto(), geo, cache, centros, {}, "2026-12-07")
        g.localizar(posto(numero="520"), geo, cache, centros, {}, "2026-12-07")
        self.assertEqual(geo.chamadas["endereco"], 2)

    def test_sem_endereco_usa_bairro_depois_cidade(self):
        geo = FakeGeocoder(endereco=None, bairro=None)
        centros = {"juazeiro-do-norte-ce": g.Ponto(-7.21, -39.31, "city")}
        r = g.localizar(posto(), geo, {}, centros, {}, "2026-12-07")
        self.assertEqual(r["qualidade"], "cidade")
        self.assertEqual(r["lat"], -7.21)

    def test_encaixa_no_osm_pelo_posto_perto_do_ponto(self):
        posto_osm = g.PostoOsm(-7.2001, -39.3001, "Posto Colorado", "Petrobras", "way1")
        geo = FakeGeocoder(endereco=g.Ponto(-7.2, -39.3, "street"), osm=[posto_osm])
        centros = {"juazeiro-do-norte-ce": g.Ponto(-7.21, -39.31, "city")}
        r = g.localizar(posto(), geo, {}, centros, {}, "2026-12-07")
        self.assertEqual(r["qualidade"], "posto_osm")
        self.assertEqual(r["osm_id"], "way1")
        self.assertEqual(geo.chamadas["postos_perto"], 1)

    def test_cidade_nao_consulta_osm(self):
        geo = FakeGeocoder(endereco=None, bairro=None)
        centros = {"juazeiro-do-norte-ce": g.Ponto(-7.21, -39.31, "city")}
        g.localizar(posto(), geo, {}, centros, {}, "2026-12-07")
        self.assertEqual(geo.chamadas["postos_perto"], 0)


class OverpassIndisponivel(unittest.TestCase):
    def test_mantem_endereco_e_nao_repete_consultas_falhas(self):
        geo = g.NominatimGeocoder()
        ponto = g.Ponto(-7.2, -39.3, "street")
        with mock.patch.object(geo, "endereco", return_value=ponto), mock.patch.object(geo, "_pausa"), mock.patch.object(
            g.urllib.request, "urlopen", side_effect=g.urllib.error.URLError("rede indisponível")
        ) as abrir, mock.patch.object(g.sys, "stderr") as avisos:
            resultado = g.localizar(posto(), geo, {}, {}, {}, "2026-12-08")
            self.assertEqual([], geo.postos_perto("Outro Posto", ponto))
        self.assertEqual((resultado["lat"], resultado["lon"]), (-7.2, -39.3))
        self.assertEqual(resultado["qualidade"], "rua")
        self.assertEqual(abrir.call_count, 1)
        self.assertTrue(avisos.write.called)

if __name__ == "__main__":
    unittest.main()
