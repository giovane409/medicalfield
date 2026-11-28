#!/bin/bash
# Liga os 3 serviços em segundo plano. O terminal fica livre, e cada serviço continua rodando
# mesmo se você fechar o SSH (nohup). O que cada um imprime vai para a pasta logs/.
# Uso:  bash scripts/iniciar_todos.sh
cd "$(dirname "$0")/.."
mkdir -p logs
bash scripts/parar_todos.sh > /dev/null 2>&1  # se já estavam ligados, desliga antes

cd identidade-java
nohup java -jar target/identidade.jar > ../logs/identidade.log 2>&1 &
echo $! > ../logs/identidade.pid   # $! = número do processo que acabou de ser ligado
cd ..

cd clinico-python
# -u: o Python escreve no log na hora, sem guardar em memória
nohup venv/bin/python -u app.py > ../logs/clinico.log 2>&1 &
echo $! > ../logs/clinico.pid
cd ..

cd documentos-node
nohup node server.js > ../logs/documentos.log 2>&1 &
echo $! > ../logs/documentos.pid
cd ..

sleep 4
bash scripts/status.sh
echo
echo "Portal: http://177.44.248.43:8083"
echo "Ver o log de um serviço ao vivo:  tail -f logs/clinico.log   (Ctrl+C para sair do tail)"
