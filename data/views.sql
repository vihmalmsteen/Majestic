-- ftvendas_vw
select 
  v.id_venda
, n.data as data_pedido
, v.data_faturamento
, f.id_filial
, ve.id_vendedor
, ve.nome as vendedor
, g.nome as gerente
, v.quantidade
, p.nome as produto
, p.custo_unitario
, p.valor_unitario
, c.nome as categoria
, s.nome as subcategoria
, n.frete
, n.desconto_pct
, pg.forma as forma_pgto
, n.id_nota as nota_fiscal
, cl.nome as cliente
, tc.nome as tipo_cliente
, cl.media_alunos
, cl.classificacao
, co.nome as continente_cliente
, pa.nome as pais_cliente
, ci.nome as cidade_cliente
, pa.bandeira_url
, s.imagem_url as subcategoria_url
, g.imagem_url as gerente_url
from venda v
    join vendedor ve      on v.id_vendedor = ve.id_vendedor
    join gerente g        on g.id_gerente = ve.id_gerente
    join filial f         on f.id_filial = v.id_filial
    join produto p        on p.id_produto = v.id_produto
    join subcategoria s   on s.id_subcategoria = p.id_subcategoria
    join categoria c      on c.id_categoria = p.id_categoria
    join nota n           on n.id_nota = v.id_nota
    join pagamento pg     on pg.id_pagamento = n.id_pagamento
    join cliente cl       on cl.id_cliente = v.id_cliente
    join tipo_cliente tc  on tc.id_tipo_cliente = cl.id_tipo_cliente
    join cidade ci        on ci.id_cidade = cl.id_cidade
    join estado e         on e.id_estado = ci.id_estado
    join pais pa          on pa.id_pais = e.id_pais
    join continente co    on co.id_continente = pa.id_continente
;

-- ftmetas_vw
select 
  m.id_filial
, f.fantasia as filial
, m.mes
, m.valor
, r.nome as regiao
, uf.nome as Estado
, uf.sigla as UF
from meta m
    join filial f   on f.id_filial = m.id_filial
    join uf         on uf.id_uf = f.id_uf
    join regiao r   on r.id_regiao = uf.id_regiao
;
