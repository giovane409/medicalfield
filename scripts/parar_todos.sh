#!/bin/bash
# Desliga os 3 serviços ligados pelo iniciar_todos.sh. Uso:  bash scripts/parar_todos.sh
cd "$(dirname "$0")/.."
for servico in identidade clinico documentos; do
  if [ -f logs/$servico.pid ]; then
    kill "$(cat logs/$servico.pid)" 2>/dev/null && echo "$servico: desligado"
    rm -f logs/$servico.pid
  fi
done
