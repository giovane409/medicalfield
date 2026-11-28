"""Abre conexões com o PostgreSQL. Cada linha volta como dicionário: {"nome": "Ana", ...}."""
import psycopg
from psycopg.rows import dict_row

import config


def conectar():
    # Cada chamada abre uma conexão nova; o "with" de quem chama faz commit e fecha.
    # É o jeito mais simples; num sistema grande usaríamos um pool de conexões.
    return psycopg.connect(config.DB_URL, row_factory=dict_row)
