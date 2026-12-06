"""Cria o banco SQLite majestic.db (normalizado) a partir de "Majestic Exportadora Mini.xlsx".

Fontes: "Majestic Exportadora Mini.xlsx" e "Arquivo de Metas.txt" (metas mensais por filial).
Views: cada select de views.sql vira uma VIEW no banco (nome = comentario "-- nome" logo acima
do select). Sao so joins, sem calculo.
Uso:  python criar_banco.py [caminho.xlsx] [caminho.db] [caminho_metas.txt]

O banco e recriado do zero a cada execucao. Nada e calculado aqui (receita, lucro, calendario
ficam a cargo do Power BI) e os dados da origem nao sao corrigidos, com uma excecao: o espaco
sobrando no inicio do nome de um vendedor e removido (.strip()).

Ao final, as seis abas de dados sao reconstruidas a partir do banco e comparadas linha a linha
com a planilha, para provar que a normalizacao nao perdeu nem alterou nada.
"""
import collections
import csv
import datetime
import os
import re
import sqlite3
import sys

import openpyxl

AQUI = os.path.dirname(os.path.abspath(__file__))
# planilha, metas, views.sql e o .db ficam em data/: ao lado do script ou um nivel acima (script em utils/)
DADOS = next((p for p in (os.path.join(AQUI, "data"), os.path.join(os.path.dirname(AQUI), "data")) if os.path.isdir(p)), AQUI)
XLSX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DADOS, "Majestic Exportadora Mini.xlsx")
DB = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DADOS, "majestic.db")
METAS = sys.argv[3] if len(sys.argv) > 3 else os.path.join(DADOS, "Arquivo de Metas.txt")
VIEWS = os.path.join(DADOS, "views.sql")

