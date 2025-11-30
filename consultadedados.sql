## CONSULTAS SQL PARA EXTRAÇÃO DOS DADOS

### Consulta Principal - Dados Consolidados de Manifestos e Itens

SELECT 
    m.id AS manifesto_id,
    m."codManifesto" AS codigo_manifesto,
    m."dataEmissao" AS data_emissao,
    m."dataTermoRecebimento" AS data_recebimento,
    
    -- Dados do Gerador (ANONIMIZADOS)
    g.id AS gerador_id,
    CONCAT('Gerador_', LPAD(g.id::text, 3, '0')) AS gerador_codigo,
    g."codIbge" AS gerador_cod_ibge,
    g.cidade AS gerador_cidade,
    g.estado AS gerador_uf,
    
    -- Dados do Destinador (ANONIMIZADOS)
    d.id AS destinador_id,
    CONCAT('Destinador_', LPAD(d.id::text, 3, '0')) AS destinador_codigo,
    d.cidade AS destinador_cidade,
    d.estado AS destinador_uf,
    
    -- Dados do Item/Resíduo
    i.id AS item_id,
    i.quantidade AS quantidade_original,
    i.quantidadeconvertida AS quantidade_toneladas,
    
    -- Dados do Resíduo
    r."tpre3Codigo" AS residuo_codigo,
    r."tpre3Descricao" AS residuo_descricao,
    r."tpre3Numero" AS residuo_numero,
    r."tpre1Descricao" AS residuo_categoria_nivel1,
    r."tpre2Descricao" AS residuo_categoria_nivel2,
    
    -- Classificação do Resíduo
    c."tpclaCodigo" AS classe_codigo,
    c."tpclaDescricao" AS classe_residuo,
    c."tpclaSigla" AS classe_sigla,
    ef."tpestCodigo" AS estado_fisico_codigo,
    ef."tpestDescricao" AS estado_fisico,
    ef."tpestSigla" AS estado_fisico_sigla,
    
    -- Tecnologia/Destinação
    t."tipoCodigo" AS tecnologia_codigo,
    t."tipoDescricao" AS tipo_destinacao,
    
    -- Unidade de Medida
    u."tpuniCodigo" AS unidade_codigo,
    u."tpuniDescricao" AS unidade_medida,
    u."tpuniSigla" AS unidade_sigla,
    
    -- Acondicionamento
    a."tipoCodigo" AS acondicionamento_codigo,
    a."tipoDescricao" AS tipo_acondicionamento

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id
INNER JOIN public."Destinador" d ON m.destinador = d.id
INNER JOIN public."Item" i ON i.manifesto = m.id
INNER JOIN public."ItemGerador" ig ON i."itemGerador" = ig.id
LEFT JOIN public."Residuo" r ON ig.residuo = r."tpre3Codigo"
LEFT JOIN public."Classe" c ON ig.classe = c."tpclaCodigo"
LEFT JOIN public."EstadoFisico" ef ON ig."estadoFisico" = ef."tpestCodigo"
LEFT JOIN public."Tecnologia" t ON ig.tecnologia = t."tipoCodigo"
LEFT JOIN public."Unidade" u ON ig.unidade = u."tpuniCodigo"
LEFT JOIN public."Acondicionamento" a ON ig.acondicionamento = a."tipoCodigo"

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'  -- Ajustar data inicial
  AND m."dataEmissao" <= '2024-11-30'  -- Ajustar data final
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')  -- Ajustar conforme necessário

ORDER BY m."dataEmissao", g.id, r."tpre3Descricao";


### Consulta - Frequência de Coletas por Gerador

SELECT 
    g.id AS gerador_id,
    CONCAT('Gerador_', LPAD(g.id::text, 3, '0')) AS gerador_codigo,
    g."codIbge" AS cod_ibge,
    g.cidade AS cidade,
    g.estado AS uf,
    COUNT(DISTINCT m.id) AS total_coletas,
    MIN(m."dataEmissao") AS primeira_coleta,
    MAX(m."dataEmissao") AS ultima_coleta,
    ROUND(
        CAST(
            EXTRACT(EPOCH FROM (MAX(m."dataEmissao"::timestamp) - MIN(m."dataEmissao"::timestamp))) / 86400 
            AS numeric
        ), 2
    ) AS dias_periodo,
    ROUND(
        COUNT(DISTINCT m.id)::numeric / 
        NULLIF(
            EXTRACT(EPOCH FROM (MAX(m."dataEmissao"::timestamp) - MIN(m."dataEmissao"::timestamp))) / 2592000,
            0
        ), 2
    ) AS coletas_por_mes

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'
  AND m."dataEmissao" <= '2024-11-30'
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')

GROUP BY g.id, g."codIbge", g.cidade, g.estado
ORDER BY total_coletas DESC;


### Consulta - Tempo entre Geração e Destinação

