# Modelagem dos bancos

## Banco central (PostgreSQL) — `banco/01_esquema.sql`, `banco/03_sincronizacao_e_logs.sql`

Um banco só; cada tabela tem um serviço dono, que é o único que escreve nela (`log_acesso` é escrita pelos três).

```
 profissional (Java) ─────────────┐ (profissional_id: quem registrou)
   id PK, registro UNIQUE, tipo,  │
   nome, senha_hash, ativo        ▼
                              pessoa (Python) 1 ──── 1 prontuario (Python)
 medicamento (Java)             id PK, nome, cpf,       id PK, pessoa_id UNIQUE FK,
   id PK, nome, apresentacao,   data_nascimento,        tipo_sanguineo, alergias,
   ativo                        sexo, telefone, email   comorbidades, observacoes
       │                            │ 1
       │                            │
       │                            ▼ N
       │                        atendimento (Python)
       │                          id PK, pessoa_id FK, data_hora, local, sinais vitais,
       │                          glasgow_ocular/verbal/motora/total, manchester, start
       │                            │ 1
       │ 1                          ▼ N
       └──────────────────► atendimento_medicamento (Python)
                              id PK, atendimento_id FK, medicamento_id FK, dose, via, horario

 sync_operacao (Python)   op_id PK, entidade, registro_id, resultado         -> idempotência
 auditoria_sync (Python)  id, data_hora, profissional_id, dispositivo_id,
                          op_id, entidade, registro_id, resultado, detalhe   -> rastreabilidade
 log_acesso (todos)       id, data_hora, ip, profissional_id, metodo, rota,
                          status, tempo_ms, servico                          -> LGPD / acesso
 log_offline (JS/Node)       id PK, data_hora, profissional_id, dispositivo_id,
                          acao, detalhe, recebido_em                         -> logs feitos offline
```

- Ids são **UUID gerados no cliente**: o mesmo registro reenviado tem o mesmo id e não duplica.
- Toda tabela sincronizável tem `created_at`, `updated_at` e `profissional_id`.
- Regras no banco: `tipo` só CRM/COREN/SOCORRISTA; Glasgow ocular 1-4, verbal 1-5, motora 1-6, total 3-15; Manchester VERMELHO/LARANJA/AMARELO/VERDE/AZUL; START VERMELHO/AMARELO/VERDE/PRETO.

## Banco do cliente (SQLite) — `cliente-python/repositorio_local.py`

Cópia de `medicamento`, `pessoa`, `prontuario`, `atendimento`, `atendimento_medicamento` (mesmas colunas), mais:

| Tabela | Para quê |
|---|---|
| `outbox` | Fila de envio: `op_id` (chave de idempotência), `entidade`, `registro_id`, `dados` (JSON do registro), `criado_em`, `enviado_em`, `resultado` |
| `log_local` | Ações feitas no cliente (login, salvar, ficar offline/online); sobem pelo `POST /log` |
| `sync_estado` | Valores para lembrar, como a data do último `sync/pull` |
