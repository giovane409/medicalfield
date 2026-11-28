"""
Os dois middlewares da corrente log → auth → rota.
Flask roda as funções de before_request na ordem em que foram registradas (ver app.py),
e as de after_request depois que a resposta foi montada.
"""
import time

import jwt
from flask import g, jsonify, request

import config
from repositorios import LogAcessoRepositorio

# Únicas rotas sem token. Neste serviço, nenhuma: o login fica no Java.
ROTAS_PUBLICAS = set()

_log_repositorio = LogAcessoRepositorio()


def log_inicio():
    """Elo 1, na ida: só anota a hora de chegada."""
    g.inicio = time.time()
    g.profissional_id = None


def autenticacao():
    """
    Elo 2: confere o cabeçalho "Authorization: Bearer <token>".
    Retornar uma resposta aqui faz o Flask parar a corrente: a rota nem roda.
    Retornar None deixa a requisição seguir.
    """
    if request.method == "OPTIONS" or request.path in ROTAS_PUBLICAS:
        return None

    cabecalho = request.headers.get("Authorization", "")
    if not cabecalho.startswith("Bearer "):
        return jsonify(erro="Token ausente"), 401
    token = cabecalho[len("Bearer "):]

    try:
        # Confere a assinatura com o MESMO segredo do Java e a validade (exp).
        # Não chama o serviço Java: o token se valida sozinho (D3).
        dados = jwt.decode(token, config.JWT_SEGREDO, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return jsonify(erro="Token inválido ou expirado"), 401

    g.profissional_id = dados["sub"]  # o log e as rotas usam
    return None


def log_fim(resposta):
    """Na volta: grava a linha já sabendo status, tempo e profissional (D9)."""
    tempo_ms = int((time.time() - g.get("inicio", time.time())) * 1000)
    profissional_id = g.get("profissional_id")
    print(f"[LOG] {request.remote_addr} {request.method} {request.path} -> "
          f"{resposta.status_code} ({tempo_ms} ms) profissional={profissional_id}")
    try:
        _log_repositorio.gravar(request.remote_addr, profissional_id, request.method,
                                request.path, resposta.status_code, tempo_ms)
    except Exception as erro:
        # A resposta já está pronta; se o banco falhar, só avisamos no console
        print(f"[LOG] não consegui gravar no banco: {erro}")
    return resposta


def cors(resposta):
    """Deixa o portal (que roda em outra porta) chamar este serviço pelo navegador."""
    resposta.headers["Access-Control-Allow-Origin"] = "*"
    resposta.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
    resposta.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resposta