SCHEMA = """
PRAGMA foreign_keys = ON;

-- ===== Geografia dos clientes (aba Local): continente > pais > estado > cidade =====
CREATE TABLE continente (
    id_continente INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL UNIQUE
);
CREATE TABLE pais (
    id_pais       INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL UNIQUE,
    bandeira_url  TEXT NOT NULL,                 -- Bandeira da planilha (imagem carregada no Power BI)
    id_continente INTEGER NOT NULL REFERENCES continente(id_continente)
);
CREATE TABLE estado (
    id_estado INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL,
    id_pais   INTEGER NOT NULL REFERENCES pais(id_pais),
    UNIQUE (id_pais, nome)
);
-- Sem UNIQUE em (id_estado, nome): a origem tem duas "San Diego" (ids 507 e 510), ambas com clientes.
CREATE TABLE cidade (
    id_cidade INTEGER PRIMARY KEY,               -- IdCidade da planilha
    nome      TEXT    NOT NULL,
    id_estado INTEGER NOT NULL REFERENCES estado(id_estado)
);

-- ===== Clientes (aba Cliente) =====
CREATE TABLE tipo_cliente (
    id_tipo_cliente INTEGER PRIMARY KEY,
    nome            TEXT NOT NULL UNIQUE
);
CREATE TABLE cliente (
    id_cliente      INTEGER PRIMARY KEY,
    nome            TEXT    NOT NULL,
    id_tipo_cliente INTEGER NOT NULL REFERENCES tipo_cliente(id_tipo_cliente),
    media_alunos    INTEGER NOT NULL CHECK (media_alunos >= 0),
    classificacao   TEXT    NOT NULL CHECK (classificacao IN ('A','B','C','D')),
    id_cidade       INTEGER NOT NULL REFERENCES cidade(id_cidade)
);

-- ===== Filiais (aba Filial; a coluna de origem chama-se IdGerencia): regiao > uf > filial =====
CREATE TABLE regiao (
    id_regiao INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL UNIQUE
);
CREATE TABLE uf (
    id_uf     INTEGER PRIMARY KEY,
    sigla     TEXT    NOT NULL UNIQUE,
    nome      TEXT    NOT NULL,
    id_regiao INTEGER NOT NULL REFERENCES regiao(id_regiao)
);
CREATE TABLE filial (
    id_filial    INTEGER PRIMARY KEY,
    razao_social TEXT    NOT NULL,
    fantasia     TEXT    NOT NULL,
    cidade       TEXT    NOT NULL,
    id_uf        INTEGER NOT NULL REFERENCES uf(id_uf)
);

-- ===== Forma de pagamento (aba Pagamento) =====
CREATE TABLE pagamento (
    id_pagamento INTEGER PRIMARY KEY,
    forma        TEXT NOT NULL
);

-- ===== Produtos (aba Produtos) =====
-- Categoria e subcategoria sao independentes: na origem Mochilas e Lancheiras aparecem em
-- duas categorias cada, entao a subcategoria nao pertence a uma unica categoria.
CREATE TABLE categoria (
    id_categoria INTEGER PRIMARY KEY,
    nome         TEXT NOT NULL UNIQUE
);
CREATE TABLE subcategoria (
    id_subcategoria INTEGER PRIMARY KEY,
    nome            TEXT NOT NULL UNIQUE,
    imagem_url      TEXT NOT NULL            -- Sub-Cat URL da planilha (imagem carregada no Power BI)
);
CREATE TABLE produto (
    id_produto      INTEGER PRIMARY KEY,
    nome            TEXT    NOT NULL,
    valor_unitario  NUMERIC NOT NULL CHECK (valor_unitario >= 0),
    custo_unitario  NUMERIC NOT NULL CHECK (custo_unitario >= 0),
    id_categoria    INTEGER NOT NULL REFERENCES categoria(id_categoria),
    id_subcategoria INTEGER NOT NULL REFERENCES subcategoria(id_subcategoria)
);

-- ===== Vendedores (aba Vendedor) =====
CREATE TABLE gerente (
    id_gerente INTEGER PRIMARY KEY,
    nome       TEXT NOT NULL UNIQUE,
    imagem_url TEXT NOT NULL                 -- URL Gerente da planilha (imagem carregada no Power BI)
);
CREATE TABLE vendedor (
    id_vendedor INTEGER PRIMARY KEY,
    nome        TEXT    NOT NULL,
    id_gerente  INTEGER NOT NULL REFERENCES gerente(id_gerente)
);

-- ===== Vendas (aba Vendas) =====
-- nota = checkout. So guarda o que e constante em todas as linhas de um mesmo idNota na origem
-- (data, frete, desconto e pagamento: 0 excecoes em 191.235 notas).
-- Cliente, vendedor, filial e data de faturamento VARIAM dentro de uma nota na origem; por isso
-- ficam em venda (o item), exatamente como vieram, sem nenhuma correcao.
-- Datas: texto ISO 'YYYY-MM-DD'.
CREATE TABLE nota (
    id_nota      INTEGER PRIMARY KEY,
    data         DATE    NOT NULL CHECK (data GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    frete        NUMERIC NOT NULL CHECK (frete >= 0),
    desconto_pct INTEGER NOT NULL CHECK (desconto_pct BETWEEN 0 AND 100),   -- percentual (10 = 10%)
    id_pagamento INTEGER NOT NULL REFERENCES pagamento(id_pagamento)
);
CREATE TABLE venda (
    id_venda         INTEGER PRIMARY KEY,
    id_nota          INTEGER NOT NULL REFERENCES nota(id_nota),
    id_produto       INTEGER NOT NULL REFERENCES produto(id_produto),
    quantidade       INTEGER NOT NULL CHECK (quantidade > 0),
    id_cliente       INTEGER NOT NULL REFERENCES cliente(id_cliente),
    id_vendedor      INTEGER NOT NULL REFERENCES vendedor(id_vendedor),
    id_filial        INTEGER NOT NULL REFERENCES filial(id_filial),
    data_faturamento DATE    NOT NULL CHECK (data_faturamento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]')
);

-- ===== Metas (Arquivo de Metas.txt): meta de vendas por filial e mes =====
-- mes = primeiro dia do mes (texto ISO). Na origem a coluna se chama idGerencia (= id_filial).
CREATE TABLE meta (
    mes       DATE    NOT NULL CHECK (mes GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    id_filial INTEGER NOT NULL REFERENCES filial(id_filial),
    valor     NUMERIC NOT NULL CHECK (valor >= 0),
    PRIMARY KEY (mes, id_filial)
);
"""

