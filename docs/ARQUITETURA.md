# MedicalField: arquitetura e tecnologias

Prontuário de emergência **offline-first**: o socorrista registra tudo no notebook mesmo sem internet,
e quando a conexão volta, os registros sobem para o servidor central sem duplicar e com auditoria.

## Desenho

```
 Notebook do socorrista                                   VM Univates (Ubuntu 26.04, 177.44.248.43)
 ┌────────────────────────────────┐   HTTP + JWT    ┌───────────────────────────────────────────┐
 │ Cliente (Python + Tkinter)     │ ──────────────► │ Identidade e Cadastros  Java 21 + Javalin │ :8081
 │  - ficha em abas               │                 │   login (BCrypt + JWT), medicamentos,     │
 │  - chave Online/Offline        │ ──────────────► │   profissionais                           │
 │  - SQLite local:               │                 │ Clínico e Sincronização Python + Flask    │ :8082
 │    dados + outbox + log_local  │ ──────────────► │   pessoa, prontuário, atendimento,        │
 └────────────────────────────────┘                 │   sync/push, sync/pull, auditoria         │
                                                    │ Documentos e Logs       Node 22 + Express │ :8083
 Navegador (Portal admin)  ───── HTTP + JWT ──────► │   PDF, e-mail, POST/GET /log, portal      │
  HTML + CSS + JS puro, servido pelo Node           └───────────────┬───────────────────────────┘
                                                                    │ SQL
                                                    ┌───────────────▼───────────────┐
                                                    │ PostgreSQL 18 (banco central) │ só localhost
                                                    └───────────────────────────────┘
          Node ──GET /atendimento/{id}/completo (repassa o token)──► Python   (para montar o PDF)
          Node ──SMTP smtp.gmail.com:587──► e-mail com a ficha em anexo
```

## Tecnologias

| Peça | Tecnologia | Por quê |
|---|---|---|
| Identidade e Cadastros | Java 21, Javalin 6, JDBC, jBCrypt, java-jwt | Servidor mínimo, sem anotações escondidas |
| Clínico e Sincronização | Python 3, Flask, psycopg 3, PyJWT | A sincronização fica na mesma linguagem do cliente |
| Documentos e Logs + portal | Node 22, Express 5, pdfkit, nodemailer, pg | PDF e e-mail com bibliotecas maduras |
| Banco central | PostgreSQL 18 | Um banco, com um serviço "dono" por tabela |
| Cliente | Python + Tkinter + SQLite + requests | Tkinter e SQLite já vêm no Python |
| Portal | HTML, CSS e JavaScript puros | Sem framework para explicar |
| Autenticação | JWT HS256 com segredo compartilhado | Cada serviço valida sozinho |

## Requisitos do enunciado e onde estão

| Requisito | Onde |
|---|---|
| 3 serviços em linguagens diferentes | `identidade-java/`, `clinico-python/`, `documentos-node/` |
| Banco central + banco embarcado | PostgreSQL (`banco/`) + SQLite (`cliente-python/repositorio_local.py`) |
| Roda na VM, sem contêiner | `scripts/iniciar_todos.sh` |
| Todas as rotas autenticadas exceto login | `Autenticacao.java`, `clinico-python/middlewares.py`, `documentos-node/middlewares.js` |
| Login com CRM, COREN ou ID de Socorrista | `profissional.registro` (`CRM-12345`, `COREN-9876`, `SOC-0042`) |
| Log de acesso em todos os serviços | tabela `log_acesso`, gravada pelo middleware de log de cada serviço |
| Cliente com ficha e chave Online/Offline | `cliente-python/tela.py` |
| Outbox, idempotência, auditoria, conflito | cliente: `repositorio_local.py` e `sincronizacao.py`; servidor: `clinico-python/sincronizacao.py` e `conflito.py` |
| Portal administrativo | `documentos-node/public/` |
| PDF e e-mail com anexo | `documentos-node/ficha.js` e `email.js` |
| POST /log com logs offline | `documentos-node/server.js` + tabela `log_offline` |
| Padrões de projeto | `docs/PADROES.md` |

## Fluxo de uma gravação (cliente)

1. O socorrista clica em **Salvar atendimento** (`tela.py`).
2. `RepositorioLocal.salvar_atendimento` grava no SQLite o atendimento, os medicamentos e uma operação na `outbox`, **na mesma transação**.
3. **Online:** a tela chama `ServicoSincronizacao.sincronizar()` na hora. **Offline:** nada é enviado; a fila cresce.
4. Quando a chave volta para Online, o `SimuladorRede` avisa os observadores; o `SincronizadorOutbox` chama `sincronizar()` sozinho.
5. `sincronizar()` envia a fila (`POST /sync/push`), os logs locais (`POST /log`) e recebe as novidades (`GET /sync/pull` e `GET /medicamento`).
6. No servidor, para cada operação: se o `op_id` já existe em `sync_operacao`, responde `DUPLICADO`; se o registro é novo, grava (`APLICADO`); se já existe, a Strategy decide quem vence. Tudo vira uma linha em `auditoria_sync`.
