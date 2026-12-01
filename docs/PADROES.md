# Padrões de projeto: onde estão e como explicar

Achar todos na hora, dentro da pasta do projeto:

```
grep -rn "PADRÃO:" --include=*.py --include=*.java --include=*.js --exclude-dir=node_modules --exclude-dir=venv .
```

| Padrão | Arquivo:linha | O que resolve aqui |
|---|---|---|
| **Repository** (obrigatório) | `cliente-python/repositorio_local.py:68` (`RepositorioLocal`) | A tela não sabe que existe SQLite; grava dado + Outbox numa transação |
| | `cliente-python/repositorio_remoto.py:18` (`RepositorioRemoto`) | A tela não sabe de URL nem HTTP |
| | `identidade-java/.../ProfissionalRepositorio.java:11`, `MedicamentoRepositorio.java:11`, `LogAcessoRepositorio.java:8` | SQL do Java fora das rotas |
| | `clinico-python/repositorios.py:54, 95, 144, 243, 259, 282` | Um repositório por tabela no Python |
| | `documentos-node/repositorios.js:9, 29` | Um repositório por tabela no Node |
| **Strategy** (obrigatório) | `clinico-python/conflito.py:20` (contrato `EstrategiaConflito`; concretas `UltimaAlteracaoVence`, `ServidorVence`, `ClienteVence`) | Cada regra de conflito é uma classe que herda de `EstrategiaConflito` e implementa `resolver()`; a sincronização (`sincronizacao.py`, `estrategia.resolver(...)`) só conhece o contrato |
| **Observer** (obrigatório) | `cliente-python/rede.py:7` (`SimuladorRede`) | Avisa os inscritos quando a chave muda; observadores: `SincronizadorOutbox` (`sincronizacao.py`), a tela (`ao_mudar_conexao` em `tela.py`) e `ObservadorLog` (`main.py`) |
| **Factory** (Simple Factory) | `clinico-python/conflito.py:57` (`fabrica_estrategia_conflito`) | Transforma o texto do `.env` na Strategy certa. É uma *Simple Factory* (uma função que decide qual classe criar), não o *Factory Method* do GoF |
| **Chain of Responsibility** | `identidade-java/.../App.java:22`, `clinico-python/app.py:20`, `documentos-node/server.js:16` | log → auth → rota; cada elo trata ou barra |
| **Facade** | `cliente-python/sincronizacao.py:10` (`ServicoSincronizacao.sincronizar`) | A tela chama um método; as 4 chamadas e a ordem ficam escondidas |

Termos que o professor pode chamar de padrão:
- **Outbox:** tabela `outbox` no SQLite; dado e fila gravados juntos.
- **Chave de idempotência:** `op_id` de cada operação, guardado em `sync_operacao` no servidor.
- **Middleware:** cada elo da Chain of Responsibility.
