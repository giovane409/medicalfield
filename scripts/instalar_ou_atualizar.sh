#!/bin/bash
# Baixa o código novo e prepara os 3 serviços (compila o Java, instala as bibliotecas do Python e do Node).
# Pode rodar quantas vezes quiser. Uso:  bash scripts/instalar_ou_atualizar.sh
set -e  # se um comando falhar, o script para ali e mostra o erro
cd "$(dirname "$0")/.."

echo "== 1/4 Baixando o código novo do GitHub"
git pull

echo "== 2/4 Compilando o serviço Java (identidade-java)"
(cd identidade-java && mvn -q package)

echo "== 3/4 Instalando as bibliotecas do serviço Python (clinico-python)"
(cd clinico-python && [ -d venv ] || python3 -m venv venv)
(cd clinico-python && venv/bin/pip install -q --disable-pip-version-check -r requirements.txt)

echo "== 4/4 Instalando as bibliotecas do serviço Node (documentos-node)"
(cd documentos-node && npm install --silent)

echo "Pronto. Para ligar tudo:  bash scripts/iniciar_todos.sh"
