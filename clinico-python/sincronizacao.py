"""
Recebe a Outbox do cliente (POST /sync/push) e devolve as novidades do servidor (GET /sync/pull).

Formato do push:
{
  "dispositivo_id": "notebook-giovane",
  "operacoes": [
    {"op_id": "<uuid>", "entidade": "pessoa", "dados": {"id": "<uuid>", "nome": "...", "updated_at": "..."}},
    {"op_id": "<uuid>", "entidade": "atendimento", "dados": {..., "medicamentos": [...]}}
  ]
}

Para cada operação, em ordem:
 1. Idempotência: se o op_id já está em sync_operacao, não grava nada e responde DUPLICADO.
 2. Se o registro não existe no servidor: grava (APLICADO).
 3. Se já existe: chama a Strategy de conflito, que decide se vale a versão do cliente ou a do servidor.
 4. Grava o op_id em sync_operacao (na MESMA transação do dado) e uma linha em auditoria_sync.
"""
from banco import conectar
from conflito import fabrica_estrategia_conflito
from repositorios import (AtendimentoRepositorio, AuditoriaRepositorio, PessoaRepositorio,
                          ProntuarioRepositorio, SyncOperacaoRepositorio)

pessoas = PessoaRepositorio()
prontuarios = ProntuarioRepositorio()
atendimentos = AtendimentoRepositorio()
operacoes_feitas = SyncOperacaoRepositorio()
auditoria = AuditoriaRepositorio()

# Qual repositório cuida de cada entidade que pode vir na Outbox
REPOSITORIOS = {"pessoa": pessoas, "prontuario": prontuarios, "atendimento": atendimentos}


def receber_lote(corpo, profissional_id):
    """Processa todas as operações do lote e devolve o resultado de cada uma."""
    dispositivo_id = corpo.get("dispositivo_id")
    # A Factory lê o .env e entrega a Strategy pronta; aqui não existe "if" sobre qual regra usar
    estrategia = fabrica_estrategia_conflito()
    resultados = []
    for operacao in corpo.get("operacoes", []):
        resultados.append(_processar(operacao, profissional_id, dispositivo_id, estrategia))
    return {"estrategia": estrategia.nome, "resultados": resultados}


def _processar(operacao, profissional_id, dispositivo_id, estrategia):
    op_id = operacao.get("op_id")
    entidade = operacao.get("entidade")
    dados = dict(operacao.get("dados") or {})
    registro_id = dados.get("id")
    dados["profissional_id"] = profissional_id  # o responsável é sempre quem está no token (D12)

    try:
        if entidade not in REPOSITORIOS or not op_id or not registro_id:
            raise ValueError("Operação sem op_id, id ou com entidade desconhecida")
        repositorio = REPOSITORIOS[entidade]

        # Uma transação por operação: o dado e o registro do op_id entram juntos, ou nada entra
        with conectar() as conexao:
            # 1. Idempotência
            anterior = operacoes_feitas.buscar(op_id, conexao)
            if anterior is not None:
                resultado = "DUPLICADO"
                detalhe = f"op_id já processado antes, com resultado {anterior['resultado']}"
            else:
                no_servidor = repositorio.buscar(registro_id, conexao)
                if no_servidor is None:
                    # 2. Registro novo
                    _gravar(entidade, repositorio, dados, conexao, novo=True)
                    resultado, detalhe = "APLICADO", "registro novo"
                else:
                    # 3. Conflito: a Strategy decide
                    vencedor = estrategia.resolver(no_servidor, dados)
                    if vencedor == "CLIENTE":
                        _gravar(entidade, repositorio, dados, conexao, novo=False)
                        resultado = "CONFLITO_CLIENTE_VENCEU"
                    else:
                        resultado = "CONFLITO_SERVIDOR_VENCEU"
                    detalhe = (f"estratégia {estrategia.nome}; servidor alterado em {no_servidor['updated_at']}, "
                               f"cliente em {dados.get('updated_at')}")
                # 4. Lembra deste op_id para reconhecer um reenvio
                operacoes_feitas.registrar(op_id, entidade, registro_id, resultado, conexao)
    except Exception as erro:
        resultado, detalhe = "ERRO", str(erro).splitlines()[0]

    auditoria.registrar(profissional_id, dispositivo_id, op_id, entidade, registro_id, resultado, detalhe)
    return {"op_id": op_id, "entidade": entidade, "id": registro_id, "resultado": resultado, "detalhe": detalhe}


def _gravar(entidade, repositorio, dados, conexao, novo):
    """Monta o dicionário com todos os campos da tabela e chama salvar() ou atualizar()."""
    registro = {campo: dados.get(campo) for campo in repositorio.CAMPOS}
    registro.update(id=dados["id"], created_at=dados.get("created_at"), updated_at=dados.get("updated_at"))
    if entidade == "atendimento":
        # Glasgow total recalculado aqui também, como no POST /atendimento (D12)
        partes = [registro["glasgow_ocular"], registro["glasgow_verbal"], registro["glasgow_motora"]]
        registro["glasgow_total"] = sum(partes) if None not in partes else None
        medicamentos = [
            {"id": m["id"], "atendimento_id": dados["id"], "medicamento_id": m["medicamento_id"],
             "dose": m["dose"], "via": m.get("via"), "horario": m.get("horario") or dados["data_hora"]}
            for m in dados.get("medicamentos", [])
        ]
        if novo:
            repositorio.salvar(registro, medicamentos, conexao)
        else:
            repositorio.atualizar(registro, medicamentos, conexao)
    elif novo:
        repositorio.salvar(registro, conexao)
    else:
        repositorio.atualizar(registro, conexao)


def novidades(desde):
    """GET /sync/pull: tudo o que mudou no servidor depois de 'desde' (ou tudo, se vier vazio)."""
    with conectar() as conexao:
        agora = conexao.execute("SELECT now() AS agora").fetchone()["agora"]
    return {
        "agora": agora.isoformat(),  # o cliente guarda e manda de volta no próximo pull
        "pessoas": pessoas.listar(desde),
        "prontuarios": prontuarios.listar(desde),
        "atendimentos": atendimentos.listar(desde),
    }
