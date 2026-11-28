#!/bin/bash
# Mostra se cada serviço está respondendo. Sem token, a resposta certa é 401 (o auth barrou = está vivo).
# Uso:  bash scripts/status.sh
for par in "identidade 8081 /medicamento" "clinico 8082 /pessoa" "documentos 8083 /log"; do
  set -- $par
  codigo=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$2$3")
  if [ "$codigo" = "401" ]; then
    echo "$1 (porta $2): LIGADO"
  else
    echo "$1 (porta $2): DESLIGADO ou com erro (resposta: $codigo). Veja logs/$1.log"
  fi
done
