# Roteiro de testes (17 passos do enunciado)

**Antes de começar (na VM):** `cd ~/medicalfield` e `bash scripts/iniciar_todos.sh` (os 3 devem aparecer como LIGADO).
**Portal:** http://177.44.248.43:8083 no navegador. **Cliente:** `python main.py` na pasta `cliente-python` do notebook.
Usuários: `CRM-12345`, `COREN-9876`, `SOC-0042`, todos com a senha `senha123`.

| # | Onde | O que fazer | O que deve aparecer |
|---|---|---|---|
| 1 | Portal | Entrar com `CRM-12345` / `senha123` | Abre o portal com o nome "Ana Souza" no topo |
| 2 | Portal | Aba **Resumo** (totais) e **Cadastros** | Totais de pacientes, prontuários, atendimentos e medicamentos; listas de medicamentos e profissionais |
| 3 | Portal | Aba **Prontuários** | Prontuários e pessoas do servidor |
| 4 | Portal | Aba **Atendimentos** | Lista de atendimentos com botões PDF e E-mail |
| 5 | Cliente | Abrir `python main.py` e entrar com `SOC-0042` / `senha123` | Janela principal com **ONLINE** em verde |
| 6 | Cliente | Botão **Receber dados** | Mensagem "Dados recebidos"; os medicamentos aparecem na aba Atendimento |
| 7 | Cliente | Online: aba Paciente → salvar um paciente; aba Atendimento → escolher o paciente, preencher sinais vitais, Glasgow, Manchester, START, adicionar um medicamento → **Salvar atendimento** | Mensagem "Sincronizado: ..." e "Na fila: 0"; na aba Registros, situação "sincronizado" |
| 8 | Portal | Aba **Atendimentos** (clicar de novo para recarregar) | O atendimento do passo 7 aparece |
| 9 | Portal | Aba **Cadastros** → **Novo medicamento** → nome e apresentação → **Salvar medicamento** (ou direto no banco, comando abaixo) | Mensagem "Medicamento ... cadastrado" |
| 10 | Portal | Abas **Cadastros** e **Atendimentos** | O medicamento novo aparece em Cadastros |
| 11 | Cliente | **Receber dados** | O medicamento novo aparece na lista da aba Atendimento |
| 12 | Cliente | Desmarcar **Simular Conectividade** (fica **OFFLINE** vermelho). Criar paciente + prontuário e registrar um atendimento | "Offline: ficou na fila..."; "Na fila: 3"; na aba Registros, "pendente (na fila)" |
| 13 | Portal | Abas **Prontuários** e **Atendimentos** | O cadastro novo **não** aparece |
| 14 | Cliente | Marcar **Simular Conectividade** de novo (ONLINE) | Sozinho, sem clicar em mais nada: "Sincronizado: 3 operação(ões)..." e "Na fila: 0" (Observer) |
| 15 | Portal | Abas **Prontuários** e **Atendimentos**; ver também **Auditoria** e **Logs** | O cadastro novo **aparece**; na Auditoria, 3 linhas APLICADO do dispositivo; em Logs, os logs offline (FICOU_OFFLINE, SALVAR_...) |
| 16 | Portal | Aba Atendimentos → botão **PDF** | Baixa `ficha-<id>.pdf` com paciente, sinais vitais, Glasgow, triagem e medicamentos |
| 17 | Portal | Botão **E-mail** → digitar o e-mail | "Ficha enviada para ..." e o e-mail chega com o PDF anexo |

**Passo 9 pelo banco (alternativa, na VM):**
```
psql -h localhost -U medicalfield -d medicalfield -c "INSERT INTO medicamento (id, nome, apresentacao) VALUES (gen_random_uuid(), 'Hidrocortisona', 'frasco 500 mg');"
```

## Demonstrações extras (se o professor pedir)

**Idempotência (reenviar não duplica):** no Postman, faça o login e envie duas vezes o mesmo `POST /sync/push`, com o mesmo `op_id`:
```json
{"dispositivo_id": "postman", "operacoes": [{"op_id": "11111111-aaaa-4aaa-8aaa-000000000001",
  "entidade": "pessoa", "dados": {"id": "11111111-bbbb-4bbb-8bbb-000000000001", "nome": "Teste Idempotência",
  "updated_at": "2026-12-01T10:00:00-03:00"}}]}
```
A primeira resposta é `APLICADO`; a segunda, `DUPLICADO`. Em Prontuários/Pessoas, só há uma pessoa com esse nome.

**Conflito (Strategy):**
1. No cliente, offline, abra um paciente existente na aba Paciente, mude as alergias e salve.
2. Na VM, mude o mesmo prontuário direto no banco, com hora mais nova:
   `psql -h localhost -U medicalfield -d medicalfield -c "UPDATE prontuario SET alergias='alterado no servidor', updated_at=now() WHERE pessoa_id=(SELECT id FROM pessoa WHERE nome='NOME DO PACIENTE');"`
3. Volte o cliente para online. Na Auditoria aparece `CONFLITO_SERVIDOR_VENCEU` (a alteração do servidor é mais nova).
4. Para trocar a regra: na VM, `nano clinico-python/.env`, mude `ESTRATEGIA_CONFLITO=CLIENTE`, salve e rode `bash scripts/iniciar_todos.sh`. Repita: agora dá `CONFLITO_CLIENTE_VENCEU`.

**Token:** no Postman, mude uma letra do token e chame `GET /medicamento` → 401. Cole o token em jwt.io: os dados aparecem (é assinatura, não criptografia).

**Log de acesso:** aba **Logs** do portal, ou na VM:
`psql -h localhost -U medicalfield -d medicalfield -c "SELECT data_hora, servico, ip, profissional_id, metodo, rota, status, tempo_ms FROM log_acesso ORDER BY id DESC LIMIT 20;"`
