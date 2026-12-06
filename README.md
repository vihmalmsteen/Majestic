# [Majestic Report](https://app.powerbi.com/view?r=eyJrIjoiZGUxNmZhMDYtMGIxZC00MmNiLWFmNDMtYmRmMWYxOWU5ZGJiIiwidCI6IjNhMjEzMDVlLTk2ZjktNDEzMS1iYWMyLWQxYzlhN2ZiNTRlNSJ9)

Do Excel ao Power BI: uma planilha de vendas de uma exportadora vira um banco de dados normalizado, é explorada com SQL e com DAX, é modelada em estrela e termina num relatório de 9 páginas, com layout para celular.

![Análise Geral](assets/1_analise_geral.png)

---

## Sobre o projeto

A **Majestic** é uma exportadora de material escolar e eletrônicos (projetores, HDs, canetas, mochilas…) que vende para escolas e universidades em 4 continentes, a partir de 6 filiais no Brasil. A base cobre **2015 a 2020** e é um conjunto de dados de exemplo.

O objetivo foi percorrer o caminho completo de um projeto de BI, e não só desenhar um painel:

1. **Dados:** a planilha original e um arquivo de metas viram um banco **SQLite normalizado**.
2. **Exploração:** consultas **SQL** (no banco) e **DAX** (no modelo) respondem às mesmas perguntas.
3. **Modelagem:** o Power BI transforma duas tabelas planas numa **estrela** (dimensões e fatos), com calendário próprio.
4. **Relatório:** 9 páginas, tema pastel, barra lateral de navegação, simulador *what-if* e layout móvel.

| Escopo da base | |
|---|---|
| Período | 01/01/2015 a 31/12/2020 (pela data do pedido); faturamentos até 06/03/2021 |
| Volume | 260.603 itens de venda em 191.235 notas (checkouts), 2.811.489 unidades |
| Entidades | 11.272 clientes que compraram, 359 vendedores, 13 gerentes, 80 produtos (21 subcategorias, 8 categorias) |
| Geografia | 8 países em 4 continentes; 6 filiais (RJ, SC, SP, MG, PE, CE) |
| Resultado | Venda Bruta de **R$ 188,71 mi** e Receita Líquida de **R$ 54,19 mi** (margem de 28,7%) |

### Decisões de projeto

