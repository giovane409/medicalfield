# MedicalField

Prontuário médico de emergência com arquitetura offline-first.
Trabalho final de Arquiteturas de Software (Univates, 2026/B).

## Pastas
- `banco/`: scripts SQL do PostgreSQL central (rodar na ordem dos números).
- `identidade-java/`: serviço de Identidade e Cadastros (Java + Javalin, porta 8081). Login, token, medicamentos, profissionais.
- `clinico-python/`: serviço Clínico (Python + Flask, porta 8082). Pessoa, prontuário e atendimento.
- `postman/`: coleção para importar no Postman.

## Achar os padrões de projeto
```
grep -rn "PADRÃO:" --include=*.py --include=*.java --include=*.js .
```
