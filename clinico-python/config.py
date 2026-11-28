"""Lê o .env uma vez, quando o serviço sobe. Todo valor configurável sai daqui."""
import os

from dotenv import load_dotenv

# Procura o .env na pasta deste arquivo e coloca cada CHAVE=valor nas variáveis de ambiente
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


def pegar(chave):
    valor = os.getenv(chave)
    if not valor:
        raise RuntimeError(f"Falta a chave {chave} no arquivo .env")
    return valor


PORTA = int(pegar("PORTA"))
DB_URL = pegar("DB_URL")
JWT_SEGREDO = pegar("JWT_SEGREDO")

# Regra de conflito da sincronização: ULTIMA_ALTERACAO, SERVIDOR ou CLIENTE (ver conflito.py)
ESTRATEGIA_CONFLITO = pegar("ESTRATEGIA_CONFLITO")
