"""
Todas as chamadas HTTP do cliente aos 3 serviços ficam aqui.
A tela e a sincronização não sabem de URL, cabeçalho nem status HTTP.
"""
import requests

import config


class ErroSessao(Exception):
    """O servidor respondeu 401: o token venceu ou é inválido. É preciso fazer login de novo."""


class ErroRede(Exception):
    """Não deu para falar com o servidor (VM desligada, sem internet, serviço parado...)."""


# PADRÃO: Repository — o mesmo papel do RepositorioLocal, mas os dados vêm das APIs e não do SQLite
class RepositorioRemoto:

    def __init__(self):
        self.token = None

    def _chamar(self, metodo, url, **kwargs):
        cabecalhos = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            resposta = requests.request(metodo, url, headers=cabecalhos, timeout=config.TIMEOUT, **kwargs)
        except requests.RequestException as erro:
            raise ErroRede(f"Sem conexão com {url}: {erro.__class__.__name__}")
        if resposta.status_code == 401:
            raise ErroSessao(resposta.json().get("erro", "Sessão expirada"))
        if not resposta.ok:
            raise ErroRede(f"{url} respondeu {resposta.status_code}: {resposta.text[:200]}")
        return resposta.json()

    # ----- Identidade (Java) -----

    def login(self, registro, senha):
        """Devolve {"token": ..., "profissional": {...}} e guarda o token para as próximas chamadas."""
        resposta = self._chamar("POST", f"{config.URL_IDENTIDADE}/auth/login",
                                json={"registro": registro, "senha": senha})
        self.token = resposta["token"]
        return resposta

    def medicamentos(self):
        return self._chamar("GET", f"{config.URL_IDENTIDADE}/medicamento")

    # ----- Clínico (Python) -----

    def enviar_outbox(self, operacoes):
        return self._chamar("POST", f"{config.URL_CLINICO}/sync/push",
                            json={"dispositivo_id": config.DISPOSITIVO_ID, "operacoes": operacoes})

    def receber_novidades(self, desde):
        return self._chamar("GET", f"{config.URL_CLINICO}/sync/pull", params={"desde": desde or ""})

    # ----- Documentos (Node) -----

    def enviar_logs(self, logs):
        return self._chamar("POST", f"{config.URL_DOCUMENTOS}/log",
                            json={"dispositivo_id": config.DISPOSITIVO_ID, "logs": logs})
