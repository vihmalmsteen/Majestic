-- =============================================================================
-- consultas exploratórias sobre o majestic.db
--
-- bloco 0: temp table "itens"
-- =============================================================================

-- 0. base de itens (temporária)
create temp view itens as
select
  v.id_venda
, v.id_nota
, n.data
, v.data_faturamento
, v.id_filial
, v.id_vendedor
, v.id_cliente
, v.id_produto
, v.quantidade
, n.id_pagamento
, n.desconto_pct
, v.quantidade * p.valor_unitario as valor_bruto
, v.quantidade * p.valor_unitario * (100 - n.desconto_pct) / 100.0 as receita_liquida
, v.quantidade * p.custo_unitario as custo_total
from venda v
    join nota n    on n.id_nota = v.id_nota
    join produto p on p.id_produto = v.id_produto
;


-- #############################################################################
-- 1. VISÃO GERAL
-- #############################################################################

-- 1.1 volume e período
select
  count(*) as itens
, count(distinct id_nota) as notas
, count(distinct id_cliente) as clientes_ativos
, count(distinct id_vendedor) as vendedores
, count(distinct id_produto) as produtos
, min(data) as pedido_ini
, max(data) as pedido_fim
, min(data_faturamento) as fat_ini
, max(data_faturamento) as fat_fim
from itens
;

-- 1.2 quantos itens tem cada nota (checkout)
select
  itens_na_nota
, count(*) as notas
, round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_notas
from (select id_nota, count(*) as itens_na_nota from venda group by id_nota)
group by itens_na_nota
order by itens_na_nota
;

-- 1.3 prazo entre pedido e faturamento (dias)
select
  min(dias) as minimo
, round(avg(dias), 1) as media
, max(dias) as maximo
from (select julianday(data_faturamento) - julianday(data) as dias from itens)
;


-- #############################################################################
-- 2. RECEITA
-- #############################################################################

-- 2.1 por ano (data do pedido)
select
  strftime('%Y', data)                                                                      as ano
, count(*)                                                                                  as itens
, count(distinct id_nota)                                                                   as notas
, round(sum(receita_liquida) / 1e6, 2)                                                      as receita_mi
, round(sum(custo_total) / 1e6, 2)                                                          as custo_mi
, round((sum(receita_liquida) - sum(custo_total)) / 1e6, 2)                                 as lucro_mi
, round(100.0 * (sum(receita_liquida) - sum(custo_total)) / sum(receita_liquida), 1)        as margem_pct
, round(sum(receita_liquida) / count(distinct id_nota), 0)                                  as receita_por_nota
from itens
group by 1
order by 1
;

-- 2.2 sazonalidade: receita líquida (mi) por mês do ano x ano
select
  strftime('%m', data) as mes
, round(sum(case when strftime('%Y', data) = '2015' then receita_liquida end) / 1e6, 2) as "2015"
, round(sum(case when strftime('%Y', data) = '2016' then receita_liquida end) / 1e6, 2) as "2016"
, round(sum(case when strftime('%Y', data) = '2017' then receita_liquida end) / 1e6, 2) as "2017"
, round(sum(case when strftime('%Y', data) = '2018' then receita_liquida end) / 1e6, 2) as "2018"
, round(sum(case when strftime('%Y', data) = '2019' then receita_liquida end) / 1e6, 2) as "2019"
, round(sum(case when strftime('%Y', data) = '2020' then receita_liquida end) / 1e6, 2) as "2020"
from itens
group by 1
order by 1
;

-- 2.3 top 10 produtos por receita
select
  p.nome                                                                               as produto
, c.nome                                                                               as categoria
, sum(i.quantidade)                                                                    as unidades
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
, round(100.0 * (sum(i.receita_liquida) - sum(i.custo_total)) / sum(i.receita_liquida), 1) as margem_pct
from itens i
    join produto p   on p.id_produto = i.id_produto
    join categoria c on c.id_categoria = p.id_categoria
group by p.id_produto
order by sum(i.receita_liquida) desc
limit 10
;

-- 2.4 8 produtos com menor margem
select
  p.nome                                                                               as produto
, c.nome                                                                               as categoria
, p.valor_unitario
, p.custo_unitario
, round(100.0 * (sum(i.receita_liquida) - sum(i.custo_total)) / sum(i.receita_liquida), 1) as margem_pct
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
from itens i
    join produto p   on p.id_produto = i.id_produto
    join categoria c on c.id_categoria = p.id_categoria
group by p.id_produto
order by margem_pct
limit 8
;

-- 2.5 por categoria
select
  c.nome                                                                               as categoria
, count(distinct p.id_produto)                                                         as produtos
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
, round(100.0 * (sum(i.receita_liquida) - sum(i.custo_total)) / sum(i.receita_liquida), 1) as margem_pct
from itens i
    join produto p   on p.id_produto = i.id_produto
    join categoria c on c.id_categoria = p.id_categoria
group by c.id_categoria
order by sum(i.receita_liquida) desc
;

-- 2.6 por subcategoria (top 10)
select
  s.nome                                                                               as subcategoria
