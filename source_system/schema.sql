-- Sistema da cooperativa (simulado). Sem dados pessoais, conforme o escopo (LGPD).

CREATE TABLE fazendas (
    fazenda_id VARCHAR(10) PRIMARY KEY,
    municipio VARCHAR(100) NOT NULL,
    uf CHAR(2) NOT NULL,
    latitude NUMERIC(8, 5) NOT NULL,
    longitude NUMERIC(8, 5) NOT NULL,
    area_total_ha NUMERIC(10, 2) NOT NULL
);

CREATE TABLE talhoes (
    talhao_id VARCHAR(15) PRIMARY KEY,
    fazenda_id VARCHAR(10) NOT NULL REFERENCES fazendas (fazenda_id),
    area_ha NUMERIC(10, 2) NOT NULL
);

CREATE TABLE plantios (
    plantio_id SERIAL PRIMARY KEY,
    talhao_id VARCHAR(15) NOT NULL REFERENCES talhoes (talhao_id),
    safra VARCHAR(9) NOT NULL,
    cultura VARCHAR(10) NOT NULL CHECK (cultura IN ('soja', 'milho')),
    area_plantada_ha NUMERIC(10, 2) NOT NULL,
    data_plantio DATE NOT NULL
);

CREATE TABLE colheitas (
    colheita_id SERIAL PRIMARY KEY,
    plantio_id INT NOT NULL REFERENCES plantios (plantio_id),
    data_colheita DATE NOT NULL,
    producao_sacas NUMERIC(12, 2) NOT NULL
);