"""
Abre o cliente: liga as peças e mostra a tela de login.
Rodar no notebook:  python main.py
"""
import tkinter as tk

import config
from rede import SimuladorRede
from repositorio_local import RepositorioLocal
from repositorio_remoto import RepositorioRemoto
from sincronizacao import ServicoSincronizacao, SincronizadorOutbox
from tela import JanelaLogin, TelaPrincipal


class ObservadorLog:
    """Terceiro observador da rede: anota no log local cada troca de conexão (sobe depois pelo POST /log)."""

    def __init__(self, local):
        self.local = local

    def ao_mudar_conexao(self, online):
        self.local.registrar_log("FICOU_ONLINE" if online else "FICOU_OFFLINE", "chave Simular Conectividade")


def main():
    local = RepositorioLocal(config.BANCO_LOCAL)
    remoto = RepositorioRemoto()
    rede = SimuladorRede()
    servico = ServicoSincronizacao(local, remoto, rede)

    raiz = tk.Tk()
    raiz.withdraw()  # esconde a janela principal até o login dar certo
    login = JanelaLogin(raiz, remoto)
    raiz.wait_window(login)
    if not login.resultado:
        return

    profissional = login.resultado["profissional"]
    local.registrar_log("LOGIN", profissional["registro"])

    # Primeiro "receber dados": medicamentos e registros do servidor para o SQLite
    try:
        servico.receber()
    except Exception as erro:
        print("Não consegui receber os dados agora:", erro)

    tela = TelaPrincipal(raiz, local, remoto, rede, servico, profissional, config.INTERVALO_SINCRONIZACAO)

    # Inscreve os observadores da chave Online/Offline (ordem: log, rótulo da tela, sincronizador)
    rede.inscrever(ObservadorLog(local))
    rede.inscrever(tela)
    rede.inscrever(SincronizadorOutbox(servico, tela.avisar))

    raiz.deiconify()
    raiz.mainloop()


if __name__ == "__main__":
    main()