, count(distinct p.id_produto)                                                         as produtos
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
, round(100.0 * (sum(i.receita_liquida) - sum(i.custo_total)) / sum(i.receita_liquida), 1) as margem_pct
from itens i
    join produto p      on p.id_produto = i.id_produto
    join subcategoria s on s.id_subcategoria = p.id_subcategoria
group by s.id_subcategoria
order by sum(i.receita_liquida) desc
limit 10
;

-- 2.7 por continente e país (local do cliente)
select
  co.nome                                                                              as continente
, pa.nome                                                                              as pais
, count(distinct i.id_cliente)                                                         as clientes_ativos
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
, round(sum(i.receita_liquida) / count(distinct i.id_cliente), 0)                      as receita_por_cliente
from itens i
    join cliente cl    on cl.id_cliente = i.id_cliente
    join cidade ci     on ci.id_cidade = cl.id_cidade
    join estado e      on e.id_estado = ci.id_estado
    join pais pa       on pa.id_pais = e.id_pais
    join continente co on co.id_continente = pa.id_continente
group by pa.id_pais
order by co.nome, sum(i.receita_liquida) desc
;

-- 2.8 por filial e região
select
  f.fantasia                                                                           as filial
, r.nome                                                                               as regiao
, count(distinct i.id_nota)                                                            as notas
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
, round(100.0 * (sum(i.receita_liquida) - sum(i.custo_total)) / sum(i.receita_liquida), 1) as margem_pct
from itens i
    join filial f  on f.id_filial = i.id_filial
    join uf        on uf.id_uf = f.id_uf
    join regiao r  on r.id_regiao = uf.id_regiao
group by f.id_filial
order by sum(i.receita_liquida) desc
;

-- 2.9 por forma de pagamento (nível da nota)
select
  pg.forma                                                                             as forma_pagamento
, count(distinct i.id_nota)                                                            as notas
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(100.0 * sum(i.receita_liquida) / sum(sum(i.receita_liquida)) over (), 1)       as pct_receita
from itens i
    join pagamento pg on pg.id_pagamento = i.id_pagamento
group by pg.id_pagamento
order by sum(i.receita_liquida) desc
;

-- 2.10 tipo de cliente x classificação
select
  tc.nome                                                                              as tipo_cliente
, cl.classificacao
, count(distinct i.id_cliente)                                                         as clientes_ativos
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(sum(i.receita_liquida) / count(distinct i.id_cliente), 0)                      as receita_por_cliente
from itens i
    join cliente cl      on cl.id_cliente = i.id_cliente
    join tipo_cliente tc on tc.id_tipo_cliente = cl.id_tipo_cliente
group by tc.id_tipo_cliente, cl.classificacao
order by tc.nome, cl.classificacao
;

-- 2.11 por gerente
select
  g.nome                                                                               as gerente
, count(distinct ve.id_vendedor)                                                       as vendedores_ativos
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
, round(sum(i.receita_liquida) / count(distinct ve.id_vendedor) / 1e3, 0)              as receita_por_vendedor_mil
from itens i
    join vendedor ve on ve.id_vendedor = i.id_vendedor
    join gerente g   on g.id_gerente = ve.id_gerente
group by g.id_gerente
order by sum(i.receita_liquida) desc
;

-- 2.12 top 10 vendedores (por id: há nomes repetidos, ver 4.2)
select
  ve.id_vendedor
, ve.nome                                                                              as vendedor
, g.nome                                                                               as gerente
, round(sum(i.receita_liquida) / 1e6, 2)                                               as receita_mi
from itens i
    join vendedor ve on ve.id_vendedor = i.id_vendedor
    join gerente g   on g.id_gerente = ve.id_gerente
group by ve.id_vendedor
order by sum(i.receita_liquida) desc
limit 10
;

-- 2.13 concentração de clientes
with por_cliente as (
    select 
      id_cliente
    , sum(receita_liquida) as receita
    from itens
    group by id_cliente
), ordenado as (
    select
      receita
    , row_number() over (order by receita desc)                                                    as posicao
    , sum(receita) over (order by receita desc rows between unbounded preceding and current row)  as acumulado
    , sum(receita) over ()                                                                         as total
    from por_cliente
)
select
  count(*) as clientes_ativos
, round(100.0 * sum(case when posicao <= 10 then receita end) / max(total), 2) as top10_pct
, min(case when acumulado >= 0.5 * total then posicao end) as clientes_p_50pct
, min(case when acumulado >= 0.8 * total then posicao end) as clientes_p_80pct
from ordenado
;

-- 2.14 desconto e frete (ambos são atributos da nota)
select
  desconto_pct
, count(*) as notas
, round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_notas
, round(avg(frete), 1) as frete_medio
from nota
group by desconto_pct
order by desconto_pct
;


-- #############################################################################
-- 3. META x REALIZADO  (realizado = receita líquida provisória)
-- #############################################################################

