"""
Simulador de rede: guarda se o cliente está "online" ou "offline".
A chave da tela muda esse estado. Quando estiver offline, o cliente NÃO chama nenhum servidor.
"""


# PADRÃO: Observer — quem quer saber da conexão se inscreve; ninguém fica perguntando "voltou?"
class SimuladorRede:

    def __init__(self):
        self.online = True
        self.observadores = []

    def inscrever(self, observador):
        """O observador precisa ter o método ao_mudar_conexao(online)."""
        self.observadores.append(observador)

    def definir_online(self, online):
        if online == self.online:
            return
        self.online = online
        # Avisa todos os inscritos, na ordem em que se inscreveram
        for observador in self.observadores:
            observador.ao_mudar_conexao(online)
