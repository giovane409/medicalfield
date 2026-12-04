# Documentação das APIs

Todas as rotas, exceto `POST /auth/login` e os arquivos do portal, exigem o cabeçalho
`Authorization: Bearer <token>`. Sem token, ou com token inválido ou vencido, a resposta é **401** `{"erro": "..."}`.
Erros de dados dão **400**, registro inexistente **404**. A coleção do Postman está em `postman/`.

**Swagger:** a mesma documentação, testável no navegador, está em `http://177.44.248.43:8083/docs`
(arquivo `documentos-node/openapi.json`). Faça o login, copie o token, clique em **Authorize** e cole.

## Identidade e Cadastros (Java, :8081)

| Método | Rota | Corpo | Resposta |
|---|---|---|---|
| POST | `/auth/login` | `{"registro": "CRM-12345", "senha": "senha123"}` | `200 {"token": "eyJ...", "profissional": {id, registro, tipo, nome}}` ou `401` |
| GET | `/medicamento` | | `200 [{id, nome, apresentacao, ativo, updatedAt}]` |
| POST | `/medicamento` | `{"nome": "Diazepam"*, "apresentacao": "ampola 5 mg/ml"}` | `201 {id, nome, apresentacao, ativo, updatedAt}` ou `400` sem nome |
| GET | `/profissional` | | `200 [{id, registro, tipo, nome, ativo}]` (sem o hash da senha) |

O token (JWT HS256) leva `sub` (id do profissional), `nome`, `tipo`, `registro` e `exp` (validade, `JWT_EXPIRACAO_MIN`).

## Clínico e Sincronização (Python, :8082)

| Método | Rota | Corpo / parâmetros | Resposta |
|---|---|---|---|
| POST | `/pessoa` | `{id?, nome*, cpf, data_nascimento, sexo, telefone, email}` | `201 {"id"}` |
| GET | `/pessoa` | | lista de pessoas |
| POST | `/prontuario` | `{id?, pessoa_id*, tipo_sanguineo, alergias, comorbidades, observacoes}` | `201 {"id"}` |
| GET | `/prontuario` | | todos os prontuários (com `pessoa_nome`) |
| GET | `/prontuario/{pessoa_id}` | | prontuário da pessoa ou `404` |
| POST | `/atendimento` | `{id?, pessoa_id*, data_hora*, local, pa_sistolica, pa_diastolica, freq_cardiaca, freq_respiratoria, temperatura, saturacao_o2, glicemia, glasgow_ocular, glasgow_verbal, glasgow_motora, manchester, start, observacoes, medicamentos: [{medicamento_id*, dose*, via, horario}]}` | `201 {"id"}` |
| GET | `/atendimento` | | todos os atendimentos, com `medicamentos` |
| GET | `/atendimento/{pessoa_id}` | | atendimentos de uma pessoa |
| GET | `/atendimento/{id}/completo` | | um atendimento com pessoa, prontuário e profissional (usado pelo PDF) |
| POST | `/sync/push` | `{dispositivo_id, operacoes: [{op_id, entidade: pessoa/prontuario/atendimento, dados: {...}}]}` | `{estrategia, resultados: [{op_id, entidade, id, resultado, detalhe}]}` |
| GET | `/sync/pull?desde=<ISO>` | | `{agora, pessoas, prontuarios, atendimentos}` alterados depois de `desde` |
| GET | `/auditoria` | | últimas 500 linhas de `auditoria_sync` |

`*` = obrigatório. `id?` = UUID; se faltar, o servidor cria (o cliente sempre manda).
O `profissional_id` vem sempre do token. O `glasgow_total` é calculado pelo servidor.
Valores de `resultado` no push: `APLICADO`, `DUPLICADO`, `CONFLITO_CLIENTE_VENCEU`, `CONFLITO_SERVIDOR_VENCEU`, `ERRO`.

## Documentos e Logs (JavaScript/Node.js, :8083)

| Método | Rota | Corpo | Resposta |
|---|---|---|---|
| GET | `/` | | portal (HTML, público, sem dados) |
| GET | `/config.json` | | endereços dos serviços para o portal (público, sem segredo) |
| GET | `/docs` | | documentação Swagger (pública; as rotas testadas nela continuam exigindo token) |
| GET | `/ficha/{atendimentoId}/pdf` | | arquivo PDF (download) |
| POST | `/ficha/{atendimentoId}/email` | `{"destinatario": "x@y.com"}` | `{"mensagem": "Ficha enviada para ..."}` |
| POST | `/log` | `{dispositivo_id, logs: [{id, data_hora, acao, detalhe}]}` | `201 {recebidos, novos}` |
| GET | `/log` | | `{acesso: [...], offline: [...]}` |