-- 3.1 por ano: realizado pela data do pedido x pela data de faturamento
with m as (
  select 
    strftime('%Y', mes) as ano
  , sum(valor) as meta 
  from meta group by 1
  ), p as (
  select 
    strftime('%Y', data) as ano
  , sum(receita_liquida) as r 
  from itens group by 1
  ), f as (
  select 
    strftime('%Y', data_faturamento) as ano
  , sum(receita_liquida) as r 
  from itens group by 1
  )
select
  m.ano
, round(m.meta / 1e6, 2) as meta_mi
, round(p.r / 1e6, 2) as realizado_pedido_mi
, round(100.0 * p.r / m.meta, 1) as ating_pedido_pct
, round(f.r / 1e6, 2) as realizado_fat_mi
, round(100.0 * f.r / m.meta, 1) as ating_fat_pct
from m
    join p using (ano)
    join f using (ano)
order by m.ano
;

-- 3.2 por filial (2015-2020, data do pedido)
with r as (
  select 
    id_filial
  , sum(receita_liquida) as realizado 
  from itens group by 1
  ), m as (
  select 
    id_filial
  , sum(valor) as meta 
  from meta group by 1
  )
select
  f.fantasia as filial
, round(m.meta / 1e6, 2) as meta_mi
, round(r.realizado / 1e6, 2) as realizado_mi
, round(100.0 * r.realizado / m.meta, 1) as ating_pct
from filial f
    join m using (id_filial)
    join r using (id_filial)
order by f.id_filial
;

-- 3.3 filial x mês: em quantos meses cada filial ficou abaixo / dentro / acima da meta
with r as (
    select 
      id_filial
    , substr(data, 1, 7) || '-01' as mes
    , sum(receita_liquida) as realizado
    from itens
    group by 1, 2
), x as (
    select
      m.id_filial
    , m.mes
    , m.valor as meta
    , coalesce(r.realizado, 0) as realizado
    , 100.0 * coalesce(r.realizado, 0) / m.valor as ating
    from meta m
        left join r on r.id_filial = m.id_filial and r.mes = m.mes
)
select
  f.fantasia as filial
, count(*) as meses
, sum(ating < 90) as abaixo_90
, sum(ating >= 90 and ating <= 110) as entre_90_110
, sum(ating > 110) as acima_110
, round(min(ating), 1) as pior_pct
, round(max(ating), 1) as melhor_pct
from x
    join filial f using (id_filial)
group by f.id_filial
order by f.id_filial
;

-- 3.4 filial-meses mais extremos (6 piores e 6 melhores atingimentos de meta)
with r as (
    select 
      id_filial
    , substr(data, 1, 7) || '-01' as mes
    , sum(receita_liquida) as realizado
    from itens
    group by 1, 2
), x as (
    select
      f.fantasia as filial
    , m.mes
    , round(m.valor) as meta
    , round(coalesce(r.realizado, 0)) as realizado
    , round(100.0 * coalesce(r.realizado, 0) / m.valor, 1) as ating_pct
    from meta m
        join filial f using (id_filial)
        left join r on r.id_filial = m.id_filial and r.mes = m.mes
)
select * from (select * from x order by ating_pct limit 6)
union all
select * from (select * from x order by ating_pct desc limit 6)
;


-- #############################################################################
-- 4. QUALIDADE E CURIOSIDADES DOS DADOS (nada disso foi corrigido)
-- #############################################################################

-- 4.1 notas (checkouts) com mais de um cliente / vendedor / filial
select
  sum(clientes > 1) as notas_com_varios_clientes
, sum(vendedores > 1) as notas_com_varios_vendedores
, sum(filiais > 1) as notas_com_varias_filiais
, count(*) as notas
from (
    select
      id_nota
    , count(distinct id_cliente) as clientes
    , count(distinct id_vendedor) as vendedores
    , count(distinct id_filial) as filiais
    from venda
    group by id_nota
)
;

-- 4.2 vendedores com o mesmo nome e ids diferentes
select
  nome
, count(*) as ids
, group_concat(id_vendedor) as id_vendedor
from vendedor
group by nome
having count(*) > 1
;

-- 4.3 produtos com custo maior que o valor de venda
select id_produto, nome, valor_unitario, custo_unitario
from produto
where custo_unitario > valor_unitario
;

-- 4.4 clientes sem nenhuma compra
select cl.id_cliente, cl.nome, tc.nome as tipo_cliente, cl.classificacao
from cliente cl
    join tipo_cliente tc on tc.id_tipo_cliente = cl.id_tipo_cliente
where not exists (select 1 from venda v where v.id_cliente = cl.id_cliente)
;

-- 4.5 cidades com nome repetido no mesmo estado
select
  ci.nome as cidade
, e.nome as estado
, group_concat(ci.id_cidade) as id_cidade
, count(*) as ids
from cidade ci
    join estado e on e.id_estado = ci.id_estado
group by ci.nome, ci.id_estado
having count(*) > 1
;

-- 4.6 valores de meta idênticos em linhas diferentes
select
  valor
, count(*) as ocorrencias
, group_concat(substr(mes, 1, 7) || '/filial ' || id_filial, ', ') as onde
from meta
group by valor
having count(*) > 1
order by valor
;
