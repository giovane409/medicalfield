"""
Serviço Clínico e Sincronização (porta 8082).
Aqui fica a ordem da corrente de middlewares e todas as rotas.
Rodar com: python app.py   (dentro do venv)
"""
import uuid

import psycopg
from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

import config
import middlewares
import sincronizacao
from repositorios import AtendimentoRepositorio, AuditoriaRepositorio, PessoaRepositorio, ProntuarioRepositorio

app = Flask(__name__)
app.json.ensure_ascii = False  # mostra "João" no JSON, e não "Jo\u00e3o"

# PADRÃO: Chain of Responsibility — log → auth → rota; cada elo faz sua parte ou barra a requisição
app.before_request(middlewares.log_inicio)     # elo 1: anota a hora de chegada
app.before_request(middlewares.autenticacao)   # elo 2: sem token válido, para aqui com 401
app.after_request(middlewares.cors)
app.after_request(middlewares.log_fim)         # na volta: grava o log já sabendo status, tempo e profissional

pessoas = PessoaRepositorio()
prontuarios = ProntuarioRepositorio()
atendimentos = AtendimentoRepositorio()
auditoria = AuditoriaRepositorio()


class DadoInvalido(Exception):
    """Erro de quem chamou a API (campo faltando, valor errado): vira 400."""


def ler_corpo(obrigatorios, opcionais):
    """
    Lê o JSON da requisição e devolve um dicionário com todos os campos.
    Campo opcional que não veio fica None. Campo obrigatório que não veio gera 400.
    """
    corpo = request.get_json(silent=True) or {}
    faltando = [c for c in obrigatorios if corpo.get(c) in (None, "")]
    if faltando:
        raise DadoInvalido("Campos obrigatórios faltando: " + ", ".join(faltando))
    dados = {c: corpo.get(c) for c in obrigatorios + opcionais}
    # O id (UUID) deve vir do cliente (D4). Se não vier (ex.: teste no Postman), criamos um aqui.
    dados["id"] = corpo.get("id") or str(uuid.uuid4())
    # O responsável é sempre quem está no token, nunca o que veio no corpo
    dados["profissional_id"] = g.profissional_id
    return dados


# ---------------- Pessoa ----------------

@app.post("/pessoa")
def criar_pessoa():
    pessoa = ler_corpo(["nome"], ["cpf", "data_nascimento", "sexo", "telefone", "email"])
    pessoas.salvar(pessoa)
    return jsonify(id=pessoa["id"]), 201


@app.get("/pessoa")
def listar_pessoas():
    return jsonify(pessoas.listar())


# ---------------- Prontuário ----------------

@app.post("/prontuario")
def criar_prontuario():
    prontuario = ler_corpo(["pessoa_id"], ["tipo_sanguineo", "alergias", "comorbidades", "observacoes"])
    prontuarios.salvar(prontuario)
    return jsonify(id=prontuario["id"]), 201


@app.get("/prontuario")
def listar_prontuarios():
    return jsonify(prontuarios.listar())


@app.get("/prontuario/<pessoa_id>")
def prontuario_da_pessoa(pessoa_id):
    prontuario = prontuarios.buscar_da_pessoa(pessoa_id)
    if prontuario is None:
        return jsonify(erro="Prontuário não encontrado"), 404
    return jsonify(prontuario)


# ---------------- Atendimento ----------------

@app.post("/atendimento")
def criar_atendimento():
    atendimento = ler_corpo(
        ["pessoa_id", "data_hora"],
        ["local", "pa_sistolica", "pa_diastolica", "freq_cardiaca", "freq_respiratoria",
         "temperatura", "saturacao_o2", "glicemia",
         "glasgow_ocular", "glasgow_verbal", "glasgow_motora",
         "manchester", "start", "observacoes"],
    )
    # Glasgow total = soma das três partes. Calculado aqui para nunca ficar inconsistente.
    partes = [atendimento["glasgow_ocular"], atendimento["glasgow_verbal"], atendimento["glasgow_motora"]]
    atendimento["glasgow_total"] = sum(partes) if None not in partes else None

    # Medicamentos dados no atendimento: lista de {medicamento_id, dose, via, horario}
    medicamentos = []
    for med in (request.get_json(silent=True) or {}).get("medicamentos", []):
        if not med.get("medicamento_id") or not med.get("dose"):
            raise DadoInvalido("Cada medicamento precisa de medicamento_id e dose")
        medicamentos.append({
            "id": med.get("id") or str(uuid.uuid4()),
            "atendimento_id": atendimento["id"],
            "medicamento_id": med["medicamento_id"],
            "dose": med["dose"],
            "via": med.get("via"),
            "horario": med.get("horario") or atendimento["data_hora"],
        })

    atendimentos.salvar(atendimento, medicamentos)
    return jsonify(id=atendimento["id"]), 201


@app.get("/atendimento")
def listar_atendimentos():
    return jsonify(atendimentos.listar())


@app.get("/atendimento/<pessoa_id>")
def atendimentos_da_pessoa(pessoa_id):
    return jsonify(atendimentos.listar_da_pessoa(pessoa_id))


@app.get("/atendimento/<atendimento_id>/completo")
def atendimento_completo(atendimento_id):
    """Um atendimento com pessoa, prontuário, profissional e medicamentos. O Node usa para montar o PDF."""
    atendimento = atendimentos.buscar_completo(atendimento_id)
    if atendimento is None:
        return jsonify(erro="Atendimento não encontrado"), 404
    return jsonify(atendimento)


# ---------------- Sincronização offline ----------------

@app.post("/sync/push")
def sync_push():
    """Recebe a Outbox do cliente. Detalhes em sincronizacao.py."""
    return jsonify(sincronizacao.receber_lote(request.get_json(silent=True) or {}, g.profissional_id))


@app.get("/sync/pull")
def sync_pull():
    """Devolve o que mudou no servidor desde a última vez (?desde=<data ISO>)."""
    return jsonify(sincronizacao.novidades(request.args.get("desde") or None))


@app.get("/auditoria")
def listar_auditoria():
    return jsonify(auditoria.listar())


# ---------------- Erros, sempre em JSON {"erro": "..."} ----------------

@app.errorhandler(DadoInvalido)
def erro_dado_invalido(erro):
    return jsonify(erro=str(erro)), 400


@app.errorhandler(psycopg.errors.IntegrityError)
@app.errorhandler(psycopg.errors.DataError)
def erro_do_banco(erro):
    # O banco recusou: pessoa_id que não existe, valor fora da regra (ex.: Glasgow 9), data mal escrita...
    return jsonify(erro="O banco recusou os dados: " + str(erro).splitlines()[0]), 400


@app.errorhandler(HTTPException)
def erro_http(erro):
    return jsonify(erro=erro.description), erro.code


@app.errorhandler(Exception)
def erro_interno(erro):
    print(f"[ERRO] {erro!r}")
    return jsonify(erro=f"Erro interno: {erro}"), 500


if __name__ == "__main__":
    # host 0.0.0.0 = aceita conexões de fora da VM (do notebook), não só de localhost
    app.run(host="0.0.0.0", port=config.PORTA)
