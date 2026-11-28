# MedicalField

Prontuário médico de emergência com arquitetura offline-first.
Trabalho final de Arquiteturas de Software (Univates, 2026/B).

## Pastas
- `banco/`: scripts SQL do PostgreSQL central (rodar na ordem dos números).
- `identidade-java/`: Identidade e Cadastros (Java + Javalin, porta 8081). Login, token, medicamentos, profissionais.
- `clinico-python/`: Clínico e Sincronização (Python + Flask, porta 8082). Pessoa, prontuário, atendimento, sync, auditoria.
- `documentos-node/`: Documentos e Logs (Node + Express, porta 8083). PDF, e-mail, logs offline e o portal (`public/`).
- `cliente-python/`: cliente do socorrista (Tkinter + SQLite). Roda no notebook.
- `scripts/`: instalar/atualizar, ligar, desligar e ver o status dos serviços na VM.
- `postman/`: coleção para importar no Postman.
- `docs/`: arquitetura, APIs, modelo dos bancos, roteiro de testes e padrões de projeto.

## Na VM
```
bash scripts/instalar_ou_atualizar.sh
bash scripts/iniciar_todos.sh
bash scripts/status.sh
bash scripts/parar_todos.sh
```

## No notebook (cliente)
```
cd cliente-python
python -m pip install -r requirements.txt
python main.py
```

## Achar os padrões de projeto
```
grep -rn "PADRÃO:" --include=*.py --include=*.java --include=*.js --exclude-dir=node_modules --exclude-dir=venv .
```
