"""
Sincronização do cliente com o servidor.

- ServicoSincronizacao (Facade): um método sincronizar() que faz tudo, na ordem certa.
- SincronizadorOutbox (observador da rede): quando a conexão volta, chama a sincronização sozinho.
"""
from repositorio_remoto import ErroRede, ErroSessao


# PADRÃO: Facade — a tela chama só sincronizar(); as 4 chamadas e a ordem delas ficam escondidas aqui
class ServicoSincronizacao:

    def __init__(self, local, remoto, rede):
        self.local = local
        self.remoto = remoto
        self.rede = rede

    def sincronizar(self):
        """
        Ordem:
          1. envia a Outbox (POST /sync/push no Python);
          2. envia os logs locais (POST /log no Node);
          3. recebe as novidades clínicas (GET /sync/pull no Python);
          4. recebe os medicamentos (GET /medicamento no Java).
        Envia antes de receber para que o servidor já resolva os conflitos com a nossa versão.
        Devolve um texto curto para a tela mostrar.
        """
        if not self.rede.online:
            return "Offline: nada foi enviado. Os dados continuam guardados na fila."
        enviados = self.enviar_outbox()
        logs = self.enviar_logs()
        self.receber()
        return f"Sincronizado: {enviados} operação(ões) e {logs} log(s) enviados; dados recebidos."

    def enviar_outbox(self):
        pendentes = self.local.pendentes()
        if not pendentes:
            return 0
        resposta = self.remoto.enviar_outbox(pendentes)
        for item in resposta["resultados"]:
            # ERRO não sai da fila: será tentado de novo na próxima sincronização
            if item["resultado"] != "ERRO":
                self.local.marcar_enviado(item["op_id"], item["resultado"])
        return len(pendentes)

    def enviar_logs(self):
        logs = self.local.logs_pendentes()
        if not logs:
            return 0
        self.remoto.enviar_logs(logs)
        self.local.marcar_logs_enviados([l["id"] for l in logs])
        return len(logs)

    def receber(self):
        """Também é o botão "Receber dados" do roteiro: medicamentos e registros clínicos do servidor."""
        if not self.rede.online:
            return "Offline: não dá para receber dados agora."
        novidades = self.remoto.receber_novidades(self.local.ler_estado("ultimo_pull"))
        self.local.aplicar_novidades(novidades)
        self.local.gravar_estado("ultimo_pull", novidades["agora"])
        self.local.substituir_medicamentos(self.remoto.medicamentos())
        return "Dados recebidos do servidor."


class SincronizadorOutbox:
    """Observador do SimuladorRede: ao voltar a conexão, esvazia a Outbox sem ninguém clicar."""

    def __init__(self, servico, avisar):
        self.servico = servico
        self.avisar = avisar  # função da tela para mostrar mensagens

    def ao_mudar_conexao(self, online):
        if not online:
            return
        try:
            self.avisar(self.servico.sincronizar())
        except ErroSessao:
            self.avisar("Sessão expirada: faça login de novo. A fila continua guardada.", sessao_expirada=True)
        except ErroRede as erro:
            self.avisar(f"Falha ao sincronizar: {erro}. A fila continua guardada.")
