-- 01_esquema.sql: tabelas do banco central (PostgreSQL)
-- Rodar uma vez, conectado como o usuário medicalfield:
--   psql -h localhost -U medicalfield -d medicalfield -f banco/01_esquema.sql
--
-- Um banco só, mas cada tabela tem um serviço "dono", que é o único que escreve nela (DECISOES.md, D2).
-- Os ids são UUID porque, mais tarde, o cliente vai gerar o id antes de enviar.
-- Assim, reenviar o mesmo registro não cria uma cópia (idempotência, D4).

-- ============ Dono: serviço de Identidade (Java, :8081) ============

-- Profissional de saúde que faz login.
-- registro já vem com o prefixo: CRM-12345, COREN-9876 ou SOC-0042 (D6).
-- senha_hash guarda só o hash BCrypt; a senha em texto nunca é gravada (D5).
CREATE TABLE profissional (
    id          UUID PRIMARY KEY,
    registro    VARCHAR(30)  NOT NULL UNIQUE,
    tipo        VARCHAR(20)  NOT NULL CHECK (tipo IN ('CRM', 'COREN', 'SOCORRISTA')),
    nome        VARCHAR(120) NOT NULL,
    senha_hash  VARCHAR(100) NOT NULL,
    ativo       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- Cadastro de apoio: o cliente baixa uma cópia para usar offline.
CREATE TABLE medicamento (
    id           UUID PRIMARY KEY,
    nome         VARCHAR(120) NOT NULL,
    apresentacao VARCHAR(120),            -- ex.: "ampola 10 mg/2 ml"
    ativo        BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ============ Todos os serviços escrevem aqui ============

-- Uma linha por requisição HTTP, gravada pelo middleware de log de cada serviço.
-- profissional_id fica vazio quando a requisição não tinha token válido (D9).
CREATE TABLE log_acesso (
    id              BIGSERIAL PRIMARY KEY,
    data_hora       TIMESTAMPTZ  NOT NULL DEFAULT now(),
    ip              VARCHAR(45),           -- 45 cabe um IPv6
    profissional_id UUID,
    metodo          VARCHAR(10)  NOT NULL,
    rota            VARCHAR(255) NOT NULL,
    status          INTEGER      NOT NULL,
    tempo_ms        INTEGER      NOT NULL,
    servico         VARCHAR(20)  NOT NULL  -- 'identidade', 'clinico' ou 'documentos'
);

-- ============ Dono: serviço Clínico (Python, :8082) ============
-- Toda tabela que vai sincronizar tem created_at, updated_at e o profissional responsável.
-- O updated_at é o que a regra de conflito vai comparar na Fase 6.

CREATE TABLE pessoa (
    id              UUID PRIMARY KEY,
    nome            VARCHAR(120) NOT NULL,
    cpf             VARCHAR(14),           -- pode faltar: vítima sem documento
    data_nascimento DATE,
    sexo            VARCHAR(1) CHECK (sexo IN ('M', 'F', 'O')),
    telefone        VARCHAR(20),
    email           VARCHAR(120),          -- para onde a ficha em PDF pode ser enviada
    profissional_id UUID NOT NULL REFERENCES profissional(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Um prontuário por pessoa: dados que valem para todos os atendimentos dela.
CREATE TABLE prontuario (
    id              UUID PRIMARY KEY,
    pessoa_id       UUID NOT NULL UNIQUE REFERENCES pessoa(id),
    tipo_sanguineo  VARCHAR(3),            -- ex.: O+, AB-
    alergias        TEXT,
    comorbidades    TEXT,
    observacoes     TEXT,
    profissional_id UUID NOT NULL REFERENCES profissional(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Um atendimento de socorro. Uma pessoa pode ter vários.
CREATE TABLE atendimento (
    id                UUID PRIMARY KEY,
    pessoa_id         UUID NOT NULL REFERENCES pessoa(id),
    data_hora         TIMESTAMPTZ NOT NULL,
    local             VARCHAR(200),
    -- sinais vitais
    pa_sistolica      INTEGER,             -- pressão arterial, mmHg
    pa_diastolica     INTEGER,
    freq_cardiaca     INTEGER,             -- batimentos por minuto
    freq_respiratoria INTEGER,             -- respirações por minuto
    temperatura       NUMERIC(4,1),        -- graus Celsius
    saturacao_o2      INTEGER,             -- %
    glicemia          INTEGER,             -- mg/dL
    -- Escala de Glasgow: ocular 1-4, verbal 1-5, motora 1-6, total 3-15
    glasgow_ocular    INTEGER CHECK (glasgow_ocular BETWEEN 1 AND 4),
    glasgow_verbal    INTEGER CHECK (glasgow_verbal BETWEEN 1 AND 5),
    glasgow_motora    INTEGER CHECK (glasgow_motora BETWEEN 1 AND 6),
    glasgow_total     INTEGER CHECK (glasgow_total BETWEEN 3 AND 15),
    -- triagens
    manchester        VARCHAR(10) CHECK (manchester IN ('VERMELHO', 'LARANJA', 'AMARELO', 'VERDE', 'AZUL')),
    start             VARCHAR(10) CHECK (start IN ('VERMELHO', 'AMARELO', 'VERDE', 'PRETO')),
    observacoes       TEXT,
    profissional_id   UUID NOT NULL REFERENCES profissional(id),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Medicamentos dados num atendimento (um atendimento pode ter vários).
CREATE TABLE atendimento_medicamento (
    id             UUID PRIMARY KEY,
    atendimento_id UUID NOT NULL REFERENCES atendimento(id),
    medicamento_id UUID NOT NULL REFERENCES medicamento(id),
    dose           VARCHAR(50) NOT NULL,   -- ex.: "10 mg"
    via            VARCHAR(30),            -- ex.: "intravenosa"
    horario        TIMESTAMPTZ NOT NULL
);

-- As tabelas da sincronização (sync_operacao, auditoria_sync) e de logs offline (log_offline)
-- entram nas Fases 5 e 6, num arquivo novo (03_...sql), para cada fase ficar separada.