SELECT 
    m.id AS manifesto_id,
    m."codManifesto" AS codigo_manifesto,
    g.id AS gerador_id,
    CONCAT('Gerador_', LPAD(g.id::text, 3, '0')) AS gerador_codigo,
    d.id AS destinador_id,
    CONCAT('Destinador_', LPAD(d.id::text, 3, '0')) AS destinador_codigo,
    g.cidade AS gerador_cidade,
    d.cidade AS destinador_cidade,
    m."dataEmissao" AS data_emissao,
    m."dataTermoRecebimento" AS data_recebimento,
    CASE 
        WHEN m."dataTermoRecebimento" IS NOT NULL 
        THEN ROUND(
            CAST(
                EXTRACT(EPOCH FROM (m."dataTermoRecebimento"::timestamp - m."dataEmissao"::timestamp)) / 86400 
                AS numeric
            ), 2
        )
        ELSE NULL
    END AS dias_ate_destinacao,
    SUM(i.quantidadeconvertida) AS total_toneladas

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id
INNER JOIN public."Destinador" d ON m.destinador = d.id
INNER JOIN public."Item" i ON i.manifesto = m.id

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'
  AND m."dataEmissao" <= '2024-11-30'
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')

GROUP BY m.id, m."codManifesto", g.id, d.id, g.cidade, d.cidade,
         m."dataEmissao", m."dataTermoRecebimento"
ORDER BY m."dataEmissao";

### Consulta - Volume de Resíduos por Cidade (Código IBGE)
SELECT 
    g."codIbge" AS cod_ibge,
    g.cidade AS cidade,
    g.estado AS uf,
    COUNT(DISTINCT g.id) AS total_geradores,
    COUNT(DISTINCT m.id) AS total_manifestos,
    SUM(i.quantidadeconvertida) AS total_toneladas,
    ROUND(AVG(i.quantidadeconvertida), 3) AS media_toneladas_por_coleta,
    COUNT(DISTINCT r."tpre3Codigo") AS tipos_residuos_diferentes

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id
INNER JOIN public."Item" i ON i.manifesto = m.id
INNER JOIN public."ItemGerador" ig ON i."itemGerador" = ig.id
LEFT JOIN public."Residuo" r ON ig.residuo = r."tpre3Codigo"

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'
  AND m."dataEmissao" <= '2024-11-30'
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')

GROUP BY g."codIbge", g.cidade, g.estado
ORDER BY total_toneladas DESC;


### Consulta - Resíduos por Tipo
SELECT 
    r."tpre3Codigo" AS codigo_residuo,
    r."tpre3Numero" AS numero_residuo,
    r."tpre3Descricao" AS descricao_residuo,
    r."tpre1Descricao" AS categoria_nivel1,
    r."tpre2Descricao" AS categoria_nivel2,
    c."tpclaCodigo" AS classe_codigo,
    c."tpclaDescricao" AS classe_descricao,
    c."tpclaSigla" AS classe_sigla,
    COUNT(DISTINCT m.id) AS total_manifestos,
    COUNT(DISTINCT g.id) AS total_geradores,
    SUM(i.quantidadeconvertida) AS total_toneladas,
    ROUND(AVG(i.quantidadeconvertida), 3) AS media_toneladas,
    MIN(i.quantidadeconvertida) AS minimo_toneladas,
    MAX(i.quantidadeconvertida) AS maximo_toneladas,
    ROUND(STDDEV(i.quantidadeconvertida), 3) AS desvio_padrao_toneladas

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id
INNER JOIN public."Item" i ON i.manifesto = m.id
INNER JOIN public."ItemGerador" ig ON i."itemGerador" = ig.id
LEFT JOIN public."Residuo" r ON ig.residuo = r."tpre3Codigo"
LEFT JOIN public."Classe" c ON ig.classe = c."tpclaCodigo"

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'
  AND m."dataEmissao" <= '2024-11-30'
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')

GROUP BY r."tpre3Codigo", r."tpre3Numero", r."tpre3Descricao", 
         r."tpre1Descricao", r."tpre2Descricao",
         c."tpclaCodigo", c."tpclaDescricao", c."tpclaSigla"
ORDER BY total_toneladas DESC;

### Consulta - Série Temporal (Mensal)
SELECT 
    TO_CHAR(m."dataEmissao"::timestamp, 'YYYY-MM') AS ano_mes,
    EXTRACT(YEAR FROM m."dataEmissao"::timestamp) AS ano,
    EXTRACT(MONTH FROM m."dataEmissao"::timestamp) AS mes,
    COUNT(DISTINCT m.id) AS total_manifestos,
    COUNT(DISTINCT g.id) AS geradores_ativos,
    SUM(i.quantidadeconvertida) AS total_toneladas,
    ROUND(AVG(i.quantidadeconvertida), 3) AS media_toneladas_por_manifesto

FROM public."Manifesto" m
INNER JOIN public."Gerador" g ON m.gerador = g.id
INNER JOIN public."Item" i ON i.manifesto = m.id

WHERE m.filial = 1
  AND m."dataEmissao" >= '2024-06-01'
  AND m."dataEmissao" <= '2024-11-30'
  AND m."situacaoManifestoCodigo" NOT IN ('CANCELADO', 'REJEITADO')

GROUP BY TO_CHAR(m."dataEmissao"::timestamp, 'YYYY-MM'),
         EXTRACT(YEAR FROM m."dataEmissao"::timestamp),
         EXTRACT(MONTH FROM m."dataEmissao"::timestamp)
ORDER BY ano_mes;
