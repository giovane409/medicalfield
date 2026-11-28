#!/bin/bash
# Testa as APIs dos 3 serviços de dentro da VM e mostra OK ou FALHOU em cada item.
# Não testa as telas (portal e cliente): essas continuam no roteiro (docs/ROTEIRO_TESTES.md).
# Ele cria pessoas de teste chamadas "Teste Script" e "Teste Offline" no banco.
# Uso:  bash scripts/testar_tudo.sh
#       bash scripts/testar_tudo.sh seu@email.com    (também envia a ficha por e-mail)
J=http://localhost:8081; P=http://localhost:8082; N=http://localhost:8083
OK=0; FALHAS=0

confere() {  # confere "descrição" "esperado" "obtido"
  if [ "$2" = "$3" ]; then echo "  OK      $1"; OK=$((OK+1))
  else echo "  FALHOU  $1  (esperado: $2, veio: $3)"; FALHAS=$((FALHAS+1)); fi
}
status() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
json() { python3 -c "import sys,json; d=json.load(sys.stdin); print($1)"; }
uuid() { python3 -c "import uuid; print(uuid.uuid4())"; }

echo "== Autenticação (Java)"
for reg in CRM-12345 COREN-9876 SOC-0042; do
  confere "login $reg" 200 "$(status -X POST $J/auth/login -H 'Content-Type: application/json' -d "{\"registro\":\"$reg\",\"senha\":\"senha123\"}")"
done
confere "login com senha errada dá 401" 401 "$(status -X POST $J/auth/login -H 'Content-Type: application/json' -d '{"registro":"CRM-12345","senha":"errada"}')"
TOKEN=$(curl -s -X POST $J/auth/login -H 'Content-Type: application/json' -d '{"registro":"CRM-12345","senha":"senha123"}' | json 'd["token"]')
A="Authorization: Bearer $TOKEN"

echo "== Todas as rotas exigem token"
for url in $J/medicamento $J/profissional $P/pessoa $P/atendimento $P/auditoria $N/log; do
  confere "sem token: $url" 401 "$(status $url)"
done
confere "token adulterado dá 401" 401 "$(status $J/medicamento -H "Authorization: Bearer ${TOKEN}x")"

echo "== Cadastros e listas (passos 2, 3 e 4)"
confere "GET /medicamento" 200 "$(status $J/medicamento -H "$A")"
confere "GET /profissional" 200 "$(status $J/profissional -H "$A")"
confere "GET /prontuario" 200 "$(status $P/prontuario -H "$A")"
confere "GET /atendimento" 200 "$(status $P/atendimento -H "$A")"
MED=$(curl -s $J/medicamento -H "$A" | json 'd[0]["id"]')

echo "== Registrar online (passo 7)"
PESSOA=$(uuid); ATEND=$(uuid)
confere "POST /pessoa" 201 "$(status -X POST $P/pessoa -H "$A" -H 'Content-Type: application/json' -d "{\"id\":\"$PESSOA\",\"nome\":\"Teste Script\",\"sexo\":\"M\"}")"
confere "POST /prontuario" 201 "$(status -X POST $P/prontuario -H "$A" -H 'Content-Type: application/json' -d "{\"pessoa_id\":\"$PESSOA\",\"alergias\":\"nenhuma\"}")"
confere "POST /atendimento" 201 "$(status -X POST $P/atendimento -H "$A" -H 'Content-Type: application/json' -d "{\"id\":\"$ATEND\",\"pessoa_id\":\"$PESSOA\",\"data_hora\":\"2026-11-28T15:00:00-03:00\",\"glasgow_ocular\":3,\"glasgow_verbal\":4,\"glasgow_motora\":6,\"manchester\":\"AMARELO\",\"start\":\"AMARELO\",\"medicamentos\":[{\"medicamento_id\":\"$MED\",\"dose\":\"1 mg\",\"via\":\"IV\"}]}")"
confere "Glasgow total calculado pelo servidor (3+4+6)" 13 "$(curl -s $P/atendimento/$PESSOA -H "$A" | json 'd[0]["glasgow_total"]')"

echo "== Sincronização offline (passos 12 a 15)"
OP=$(uuid); P2=$(uuid)
LOTE="{\"dispositivo_id\":\"script-teste\",\"operacoes\":[{\"op_id\":\"$OP\",\"entidade\":\"pessoa\",\"dados\":{\"id\":\"$P2\",\"nome\":\"Teste Offline\",\"updated_at\":\"2026-11-28T15:00:00-03:00\"}}]}"
confere "push: registro novo" APLICADO "$(curl -s -X POST $P/sync/push -H "$A" -H 'Content-Type: application/json' -d "$LOTE" | json 'd["resultados"][0]["resultado"]')"
confere "push repetido NÃO duplica (idempotência)" DUPLICADO "$(curl -s -X POST $P/sync/push -H "$A" -H 'Content-Type: application/json' -d "$LOTE" | json 'd["resultados"][0]["resultado"]')"
ANTIGO="{\"dispositivo_id\":\"script-teste\",\"operacoes\":[{\"op_id\":\"$(uuid)\",\"entidade\":\"pessoa\",\"dados\":{\"id\":\"$P2\",\"nome\":\"Versão antiga\",\"updated_at\":\"2020-01-01T00:00:00-03:00\"}}]}"
confere "conflito: versão mais antiga perde (ULTIMA_ALTERACAO)" CONFLITO_SERVIDOR_VENCEU "$(curl -s -X POST $P/sync/push -H "$A" -H 'Content-Type: application/json' -d "$ANTIGO" | json 'd["resultados"][0]["resultado"]')"
confere "GET /sync/pull" 200 "$(status "$P/sync/pull?desde=" -H "$A")"
confere "auditoria registrou as operações" True "$(curl -s $P/auditoria -H "$A" | json "len([a for a in d if a['registro_id']=='$P2'])>=3")"

echo "== Logs (POST /log e log_acesso)"
LOG="{\"dispositivo_id\":\"script-teste\",\"logs\":[{\"id\":\"$(uuid)\",\"data_hora\":\"2026-11-28T15:00:00-03:00\",\"acao\":\"TESTE_SCRIPT\",\"detalhe\":\"testar_tudo.sh\"}]}"
confere "POST /log" 201 "$(status -X POST $N/log -H "$A" -H 'Content-Type: application/json' -d "$LOG")"
confere "log de acesso tem linhas dos 3 serviços" 3 "$(curl -s $N/log -H "$A" | json "len({l['servico'] for l in d['acesso']})")"

echo "== Ficha (passos 16 e 17)"
curl -s -o /tmp/ficha_teste.pdf $N/ficha/$ATEND/pdf -H "$A"
confere "PDF gerado" "%PDF" "$(head -c 4 /tmp/ficha_teste.pdf)"
if [ -n "$1" ]; then
  echo "  (se o e-mail falhar, veja o motivo com:  tail -20 logs/documentos.log)"
  confere "e-mail enviado para $1" 200 "$(status -X POST $N/ficha/$ATEND/email -H "$A" -H 'Content-Type: application/json' -d "{\"destinatario\":\"$1\"}")"
else
  echo "  (pulado) e-mail: rode  bash scripts/testar_tudo.sh seu@email.com"
fi

echo
echo "Resultado: $OK OK, $FALHAS FALHOU"
