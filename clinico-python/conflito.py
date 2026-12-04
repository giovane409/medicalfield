"""
Regras de conflito da sincronização.

Conflito = o mesmo registro (mesmo id) chegou do cliente, mas o servidor já tem uma versão
diferente dele (alguém alterou dos dois lados). Cada regra é uma classe com o mesmo método
resolver(), que devolve "CLIENTE" ou "SERVIDOR": qual versão fica valendo.
"""
from datetime import datetime

import config


def _como_data(valor):
    """O servidor guarda datetime; o cliente manda texto ISO. Coloca os dois no mesmo formato."""
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(valor)


# PADRÃO: Strategy — o contrato: toda regra de conflito herda desta classe e implementa resolver()
class EstrategiaConflito:
    """Interface da Strategy. A sincronização só conhece este método; não sabe qual regra está usando."""
    nome = None

    def resolver(self, no_servidor, recebido):
        """Recebe as duas versões do registro e devolve "CLIENTE" ou "SERVIDOR"."""
        raise NotImplementedError("Cada estratégia precisa implementar resolver()")


# As 3 estratégias concretas: trocam entre si porque cumprem o mesmo contrato
class UltimaAlteracaoVence(EstrategiaConflito):
    """Padrão do enunciado: vence quem alterou por último (updated_at mais recente)."""
    nome = "ULTIMA_ALTERACAO"

    def resolver(self, no_servidor, recebido):
        if _como_data(recebido["updated_at"]) > _como_data(no_servidor["updated_at"]):
            return "CLIENTE"
        return "SERVIDOR"


class ServidorVence(EstrategiaConflito):
    """O que já está no servidor nunca é sobrescrito pela sincronização."""
    nome = "SERVIDOR"

    def resolver(self, no_servidor, recebido):
        return "SERVIDOR"


class ClienteVence(EstrategiaConflito):
    """O que vem do campo sempre sobrescreve o servidor."""
    nome = "CLIENTE"

    def resolver(self, no_servidor, recebido):
        return "CLIENTE"


# PADRÃO: Factory (Simple Factory) — o único lugar que transforma o texto do .env em uma Strategy
def fabrica_estrategia_conflito(nome=None):
    estrategias = {
        "ULTIMA_ALTERACAO": UltimaAlteracaoVence,
        "SERVIDOR": ServidorVence,
        "CLIENTE": ClienteVence,
    }
    nome = nome or config.ESTRATEGIA_CONFLITO
    if nome not in estrategias:
        raise RuntimeError(f"ESTRATEGIA_CONFLITO inválida: {nome}. Use uma de: {', '.join(estrategias)}")
    return estrategias[nome]()