# Indices nas colunas de chave estrangeira (e nas datas, que serao filtradas com frequencia).
INDEXES = """
CREATE INDEX ix_pais_continente     ON pais(id_continente);
CREATE INDEX ix_estado_pais         ON estado(id_pais);
CREATE INDEX ix_cidade_estado       ON cidade(id_estado);
CREATE INDEX ix_cliente_tipo        ON cliente(id_tipo_cliente);
CREATE INDEX ix_cliente_cidade      ON cliente(id_cidade);
CREATE INDEX ix_uf_regiao           ON uf(id_regiao);
CREATE INDEX ix_filial_uf           ON filial(id_uf);
CREATE INDEX ix_produto_categoria   ON produto(id_categoria);
CREATE INDEX ix_produto_subcategoria ON produto(id_subcategoria);
CREATE INDEX ix_vendedor_gerente    ON vendedor(id_gerente);
CREATE INDEX ix_nota_data           ON nota(data);
CREATE INDEX ix_nota_pagamento      ON nota(id_pagamento);
CREATE INDEX ix_venda_nota          ON venda(id_nota);
CREATE INDEX ix_venda_produto       ON venda(id_produto);
CREATE INDEX ix_venda_cliente       ON venda(id_cliente);
CREATE INDEX ix_venda_vendedor      ON venda(id_vendedor);
CREATE INDEX ix_venda_filial        ON venda(id_filial);
CREATE INDEX ix_venda_faturamento   ON venda(data_faturamento);
CREATE INDEX ix_meta_filial         ON meta(id_filial);
"""


def iso(d):
    return d.strftime("%Y-%m-%d")


def ler(wb, aba, ncols):
    """Linhas de dados (sem cabecalho), so as primeiras ncols colunas (ignora celulas soltas)."""
    it = wb[aba].iter_rows(min_row=2, max_col=ncols, values_only=True)
    return [r for r in it if any(c is not None for c in r)]


def ler_metas(caminho):
    """Arquivo de Metas.txt: TSV com cabecalho Mes, idGerencia, Meta -> [(mes_iso, id_filial, valor)]."""
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.reader(f, delimiter="\t"))
    if linhas[0] != ["Mes", "idGerencia", "Meta"]:
        sys.exit(f"ERRO: cabecalho inesperado em {caminho}: {linhas[0]}")
    return [(datetime.date.fromisoformat(m).isoformat(), int(g), float(v))
            for m, g, v in (r for r in linhas[1:] if any(r))]


def criar_views(con):
    """Cria uma VIEW para cada select de views.sql e devolve os nomes.
    Formato esperado: uma linha '-- nome_da_view', o select e um ';' no final."""
    nomes, buf = [], ""
    with open(VIEWS, encoding="utf-8-sig") as f:
        for linha in f:
            buf += linha
            if sqlite3.complete_statement(buf):
                m = re.match(r"\s*--\s*(\w+)[ \t]*\n(.*)", buf, re.S)
                if not m:
                    sys.exit(f"ERRO em {VIEWS}: cada select precisa de um comentario '-- nome_da_view' "
                             f"logo acima. Trecho: {buf.strip()[:60]!r}")
                con.execute(f"CREATE VIEW {m.group(1)} AS {m.group(2).strip().rstrip(';')}")
                nomes.append(m.group(1))
                buf = ""
    if buf.strip():
        sys.exit(f"ERRO em {VIEWS}: sobrou texto sem ';' no final: {buf.strip()[:60]!r}")
    return nomes


def ids_por_nome(valores):
    """{valor: id}, ids 1..N em ordem alfabetica (deterministico)."""
    return {v: i for i, v in enumerate(sorted(set(valores)), 1)}


def atributo_unico(pares, rotulo):
    """pares = [(chave, valor)]. Garante 1 valor por chave; devolve {chave: valor}."""
    d = {}
    for k, v in pares:
        if d.setdefault(k, v) != v:
            sys.exit(f"ERRO: '{rotulo}' {k!r} tem mais de um valor ({d[k]!r} / {v!r}); "
                     "a normalizacao proposta nao vale para estes dados.")
    return d


