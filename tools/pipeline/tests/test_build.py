import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import build  # noqa: E402
import geocode as g  # noqa: E402

SEMANA = {"inicio": "2026-11-29", "fim": "2026-12-05"}


def reg(cnpj, produto, preco, coleta="2026-12-01", cidade_id="fortaleza-ce", cidade="Fortaleza"):
    return {"cnpj": cnpj, "nome": f"Posto {cnpj}", "razao": "R", "bandeira": "Petrobras",
            "bandeiraAnp": "VIBRA", "endereco": "Rua X, 1", "bairro": "Centro", "cidade": cidade,
            "cidade_id": cidade_id, "uf": "CE", "produto": produto, "preco": preco, "coleta": coleta}


class MontarPostos(unittest.TestCase):
    def test_variacao_e_posto_sem_coordenada_fica_de_fora(self):
        atuais = [reg("1", "gasolina", 6.79), reg("1", "etanol", 4.99), reg("2", "gasolina", 6.95),
                  reg("3", "gasolina", 7.00)]
        anteriores = [reg("1", "gasolina", 6.89), reg("2", "gasolina", 6.95)]
        loc = {"1": {"lat": -3.7, "lon": -38.5, "qualidade": "posto_osm"},
               "2": {"lat": -3.8, "lon": -38.6, "qualidade": "rua"},
               "3": {"lat": None, "lon": None, "qualidade": "nao-localizado"}}
        postos = build.montar_postos(atuais, anteriores, loc)
        self.assertEqual(set(postos), {"1", "2"})
        self.assertEqual(postos["1"]["precos"]["gasolina"]["ant"], 6.89)
        self.assertIsNone(postos["1"]["precos"]["etanol"]["ant"])
        self.assertEqual(postos["2"]["precos"]["gasolina"]["ant"], 6.95)

    def test_linha_repetida_fica_a_primeira(self):
        atuais = [reg("1", "gasolina", 6.79, coleta="2026-11-30"), reg("1", "gasolina", 9.99, coleta="2026-12-02")]
        loc = {"1": {"lat": -3.7, "lon": -38.5, "qualidade": "rua"}}
        postos = build.montar_postos(atuais, [], loc)
        self.assertEqual(postos["1"]["precos"]["gasolina"]["v"], 6.79)


class MontarUf(unittest.TestCase):
    def setUp(self):
        atuais = [reg("1", "gasolina", 6.79), reg("2", "gasolina", 6.95), reg("2", "etanol", 4.99)]
        loc = {"1": {"lat": -3.70, "lon": -38.50, "qualidade": "posto_osm"},
               "2": {"lat": -3.80, "lon": -38.60, "qualidade": "rua"}}
        self.postos = list(build.montar_postos(atuais, [], loc).values())
        self.nomes = {"fortaleza-ce": "Fortaleza"}

    def test_medias_minimos_e_contagens(self):
        shard, entrada = build.montar_uf("CE", self.postos, self.nomes, {}, SEMANA)
        cid = entrada["cidades"][0]
        self.assertEqual(cid["medias"]["gasolina"], round((6.79 + 6.95) / 2, 3))
        self.assertEqual(cid["minimos"]["gasolina"], 6.79)
        self.assertEqual(cid["contagens"], {"etanol": 1, "gasolina": 2})
        self.assertEqual(cid["postos"], 2)

    def test_centro_e_mediana_dos_postos_com_boa_qualidade(self):
        _, entrada = build.montar_uf("CE", self.postos, self.nomes, {}, SEMANA)
        # mediana de -3.70 e -3.80 (os dois têm qualidade melhor que "cidade")
        self.assertAlmostEqual(entrada["cidades"][0]["lat"], -3.75, places=5)

    def test_centro_cai_para_o_geocoder_se_so_ha_cidade(self):
        postos = [dict(p, qualidade="cidade") for p in self.postos]
        _, entrada = build.montar_uf("CE", postos, self.nomes,
                                     {"fortaleza-ce": g.Ponto(-3.73, -38.52, "city")}, SEMANA)
        self.assertEqual(entrada["cidades"][0]["lat"], -3.73)

    def test_saida_e_deterministica(self):
        s1, e1 = build.montar_uf("CE", self.postos, self.nomes, {}, SEMANA)
        s2, e2 = build.montar_uf("CE", list(reversed(self.postos)), self.nomes, {}, SEMANA)
        self.assertEqual(build.json_texto(s1, False), build.json_texto(s2, False))
        self.assertEqual(build.json_texto(e1, True), build.json_texto(e2, True))


if __name__ == "__main__":
    unittest.main()
