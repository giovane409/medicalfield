-- 03_sincronizacao_e_logs.sql: tabelas da sincronização offline (Python) e dos logs offline (Node)
--   psql -h localhost -U medicalfield -d medicalfield -f banco/03_sincronizacao_e_logs.sql

-- ============ Dono: serviço Clínico (Python, :8082) ============

-- Idempotência: cada operação da Outbox do cliente tem um op_id (UUID) único.
-- Se o mesmo op_id chegar de novo (o cliente reenviou porque não recebeu a resposta),
-- o servidor acha ele aqui e devolve o resultado da primeira vez, sem gravar de novo.
CREATE TABLE sync_operacao (
    op_id        UUID PRIMARY KEY,
    entidade     VARCHAR(30) NOT NULL,   -- pessoa, prontuario ou atendimento
    registro_id  UUID        NOT NULL,
    resultado    VARCHAR(40) NOT NULL,   -- APLICADO, CONFLITO_CLIENTE_VENCEU, CONFLITO_SERVIDOR_VENCEU
    recebido_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Rastreabilidade: uma linha para CADA operação recebida na sincronização,
-- inclusive as repetidas e as que deram erro. Quem, quando, o quê, de qual dispositivo e o resultado.
CREATE TABLE auditoria_sync (
    id               BIGSERIAL PRIMARY KEY,
    data_hora        TIMESTAMPTZ NOT NULL DEFAULT now(),
    profissional_id  UUID,
    dispositivo_id   VARCHAR(60),
    op_id            UUID,
    entidade         VARCHAR(30),
    registro_id      UUID,
    resultado        VARCHAR(40) NOT NULL,  -- os de sync_operacao + DUPLICADO e ERRO
    detalhe          TEXT
);

-- ============ Dono: serviço de Documentos e Logs (Node, :8083) ============

-- Logs que o cliente gravou no SQLite enquanto estava offline e enviou depois pelo POST /log.
CREATE TABLE log_offline (
    id               UUID PRIMARY KEY,     -- gerado no cliente: reenviar não duplica
    data_hora        TIMESTAMPTZ NOT NULL, -- quando aconteceu no cliente
    profissional_id  UUID,
    dispositivo_id   VARCHAR(60),
    acao             VARCHAR(60) NOT NULL, -- ex.: SALVAR_ATENDIMENTO, FICOU_OFFLINE
    detalhe          TEXT,
    recebido_em      TIMESTAMPTZ NOT NULL DEFAULT now()
);