def main():
    if os.path.exists(DB):
        os.remove(DB)
    print(f"Lendo {XLSX} ...")
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    local = ler(wb, "Local", 6)
    cliente = ler(wb, "Cliente", 6)
    filial = ler(wb, "Filial", 7)
    pagamento = ler(wb, "Pagamento", 2)
    produtos = ler(wb, "Produtos", 7)
    vendedor = [(r[0], r[1].strip(), r[2], r[3]) for r in ler(wb, "Vendedor", 4)]
    vendas = ler(wb, "Vendas", 12)
    print(f"  vendas: {len(vendas):,} linhas")
    metas = ler_metas(METAS)
    print(f"Lendo {METAS} ...\n  metas: {len(metas):,} linhas")

    # ---------- derivar as tabelas normalizadas ----------
    # geografia: Local = (IdCidade, Cidade, Estado, Pais, Continente, Bandeira)
    continente = ids_por_nome(r[4] for r in local)
    pais_info = atributo_unico(((r[3], (r[4], r[5])) for r in local), "pais")
    pais = ids_por_nome(pais_info)
    estado = {k: i for i, k in enumerate(sorted({(r[3], r[2]) for r in local}), 1)}  # (pais, estado)
    # tipo de cliente
    tipo_cliente = ids_por_nome(r[2] for r in cliente)
    # filial: Filial = (IdGerencia, Filial, Fantasia, Cidade, Nome Estado, Estado(UF), Regiao)
    regiao = ids_por_nome(r[6] for r in filial)
    uf_info = atributo_unico(((r[5], (r[4], r[6])) for r in filial), "UF")
    uf = ids_por_nome(uf_info)
    # produto: Produtos = (IdProduto, Nome, Valor, Custo, SubCategoria, Categoria, SubCatURL)
    categoria = ids_por_nome(r[5] for r in produtos)
    subcat_url = atributo_unico(((r[4], r[6]) for r in produtos), "subcategoria")
    subcategoria = ids_por_nome(subcat_url)
    # vendedor: (id, nome, gerente, url gerente)
    gerente_url = atributo_unico(((r[2], r[3]) for r in vendedor), "gerente")
    gerente = ids_por_nome(gerente_url)

    # nota (checkout): so o que e constante em todas as linhas da nota
    notas = {}
    conflitos = collections.Counter()
    for r in vendas:
        cab = (iso(r[2]), r[3], r[4], r[10])   # data, frete, desconto, pagamento
        if notas.setdefault(r[1], cab) != cab:
            conflitos[r[1]] += 1
    if conflitos:
        sys.exit(f"ERRO: {len(conflitos)} notas com data/frete/desconto/pagamento divergentes "
                 "entre linhas; nao da para manter esses campos na tabela nota.")

    # ---------- criar e carregar ----------
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    ins = lambda tabela, rows: con.executemany(
        f"INSERT INTO {tabela} VALUES ({','.join('?' * len(rows[0]))})", rows)

    with con:
        ins("continente", [(i, n) for n, i in continente.items()])
        ins("pais", [(pais[p], p, pais_info[p][1], continente[pais_info[p][0]]) for p in pais])
        ins("estado", [(i, e, pais[p]) for (p, e), i in estado.items()])
        ins("cidade", [(r[0], r[1], estado[(r[3], r[2])]) for r in local])
        ins("tipo_cliente", [(i, n) for n, i in tipo_cliente.items()])
        ins("cliente", [(r[0], r[1], tipo_cliente[r[2]], r[3], r[4], r[5]) for r in cliente])
        ins("regiao", [(i, n) for n, i in regiao.items()])
        ins("uf", [(uf[s], s, uf_info[s][0], regiao[uf_info[s][1]]) for s in uf])
        ins("filial", [(r[0], r[1], r[2], r[3], uf[r[5]]) for r in filial])
        ins("pagamento", pagamento)
        ins("categoria", [(i, n) for n, i in categoria.items()])
        ins("subcategoria", [(subcategoria[s], s, subcat_url[s]) for s in subcategoria])
        ins("produto", [(r[0], r[1], r[2], r[3], categoria[r[5]], subcategoria[r[4]]) for r in produtos])
        ins("gerente", [(gerente[g], g, gerente_url[g]) for g in gerente])
        ins("vendedor", [(r[0], r[1], gerente[r[2]]) for r in vendedor])
        ins("nota", [(n, *cab) for n, cab in notas.items()])
        ins("venda", [(r[0], r[1], r[7], r[8], r[6], r[5], r[9], iso(r[11])) for r in vendas])
        ins("meta", metas)
    con.executescript(INDEXES)
    views = criar_views(con)
    # NAO rodar ANALYZE: com sqlite_stat1 o planejador escolhe uma ordem ruim de joins nas queries
    # de muitas tabelas (views.sql: >2 min contra 0,7 s sem estatisticas).
    con.commit()

    # ---------- validacao ----------
    ok = True
    print("\nContagens:")
    tabelas = ["continente", "pais", "estado", "cidade", "tipo_cliente", "cliente", "regiao", "uf",
               "filial", "pagamento", "categoria", "subcategoria", "produto", "gerente",
               "vendedor", "nota", "venda", "meta"]
    for t in tabelas:
        print(f"  {t:<13}{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>9,}")

    print("\nIda e volta (banco reconstruido x planilha, linha a linha):")
    q = [
        ("Local", local, """SELECT c.id_cidade, c.nome, e.nome, p.nome, ct.nome, p.bandeira_url
            FROM cidade c JOIN estado e USING (id_estado) JOIN pais p USING (id_pais)
            JOIN continente ct USING (id_continente)"""),
        ("Cliente", cliente, """SELECT c.id_cliente, c.nome, t.nome, c.media_alunos, c.classificacao, c.id_cidade
            FROM cliente c JOIN tipo_cliente t USING (id_tipo_cliente)"""),
        ("Filial", filial, """SELECT f.id_filial, f.razao_social, f.fantasia, f.cidade, u.nome, u.sigla, r.nome
            FROM filial f JOIN uf u USING (id_uf) JOIN regiao r USING (id_regiao)"""),
        ("Pagamento", pagamento, "SELECT id_pagamento, forma FROM pagamento"),
        ("Produtos", produtos, """SELECT p.id_produto, p.nome, p.valor_unitario, p.custo_unitario, s.nome, c.nome, s.imagem_url
            FROM produto p JOIN categoria c USING (id_categoria) JOIN subcategoria s USING (id_subcategoria)"""),
        ("Vendedor", vendedor, """SELECT v.id_vendedor, v.nome, g.nome, g.imagem_url
            FROM vendedor v JOIN gerente g USING (id_gerente)"""),
        ("Vendas", [(r[0], r[1], iso(r[2]), *r[3:11], iso(r[11])) for r in vendas], """SELECT
            v.id_venda, v.id_nota, n.data, n.frete, n.desconto_pct, v.id_vendedor, v.id_cliente,
            v.id_produto, v.quantidade, v.id_filial, n.id_pagamento, v.data_faturamento
            FROM venda v JOIN nota n USING (id_nota)"""),
        ("Metas.txt", metas, "SELECT mes, id_filial, valor FROM meta"),
    ]
    for nome, esperado, sql in q:
        obtido = con.execute(sql).fetchall()
        igual = sorted(obtido) == sorted(tuple(r) for r in esperado)
        ok &= igual
        print(f"  {nome:<10}{len(obtido):>9,} linhas  {'identico' if igual else 'DIVERGE'}")

    print("\nViews (views.sql):")
    esperado_views = {"ftvendas_vw": len(vendas), "ftmetas_vw": len(metas)}
    for nome in views:
        n = con.execute(f"SELECT COUNT(*) FROM {nome}").fetchone()[0]
        esp = esperado_views.get(nome)
        igual = esp is None or n == esp
        ok &= igual
        print(f"  {nome:<13}{n:>9,} linhas  {'' if esp is None else ('ok' if igual else f'DIVERGE (esperado {esp:,})')}")

    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    ic = con.execute("PRAGMA integrity_check").fetchone()[0]
    print(f"\nforeign_key_check: {len(fk)} violacoes | integrity_check: {ic}")
    ok &= not fk and ic == "ok"
    con.close()
    print(f"Banco criado: {DB}  ({os.path.getsize(DB) / 1e6:.1f} MB)  ->  {'OK' if ok else 'COM PROBLEMAS'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