- **Uma nota é um checkout.** Uma `nota` agrupa N itens, e cliente, vendedor, filial e data de faturamento podem variar entre os itens da mesma nota. Isso é dado legítimo e **não foi "corrigido"**.
- **O calendário e as medidas ficam no Power BI**, não no banco. O banco guarda só dados. As duas views (`ftvendas_vw`, `ftmetas_vw`) fazem apenas junções.
- **As URLs de imagem ficam no banco** (bandeiras, fotos dos gerentes, ícones de subcategoria), como vieram da planilha.
- **A normalização é refeita dentro do Power BI.** O modelo lê as duas planilhas planas e deriva as dimensões por Power Query, em vez de depender de tabelas já separadas.
- **Os dados da origem não foram limpos.** As anomalias encontradas estão listadas em [Pontos de atenção](#pontos-de-atenção).

## Fluxo de dados

```mermaid
flowchart LR
    A["Majestic Exportadora Mini.xlsx<br/>+ Arquivo de Metas.txt"] -->|criar_banco.py| B[("majestic.db<br/>SQLite normalizado")]
    B --> C["views.sql<br/>ftvendas_vw / ftmetas_vw"]
    B -.-> D["exploratorias.sql<br/>27 consultas"]
    C -->|exportar_planilhas.py| E["ftvendas.xlsx<br/>ftmetas.xlsx"]
    E -->|"Power Query<br/>stgVendas / stgMetas"| F["Modelo em estrela<br/>Power BI"]
    F --> G["Relatório<br/>9 páginas + móvel"]
    F -.-> H["Abas de consulta DAX<br/>27 consultas"]
```

## Estrutura do repositório

```
.
├── Majestic.pbip                    projeto principal do Power BI (abre utils/Majestic.Report)
├── Majestic.pbix                    o relatório completo em arquivo único (9 páginas e layout móvel)
├── data/
│   ├── Majestic Exportadora Mini.xlsx   fonte original
│   ├── Arquivo de Metas.txt             metas mensais por filial (TSV)
│   ├── majestic.db                      banco gerado por criar_banco.py
│   ├── views.sql                        ftvendas_vw e ftmetas_vw (só junções)
│   ├── exploratorias.sql                27 consultas exploratórias em SQL
│   └── ftvendas.xlsx, ftmetas.xlsx      o que o Power BI lê
├── assets/                          capturas de tela e imagens da barra lateral
└── utils/
    ├── criar_banco.py               planilha + metas  ->  banco SQLite normalizado + views
    ├── exportar_planilhas.py        views  ->  ftvendas.xlsx e ftmetas.xlsx
    ├── Majestic.Report/             o relatório (formato PBIR)
    ├── Majestic.SemanticModel/      o modelo (formato TMDL) e as 27 abas de consulta DAX
    ├── Majestic Pastel.json         tema de cores
    └── Majestic - Analytics.*       relatório e modelo de referência (base visual)
```

## Banco de dados

O `criar_banco.py` lê a planilha e o arquivo de metas e cria o `majestic.db` do zero. Ao final, reconstrói as tabelas a partir do banco e as compara **linha a linha** com a planilha, para provar que a normalização não perdeu nem alterou nada.

| Grupo | Tabelas | Observação |
|---|---|---|
| Geografia | `continente` → `pais` → `estado` → `cidade` | `pais.bandeira_url` guarda a imagem da bandeira |
| Clientes | `tipo_cliente`, `cliente` | `classificacao` (A a D), `media_alunos` |
| Organização | `regiao` → `uf` → `filial` | 6 filiais |
| Produtos | `categoria`, `subcategoria`, `produto` | `subcategoria.imagem_url` |
| Equipe | `gerente` → `vendedor` | `gerente.imagem_url` (foto) |
| Pagamento | `pagamento` | Boleto, Cartão de Crédito, Transferência Bancária |
| Transações | `nota` → `venda` | `nota` (checkout): data, frete, `desconto_pct`, pagamento. `venda`: um item por linha |
| Metas | `meta` | 432 linhas = 72 meses × 6 filiais |

As duas views são o que o Power BI consome: **`ftvendas_vw`** (27 colunas, uma linha por item) e **`ftmetas_vw`** (7 colunas, uma linha por filial-mês).

## Modelo no Power BI

```mermaid
erDiagram
    dCalendario ||--o{ ftvendas : "data do pedido (ativa)"
    dCalendario ||--o{ ftvendas : "data de faturamento (inativa)"
    dCalendario ||--o{ ftmetas : mes
    dFilial ||--o{ ftvendas : id_filial
    dFilial ||--o{ ftmetas : id_filial
    dProduto ||--o{ ftvendas : produto
    dVendedor ||--o{ ftvendas : id_vendedor
    dPagamento ||--o{ ftvendas : forma_pgto
    dCliente ||--o{ ftvendas : cliente
    dLocal ||--o{ dCliente : cidade
```

| Tabela | Tipo | Conteúdo |
|---|---|---|
| `ftvendas` | Fato | Itens de venda: datas, quantidade, frete, desconto e as chaves das dimensões |
| `ftmetas` | Fato | Meta por filial e mês |
| `dCalendario` | Dimensão | Gerada em Power Query de 2015 a 2020 e marcada como tabela de datas |
| `dFilial` | Dimensão | Filial, região, estado, UF |
| `dProduto` | Dimensão | Produto, categoria, subcategoria, URL da imagem, valor e custo unitários |
| `dVendedor` | Dimensão | Vendedor, gerente, URL da foto |
| `dCliente` → `dLocal` | Dimensões | Cliente, tipo, classificação, média de alunos → cidade, país, continente, bandeira |
| `dPagamento` | Dimensão | Forma de pagamento |
| `AuxSubcategoria` | Auxiliar | Lista desconectada de subcategorias, para o cross-sell |
| `SIM*` (5) | Parâmetros | Controles do simulador (Quantidade, Preço, Custos, Frete, Desconto) |
| `TbMedidas` | Auxiliar | Opções do seletor de visão da aba Continental |
| `Medidas` | Medidas | As medidas DAX, numeradas |

**Como o modelo é construído.** Duas consultas de preparação (`stgVendas`, `stgMetas`) leem as planilhas. As dimensões saem delas por `Table.Distinct`, e `ftvendas`/`ftmetas` ficam só com chaves e valores. As relações usam chaves naturais: `cliente` e `produto` pelo nome, `id_vendedor` e `id_filial` pelo id. A data de faturamento tem uma relação **inativa**, usada por `USERELATIONSHIP` na medida de faturamento.

**O frete é rateado.** O frete é um atributo da nota, repetido em cada item. Somá-lo por linha contaria R$ 13,7 mi em vez dos R$ 10,04 mi reais. A coluna `frete_rateado` divide o frete da nota pelo número de itens dela.

**Imagens do Google Drive.** O Google bloqueia links `drive.google.com/uc?id=…` quando a imagem é pedida por outro site, como o Power BI. O Power Query de `dLocal` e `dVendedor` troca esses links por `lh3.googleusercontent.com/d/<id>`. O banco e as planilhas mantêm a URL original.

### Medidas principais

| Medida | Definição |
|---|---|
| `05 Total Venda Bruto` | Σ quantidade × valor unitário |
| `13 Total Desconto` | Σ quantidade × valor unitário × desconto% da nota |
| `07 Total do Custo` | Σ quantidade × custo unitário |
| `02 Frete Total` | Σ frete rateado (cada nota conta uma vez) |
| **`14 Receita Liquida`** | **Venda Bruta − (Custo + Frete + Desconto)** |
| `15 Margem de Lucro(%)` | Receita Líquida ÷ Venda Bruta |
| `16 Ticket Médio` | Venda Bruta ÷ número de notas |
| `11 Quantidade de Vendas` | Notas distintas (checkouts) |
| `18 Quantidade de Clientes Positivados` | Clientes distintos com compra |
| `57 Vendas Ano Atual` / `58 Meta do Ano` | Venda Bruta e meta do ano selecionado (ou do último ano) |
| `62 Variação Faturamento (%)` | Variação da Venda Bruta contra o ano anterior |
| `63 Total Faturamento Bruto` | Venda Bruta pela data de faturamento (× −1, para o gráfico espelhado) |
| `66 Receita Líquida YoY(%)` | Variação da Receita Líquida contra o mesmo período do ano anterior |
| `75` a `87` | Valores simulados e variações do Simulador |
| `88 Cross Número de Vendas` / `89 Cross Variacao (%)` | Notas em que duas subcategorias aparecem juntas |

> **A "Receita Líquida" do relatório inclui o custo.** Já a "receita líquida provisória" das consultas exploratórias é só Venda Bruta − Desconto. O `exploratorias.sql` e as abas de consulta DAX usam a provisória, para que os resultados sejam comparáveis entre si. Não confunda as duas com a medida `14`.

## Relatório

O relatório tem **9 páginas**: 7 na barra lateral, 1 oculta (Cross Sell Anual, acessada por botão) e 1 de tooltip. A maioria das páginas tem uma **segmentação de ano** no topo (exceto o Simulador e o Cross Sell). O tema é o `Majestic Pastel`, uma paleta pastel verificada para que cores vizinhas se distingam, inclusive em daltonismo.

**Navegação.** A barra lateral tem 7 ícones, na ordem: Análise Geral, Continental, Vendedores, Comparativa, Temporal, Simulador e Cross Sell. A página atual fica destacada. A barra é desenhada no fundo de cada página (os PNGs estão em `assets/barra_lateral/`), com botões de navegação invisíveis por cima. No Power BI Desktop, a navegação por botão exige **Ctrl + clique**.

### 1. Análise Geral
![Análise Geral](assets/1_analise_geral.png)

Visão executiva do período. Os cartões mostram Venda Bruta, quantidade, ticket médio, Receita Líquida e número de vendas. **Venda Bruta por Mês** soma cada mês do ano ao longo dos anos selecionados, e por isso mostra a sazonalidade. O mapa dimensiona cada continente pela Receita Líquida. **Indicadores por País** traz custo, receita, ticket e margem com a bandeira. Passar o mouse sobre uma categoria em **Venda Bruta por Categoria** abre a página de tooltip.

### 2. Análise Continental
![Análise Continental](assets/2_analise_continental.png)

Os quatro quadros (América do Norte, Europa, América do Sul e Oceania) seguem o **seletor de visão** do topo: Vendas Bruto, Qtde Clientes, Qtde Vendas ou Receita Líquida. Cada quadro tem o total do continente e um minigráfico mensal, em que os pontos destacam o menor e o maior mês. A bandeira e o percentual mostram o **país de maior margem** do continente.

### 3. Análise Vendedores
![Análise Vendedores](assets/3_analise_vendedores.png)

Os três gerentes de maior faturamento, com foto, nome e Venda Bruta. Abaixo, uma matriz de **Venda Bruta por gerente e ano**, com a participação percentual de cada gerente em cada ano.

### 4. Comparativa
![Comparativa](assets/4_comparativa.png)

Compara o ano com a **meta** e com o **ano anterior**. Os cartões trazem as vendas do ano, a meta, a variação sobre a meta, as vendas do ano anterior e a variação do faturamento. O gráfico de fitas cruza vendas, ano anterior e meta por mês. A tabela **Desempenho por Filial** usa um semáforo para a meta e uma seta para a variação sobre o ano anterior. O gráfico inferior é espelhado: a Venda Bruta (pela data do pedido) fica acima e o faturamento, abaixo.

### 5. Análise Temporal
![Análise Temporal](assets/5_analise_temporal.png)

A cascata mostra a variação anual da Receita Líquida. A matriz traz a quantidade por filial e ano. O **Resumo Mensal** reúne, por mês, as vendas, as quantidades, a Venda Bruta, o desconto, o frete, o custo, a Receita Líquida e o mesmo mês do ano anterior (PY), com a variação percentual sobre ele e sobre a meta.

### 6. Simulador
![Simulador](assets/6_simulador.png)

Um simulador *what-if*. Os cinco controles variam de −100% a +100% em passos de 2%. A coluna **Atual** mostra os números reais, **Simulação** mostra o cenário e **Variação** mostra a diferença.

| Controle | Efeito na simulação |
|---|---|
| Quantidade | Multiplica por (1 + x) a venda bruta e o custo |
| Preço | Multiplica por (1 + x) a venda bruta |
| Custos | Multiplica por (1 + x) o custo |
| Frete | Multiplica por (1 + x) o frete |
| **Desconto** | Multiplica o desconto atual por x: **100% mantém, 0% elimina** |

> O controle de **Desconto** funciona diferente dos outros. Sem selecionar nada, o valor é 0%, o que **zera o desconto** na simulação. Por isso, ao abrir a página, a Receita Líquida simulada já sobe R$ 17,95 mi. Para manter o desconto atual, coloque o controle em 100%.

### 7. Cross Sell e Cross Sell Anual

Mostra quais subcategorias aparecem **na mesma nota**. Escolhida uma subcategoria, as bolhas indicam em quantas notas ela aparece junto com cada uma das outras (medida `88`), e o funil mostra a participação sobre o total de notas (`89`). O botão **CROSS SELL MENSAL** abre a página Cross Sell Anual, com uma bolha por mês do ano, e **CROSS-SELL GERAL** volta.

### Tooltip
Página de tooltip ("Informativo por categoria"), aberta ao passar o mouse sobre o gráfico de categorias da Análise Geral: imagem da subcategoria, vendas, desconto, os 5 produtos com maior desconto e uma tabela de ticket e quantidade por produto.

### Layout móvel
<img src="assets/8_mobile.png" alt="Layout móvel" width="280">

As 7 páginas principais têm layout para celular (Exibir → Layout móvel): título, filtro de ano, KPIs em duas colunas e gráficos em largura total, empilhados em tela única de rolagem. **Ficaram de fora** do celular: a página Cross Sell Anual (12 bolhas), a página de tooltip e visuais muito largos, como a matriz de gerentes por ano e a tabela de indicadores por país.

## Consultas exploratórias

**SQL.** O arquivo `data/exploratorias.sql` tem 27 consultas em quatro blocos: visão geral (volume, itens por nota, prazo de faturamento), receita (por ano, mês, produto, categoria, continente, filial, pagamento, gerente e concentração de clientes), meta × realizado e qualidade dos dados. O primeiro bloco cria uma view temporária (`itens`) usada pelos demais.

**DAX.** As mesmas perguntas, em **27 abas** salvas no próprio modelo (`utils/Majestic.SemanticModel/DAXQueries/`). Para usá-las, abra a **Visão de consulta DAX** do Power BI Desktop (o ícone "DAX" na lateral esquerda) e escolha uma aba.

![Visão de consulta DAX](assets/7_dax.png)

Duas consultas não se reproduzem 1:1 em DAX, porque o modelo deriva as dimensões das vendas:

- **Clientes sem nenhuma compra:** o modelo só tem clientes que compraram (11.272 de 11.277), então o DAX devolve zero linhas.
- **Cidades com nome repetido no mesmo estado:** o modelo junta as cidades por nome (33 em vez de 34), então a duplicata fica invisível.

## Interpretação dos resultados

Os números abaixo usam as definições do relatório (Receita Líquida = Venda Bruta − Custo − Frete − Desconto), exceto onde dito o contrário.

### Em seis pontos

1. **O resultado depende de eletrônicos.** Eletrônicos são 60,1% da Venda Bruta, e só Projetores e HD Portátil somam 39,5%. A margem do negócio é de 28,7%.
2. **A meta foi superada todos os anos**, comparando-a com a Venda Bruta (de 109,8% a 123,4% da meta). 2020 teve a menor folga.
3. **2020 foi um ano de queda forte e generalizada:** −33,7% na Venda Bruta e −37,7% na Receita Líquida. Todas as filiais caíram de 42% a 45%, **exceto a Smart**.
4. **A exceção da Smart tem uma só origem:** a equipe do gerente Carlos. Sem ela, a Smart também cai 43,5%.
5. **O mercado é equilibrado em margem, concentrado em volume.** América do Norte e Europa são 73,4% da Venda Bruta. A margem varia pouco entre países (28,5% a 28,9%).
6. **A base de clientes é muito pulverizada** e a classificação A–D não diferencia receita.

### Evolução anual e metas

| Ano | Venda Bruta | Var. | Receita Líquida | Margem | Meta | Bruta ÷ Meta |
|---|---:|---:|---:|---:|---:|---:|
| 2015 | R$ 26,43 mi | – | R$ 7,37 mi | 27,9% | R$ 21,79 mi | 121,3% |
| 2016 | R$ 31,97 mi | +21,0% | R$ 9,17 mi | 28,7% | R$ 27,96 mi | 114,3% |
| 2017 | R$ 29,44 mi | −7,9% | R$ 8,30 mi | 28,2% | R$ 25,82 mi | 114,0% |
| 2018 | R$ 31,81 mi | +8,0% | R$ 9,18 mi | 28,9% | R$ 26,87 mi | 118,4% |
| 2019 | R$ 41,52 mi | +30,5% | R$ 12,43 mi | 29,9% | R$ 33,64 mi | 123,4% |
| 2020 | R$ 27,54 mi | −33,7% | R$ 7,74 mi | 28,1% | R$ 25,07 mi | 109,8% |
| **Total** | **R$ 188,71 mi** | | **R$ 54,19 mi** | **28,7%** | **R$ 161,16 mi** | **117,1%** |

- **2019 foi o pico e 2020 devolveu quase tudo:** de 2015 a 2020, a Venda Bruta cresceu só 4,2% e a Receita Líquida, 5,0%.
- **Cuidado com o "Total" da cascata** da Análise Temporal: ele mostra 23,18%, que é a **soma simples** dos percentuais anuais (24,46 − 9,47 + 10,52 + 35,41 − 37,74), e não o crescimento composto.
- **Sem sazonalidade forte:** cada mês do ano responde por 7,9% (fevereiro) a 8,7% (outubro) da Venda Bruta. O mais fraco é fevereiro, o mês mais curto do ano.
- **Prazo de faturamento:** de 20 a 65 dias entre o pedido e o faturamento, com média de 42,5 dias.

### Onde está a receita

| Continente | Venda Bruta | Participação | Margem |
|---|---:|---:|---:|
| América do Norte | R$ 75,95 mi | 40,2% | 28,8% |
| Europa | R$ 62,62 mi | 33,2% | 28,7% |
| América do Sul | R$ 33,12 mi | 17,5% | 28,6% |
| Oceania | R$ 17,03 mi | 9,0% | 28,6% |

Por país, Canadá (R$ 38,36 mi) e EUA (R$ 37,59 mi) lideram, seguidos de Alemanha (R$ 24,69 mi) e Portugal (R$ 22,40 mi). A margem é praticamente igual em todos os países, de 28,5% (Colômbia) a 28,9% (Suécia). Por isso, o destaque de "maior margem" da aba Continental é uma diferença de décimos de ponto percentual, e não um achado relevante.

### Produtos e margem

| Categoria | Venda Bruta | Participação | Margem |
|---|---:|---:|---:|
| Eletrônicos | R$ 113,40 mi | 60,1% | 29,3% |
| Material Básico | R$ 21,88 mi | 11,6% | 28,7% |
| Acessórios | R$ 21,38 mi | 11,3% | 33,3% |
| Artes Plásticas | R$ 12,05 mi | 6,4% | 35,4% |
| Docência | R$ 5,64 mi | 3,0% | 30,5% |
| Metal | R$ 5,29 mi | 2,8% | 25,8% |
| Extra-Classe | R$ 4,71 mi | 2,5% | −0,6% |
| Vestuário | R$ 4,37 mi | 2,3% | 6,5% |

- **Os maiores vendedores não são os de melhor margem.** O 4º produto em venda, o *HD Externo 4 Tb* (R$ 12,22 mi), tem margem de apenas 4,7%. Já o *HD Externo 2 Tb* tem 42,0% e o *Projetor 720* tem 31,7%, contra 20,6% do *Projetor 1080*.
- **O frete pesa muito em itens baratos.** Extra-Classe e Vestuário têm margem de 20,5% e 26,4% antes do frete, mas o rateio (dividido igualmente entre os itens da nota: em média R$ 38,50 por item, contra R$ 724 de venda por item) derruba para −0,6% e 6,5%. O mesmo acontece com produtos como *Cola 150 ml* (27,9% antes do frete, −8,0% depois), *Régua de letras*, *Esquadro Transparente* e *Tesoura Comum*, que ficam todos negativos. Entre os produtos, a margem vai de −42,4% a +66,5% (*Borracha Branca Protector P20*).
- **Um produto vende abaixo do custo.** O *Compasso Premium* (Acessórios) custa R$ 15,03 e é vendido a R$ 13,95, e por isso é negativo mesmo antes do frete (−17,2%), chegando a −42,4% depois dele.

### Equipe comercial

| Gerente | Venda Bruta | Participação | Vendedores | Venda por vendedor |
|---|---:|---:|---:|---:|
| Carmem | R$ 27,92 mi | 14,8% | 55 | R$ 0,51 mi |
| João | R$ 22,39 mi | 11,9% | 44 | R$ 0,51 mi |
| Joana | R$ 14,38 mi | 7,6% | 28 | R$ 0,51 mi |
| Carlos | R$ 13,58 mi | 7,2% | 18 | **R$ 0,75 mi** |

- **O ranking de gerentes reflete o tamanho da equipe.** Com exceção de Carlos, todos os gerentes fazem entre R$ 0,50 e R$ 0,53 mi por vendedor. Carmem lidera porque tem 55 vendedores.
- **A equipe de Carlos é o outlier de 2020.** Ela passou de R$ 2,07 mi (2019) para R$ 5,33 mi (2020), ou 19,4% da Venda Bruta do ano, contra cerca de 5% nos anos anteriores. Quase tudo foi vendido pela filial Smart. O salto vem de poucos vendedores: *Giovanna Castro* foi de R$ 0,13 mi para R$ 1,96 mi. Os três maiores vendedores do período são todos da equipe de Carlos.
- **Sem a equipe de Carlos, a queda de 2020 seria de 43,7%** (de R$ 39,45 mi para R$ 22,20 mi), e não de 33,7%.

### Filiais

| Filial | Venda Bruta | Meta (2015–2020) | Bruta ÷ Meta | Variação em 2020 |
|---|---:|---:|---:|---:|
| Atalanta | R$ 47,15 mi | R$ 37,68 mi | 125,2% | −42,5% |
| Smart | R$ 35,19 mi | R$ 29,53 mi | 119,1% | **+15,4%** |
| Jnunes | R$ 27,93 mi | R$ 24,32 mi | 114,8% | −43,7% |
| Atlantic | R$ 27,17 mi | R$ 23,45 mi | 115,9% | −43,8% |
| Tera | R$ 26,34 mi | R$ 23,42 mi | 112,5% | −45,2% |
| Global | R$ 24,93 mi | R$ 22,76 mi | 109,5% | −43,5% |

Em 2020, só a Jnunes ficou abaixo da meta do ano (−1,3%). Como a meta de 2020 também é menor que a de 2019, as filiais ainda bateram a meta mesmo com a queda.

### Clientes e vendas

- **Base pulverizada:** os 10 maiores clientes somam 0,33% da Venda Bruta. São necessários 3.608 clientes (32%) para chegar a 50% da receita e 7.160 (63,5%) para chegar a 80%. O ticket médio por cliente é de cerca de R$ 16,7 mil.
- **A classificação do cliente (A–D) não separa receita:** cada classe responde por 24,6% a 25,5% da Venda Bruta. O tipo de cliente também é equilibrado: universidade privada (27,2%), universidade pública (24,6%), escola secundária (24,2%) e escola fundamental (24,0%).
- **Pagamento:** boleto responde por 60,0% da Venda Bruta, cartão de crédito por 20,1% e transferência bancária por 19,9%.
- **Descontos:** toda nota tem desconto, de 5% a 14%. O mais comum é 8% (21,4% das notas), e a média é de 9,5% da Venda Bruta (R$ 17,95 mi). O frete médio é de R$ 52,50 por nota (R$ 10,04 mi no total).
- **A maioria das notas tem um item só:** 70,8% das notas têm 1 item, 23,2% têm 2 e 6,0% têm 3 ou mais. A média é de 1,36 item por nota.

### Cross-sell

Não aparece uma combinação de subcategorias com afinidade marcante. Os cinco pares mais frequentes (como Cadernos e Papéis + Lápis e Lapiseiras) aparecem em 0,41% a 0,50% das notas, e o *lift* de todos os pares fica entre 0,39 e 0,55, todos muito próximos. O tamanho das bolhas da aba Cross Sell acompanha, sobretudo, a **popularidade** de cada subcategoria (cada uma aparece em 3,4% a 10,0% das notas), e não uma afinidade específica entre pares.

### Como ler o Simulador

No cenário da captura (quantidade +10%, preço −8%, custos −10%, frete +12% e desconto em 0%), a Receita Líquida vai de R$ 54,19 mi para R$ 74,26 mi (+37,05%). **Quase tudo isso vem de zerar o desconto:** dos R$ 20,08 mi de ganho, R$ 17,95 mi são o desconto eliminado, e o resto (cerca de R$ 2,1 mi) vem do conjunto das outras alavancas.

## Pontos de atenção

**Sobre a leitura do relatório**

- **A meta é comparada com a Venda Bruta**, e não com a Receita Líquida. O atingimento (de 109,8% a 123,4%) tem de ser lido assim.
- **Sem selecionar um ano**, as medidas de meta e de "ano atual" usam o **último ano (2020)**, enquanto a coluna "Venda Anual" da tabela por filial soma todos os anos. Selecione um ano para comparar com a meta.
- **Faturamento fora do calendário:** 5.110 itens (3.967 notas, R$ 3,11 mi de Venda Bruta) foram faturados em 2021, depois do fim do calendário. Eles aparecem como **"(Em branco)"** nos gráficos pela data de faturamento.
- **Clientes:** a base tem 11.277 clientes, mas 5 nunca compraram. As medidas de "clientes na base" usam os 11.272 que compraram.

**Sobre a qualidade dos dados** (nada foi corrigido)

- **Notas com mais de um cliente, vendedor ou filial:** 18 notas têm mais de um cliente, 3.667 têm mais de um vendedor e 2.868 têm mais de uma filial (de 191.235). Isso é consequência de uma nota ser um checkout.
- **Vendedores com o mesmo nome e ids diferentes:** *Carlos Eduardo* (ids 789 e 948) e *Maria Valentina* (ids 658 e 817). Por isso o vendedor é identificado pelo id.
- **Subcategorias em duas categorias:** *Mochilas* e *Lancheiras* aparecem em duas categorias.
- **Cidade duplicada:** *San Diego* (Califórnia) existe com dois ids (507 e 510).
- **Metas anômalas:** a meta de dezembro de 2016 é de R$ 0,25 mi, contra R$ 1,2 a 3,8 mi nos outros meses de 2016. Três valores de meta se repetem em meses e filiais diferentes.
- **Produto com custo acima do preço:** *Compasso Premium*.

## Como reproduzir

**Requisitos:** Python 3 com `openpyxl` (`pip install openpyxl`) e um Power BI Desktop recente, com suporte a projetos (`.pbip`).

```bash
python utils/criar_banco.py          # recria data/majestic.db a partir da planilha e das metas (e valida)
python utils/exportar_planilhas.py   # gera data/ftvendas.xlsx e data/ftmetas.xlsx a partir das views
```

1. **Abra `Majestic.pbip`** no Power BI Desktop.
2. **Ajuste os caminhos das planilhas.** As consultas `stgVendas` e `stgMetas` guardam o caminho absoluto dos arquivos na máquina onde o projeto foi criado. Em **Transformar dados**, abra cada uma, edite a etapa **Origem** e aponte para `data/ftvendas.xlsx` e `data/ftmetas.xlsx`. Depois, clique em **Atualizar**.
3. **SQL:** abra `data/majestic.db` em qualquer cliente SQLite e rode `data/exploratorias.sql`.
4. **DAX:** as consultas já estão salvas no modelo; use as abas da Visão de consulta DAX do Power BI Desktop.

## Tecnologias

Python (`sqlite3`, `openpyxl`) · SQLite e SQL · Power BI (PBIP, PBIR e TMDL) · Power Query (M) · DAX
