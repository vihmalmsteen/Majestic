"""Exporta as views do banco para as planilhas que o Power BI le: data/ftvendas.xlsx e data/ftmetas.xlsx.

Uso:  python exportar_planilhas.py      (depois de criar_banco.py; rode de novo sempre que views.sql mudar)

Formato igual ao das planilhas do projeto: aba "Sheet1", cabecalho na linha 1 e datas como texto ISO
(o Power Query converte para data). Cada execucao sobrescreve as duas planilhas.
"""
import os
import sqlite3

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
# data/ fica ao lado do script ou um nivel acima (script em utils/)
DADOS = next((p for p in (os.path.join(AQUI, "data"), os.path.join(os.path.dirname(AQUI), "data")) if os.path.isdir(p)), None)
if DADOS is None:
    raise SystemExit("pasta data/ nao encontrada (esperada ao lado do script ou um nivel acima)")
con = sqlite3.connect(os.path.join(DADOS, "majestic.db"))

for view, arquivo, ordem in (("ftvendas_vw", "ftvendas.xlsx", "order by id_venda"),
                             ("ftmetas_vw", "ftmetas.xlsx", "")):
    cur = con.execute(f"select * from {view} {ordem}")
    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("Sheet1")
    ws.append([c[0] for c in cur.description])
    for linha in cur:
        ws.append(list(linha))
    wb.save(os.path.join(DADOS, arquivo))
    print("gerado", arquivo)
