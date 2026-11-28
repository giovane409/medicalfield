"""Lê o config.ini que fica na mesma pasta. Todo valor configurável do cliente sai daqui."""
import configparser
import os

PASTA = os.path.dirname(os.path.abspath(__file__))

_ini = configparser.ConfigParser()
_ini.read(os.path.join(PASTA, "config.ini"), encoding="utf-8")

URL_IDENTIDADE = _ini["servicos"]["identidade"]
URL_CLINICO = _ini["servicos"]["clinico"]
URL_DOCUMENTOS = _ini["servicos"]["documentos"]
TIMEOUT = int(_ini["servicos"]["timeout_segundos"])

DISPOSITIVO_ID = _ini["cliente"]["dispositivo_id"]
BANCO_LOCAL = os.path.join(PASTA, _ini["cliente"]["banco_local"])
INTERVALO_SINCRONIZACAO = int(_ini["cliente"]["intervalo_sincronizacao_segundos"])
