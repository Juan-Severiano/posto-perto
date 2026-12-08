import datetime as dt
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import anp  # noqa: E402

PAGINA = """
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/revendas_lpc_2026_11_29-2026_12_05.xlsx">semana</a>
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/resumo_semanal_lpc_2026_11_29-2026_12_05.xlsx">resumo</a>
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/revendas_lpc_2026-10-04_2026-10-10.xlsx">outra</a>
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/revendas_lpc_2026_11_15_2026-11-21.xlsx">mista</a>
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/revendas_lpc_2026-08-30-2026-09-5.xlsx">irregular</a>
<a href="https://www.gov.br/anp/x/arquivos-lpc/2026/revendas_lpc_2026_11_29-2026_12_05.xlsx">repetida</a>
"""


class LinksDaAnp(unittest.TestCase):
    def test_intervalo_do_nome_nos_formatos_reais(self):
        self.assertEqual(
            anp.intervalo_do_nome("revendas_lpc_2026_11_29-2026_12_05.xlsx"),
            (dt.date(2026, 11, 29), dt.date(2026, 12, 5)))
        self.assertEqual(
            anp.intervalo_do_nome("revendas_lpc_2026-10-04_2026-10-10.xlsx"),
            (dt.date(2026, 10, 4), dt.date(2026, 10, 10)))
        self.assertEqual(
            anp.intervalo_do_nome("revendas_lpc_2026-08-30-2026-09-5.xlsx"),
            (dt.date(2026, 8, 30), dt.date(2026, 9, 5)))

    def test_semanas_em_ordem_sem_resumo_e_sem_repetir(self):
        semanas = anp.semanas_da_pagina(PAGINA)
        fins = [s[1] for s in semanas]
        self.assertEqual(fins, [dt.date(2026, 9, 5), dt.date(2026, 10, 10),
                                dt.date(2026, 11, 21), dt.date(2026, 12, 5)])
        self.assertTrue(all("revendas_lpc" in s[2] for s in semanas))

    def test_nome_sem_duas_datas_e_ignorado(self):
        with self.assertRaises(ValueError):
            anp.intervalo_do_nome("revendas_lpc_so_uma.xlsx")


if __name__ == "__main__":
    unittest.main()
