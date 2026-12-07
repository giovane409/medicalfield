"""
Interface gráfica do cliente (Tkinter).
A tela só monta campos e chama: RepositorioLocal (gravar e ler), ServicoSincronizacao (sincronizar)
e SimuladorRede (a chave Online/Offline). Ela não tem SQL nem HTTP.
"""
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from repositorio_remoto import ErroRede, ErroSessao

NOVO = "(novo paciente)"


def hora_local(iso):
    """Mostra uma data ISO (que pode estar em UTC) no fuso do notebook."""
    if not iso:
        return "-"
    return datetime.fromisoformat(iso).astimezone().strftime("%d/%m/%Y %H:%M:%S")


def data_iso(texto):
    """Aceita 20/03/1985 ou 1985-03-20 e devolve 1985-03-20. Data inválida devolve None
    (assim o servidor nunca recebe um nascimento que o banco recusaria)."""
    for formato in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            pass
    return None


class JanelaLogin(tk.Toplevel):
    """Janela de login. Login sempre precisa de rede (a senha é conferida no serviço Java)."""

    def __init__(self, raiz, remoto, mensagem=""):
        super().__init__(raiz)
        self.title("MedicalField - Login")
        self.remoto = remoto
        self.resultado = None
        self.resizable(False, False)

        ttk.Label(self, text="MedicalField", font=("Arial", 16, "bold")).grid(row=0, column=0, columnspan=2, pady=10)
        if mensagem:
            ttk.Label(self, text=mensagem, foreground="red").grid(row=1, column=0, columnspan=2)
        ttk.Label(self, text="Registro (CRM, COREN ou SOC):").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        self.registro = ttk.Entry(self, width=25)
        self.registro.grid(row=2, column=1, padx=6)
        ttk.Label(self, text="Senha:").grid(row=3, column=0, sticky="e", padx=6, pady=4)
        self.senha = ttk.Entry(self, width=25, show="*")
        self.senha.grid(row=3, column=1, padx=6)
        ttk.Button(self, text="Entrar", command=self.entrar).grid(row=4, column=0, columnspan=2, pady=10)
        self.bind("<Return>", lambda _: self.entrar())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.registro.focus()
        self.grab_set()  # janela modal: só ela recebe cliques

    def entrar(self):
        try:
            self.resultado = self.remoto.login(self.registro.get().strip(), self.senha.get())
            self.destroy()
        except ErroSessao as erro:
            messagebox.showerror("Login", str(erro), parent=self)
        except ErroRede as erro:
            messagebox.showerror("Login", f"Sem conexão com o servidor.\n{erro}", parent=self)


class TelaPrincipal:

    def __init__(self, raiz, local, remoto, rede, servico, profissional, intervalo_segundos):
        self.raiz = raiz
        self.local = local
        self.remoto = remoto
        self.rede = rede
        self.servico = servico
        self.profissional = profissional
        self.intervalo_ms = intervalo_segundos * 1000
        self.medicamentos_da_ficha = []

        raiz.title("MedicalField - Cliente")
        raiz.geometry("900x680")
        self._montar_barra_superior()
        abas = ttk.Notebook(raiz)
        abas.pack(fill="both", expand=True, padx=8, pady=8)
        abas.add(self._aba_dados(abas), text="Dados no aparelho")
        abas.add(self._aba_paciente(abas), text="Paciente e prontuário")
        abas.add(self._aba_atendimento(abas), text="Atendimento")
        abas.add(self._aba_registros(abas), text="Registros locais e fila")
        abas.bind("<<NotebookTabChanged>>", lambda _: self.atualizar_listas())
        self.atualizar_listas()
        self.raiz.after(self.intervalo_ms, self._sincronizacao_automatica)

    # ---------------- barra de cima: usuário, chave Online/Offline, sincronizar ----------------

    def _montar_barra_superior(self):
        barra = ttk.Frame(self.raiz)
        barra.pack(fill="x", padx=8, pady=6)
        ttk.Label(barra, text=f"{self.profissional['nome']} ({self.profissional['registro']})",
                  font=("Arial", 10, "bold")).pack(side="left")

        # A chave do enunciado: "Simular Conectividade (Online / Offline)"
        self.online_var = tk.BooleanVar(value=self.rede.online)
        ttk.Checkbutton(barra, text="Simular Conectividade (Online)", variable=self.online_var,
                        command=lambda: self.rede.definir_online(self.online_var.get())).pack(side="left", padx=20)
        self.rotulo_status = tk.Label(barra, text="", font=("Arial", 10, "bold"), width=10)
        self.rotulo_status.pack(side="left")
        self.ao_mudar_conexao(self.rede.online)

        ttk.Button(barra, text="Sincronizar agora", command=self.sincronizar).pack(side="right")
        ttk.Button(barra, text="Receber dados", command=self.receber).pack(side="right", padx=6)
        self.rotulo_fila = ttk.Label(barra, text="")
        self.rotulo_fila.pack(side="right", padx=10)

        self.rotulo_mensagem = ttk.Label(self.raiz, text="", foreground="blue")
        self.rotulo_mensagem.pack(fill="x", padx=10)

    def ao_mudar_conexao(self, online):
        """A tela também é observadora do SimuladorRede: só troca a cor e o texto do rótulo."""
        self.rotulo_status.config(text="ONLINE" if online else "OFFLINE", bg="#2e7d32" if online else "#c62828",
                                  fg="white")

    def avisar(self, texto, sessao_expirada=False):
        self.rotulo_mensagem.config(text=texto)
        self.atualizar_listas()
        if sessao_expirada:
            self.pedir_login_de_novo()

    def pedir_login_de_novo(self):
        janela = JanelaLogin(self.raiz, self.remoto, "Sessão expirada. A fila continua guardada.")
        self.raiz.wait_window(janela)

    def sincronizar(self):
        self._executar(self.servico.sincronizar)

    def receber(self):
        self._executar(self.servico.receber)

    def _executar(self, acao):
        try:
            self.avisar(acao())
        except ErroSessao:
            self.avisar("Sessão expirada: faça login de novo. A fila continua guardada.", sessao_expirada=True)
        except ErroRede as erro:
            self.avisar(f"Falha ao falar com o servidor: {erro}. Os dados continuam guardados na fila.")

    def _sincronizacao_automatica(self):
        if self.rede.online and self.local.quantidade_pendente() > 0:
            self.sincronizar()
        self.raiz.after(self.intervalo_ms, self._sincronizacao_automatica)

    # ---------------- aba 0: o que está guardado no SQLite deste notebook ----------------

    def _aba_dados(self, pai):
        """Só leitura: pacientes, atendimentos e medicamentos que estão no banco local (SQLite)."""
        aba = ttk.Frame(pai, padding=10)
        self.rotulo_pacientes = ttk.Label(aba, font=("Arial", 11, "bold"))
        self.rotulo_pacientes.pack(anchor="w")
        self.tabela_pacientes = self._tabela(aba, [("nome", "Nome", 220), ("cpf", "CPF", 120),
                                                   ("nascimento", "Nascimento", 100), ("sexo", "Sexo", 50),
                                                   ("telefone", "Telefone", 120), ("email", "E-mail", 200)], 6)
        self.rotulo_atend_dados = ttk.Label(aba, font=("Arial", 11, "bold"))
        self.rotulo_atend_dados.pack(anchor="w", pady=(8, 0))
        self.tabela_atend_dados = self._tabela(aba, [("data", "Data e hora", 130), ("pessoa", "Paciente", 200),
                                                     ("pa", "PA", 70), ("fc", "FC", 50), ("spo2", "SpO2", 50),
                                                     ("glasgow", "Glasgow", 60), ("manchester", "Manchester", 90),
                                                     ("situacao", "Situação", 130)], 6)
        self.rotulo_meds = ttk.Label(aba, font=("Arial", 11, "bold"))
        self.rotulo_meds.pack(anchor="w", pady=(8, 0))
        self.tabela_meds = self._tabela(aba, [("nome", "Nome", 250), ("apresentacao", "Apresentação", 300)], 6)
        return aba

    def _tabela(self, pai, colunas, altura):
        tabela = ttk.Treeview(pai, columns=[c for c, _, _ in colunas], show="headings", height=altura)
        for coluna, titulo, largura in colunas:
            tabela.heading(coluna, text=titulo)
            tabela.column(coluna, width=largura)
        tabela.pack(fill="x", pady=2)
        return tabela

    def _atualizar_aba_dados(self, atendimentos):
        for tabela in (self.tabela_pacientes, self.tabela_atend_dados, self.tabela_meds):
            tabela.delete(*tabela.get_children())
        for p in self.pessoas:
            self.tabela_pacientes.insert("", "end", values=(
                p["nome"], p["cpf"] or "-", p["data_nascimento"] or "-", p["sexo"] or "-",
                p["telefone"] or "-", p["email"] or "-"))
        for a in atendimentos:
            pa = f"{a['pa_sistolica']}/{a['pa_diastolica']}" if a["pa_sistolica"] else "-"
            self.tabela_atend_dados.insert("", "end", values=(
                hora_local(a["data_hora"])[:16], a["pessoa_nome"], pa, a["freq_cardiaca"] or "-",
                a["saturacao_o2"] or "-", a["glasgow_total"] or "-", a["manchester"] or "-",
                "pendente (na fila)" if a["pendente"] else "sincronizado"))
        for m in self.medicamentos_disponiveis:
            self.tabela_meds.insert("", "end", values=(m["nome"], m["apresentacao"] or "-"))
        self.rotulo_pacientes.config(text=f"Pacientes ({len(self.pessoas)})")
        self.rotulo_atend_dados.config(text=f"Atendimentos ({len(atendimentos)})")
        self.rotulo_meds.config(text=f"Medicamentos ({len(self.medicamentos_disponiveis)})")

    # ---------------- aba 1: paciente e prontuário ----------------

    def _aba_paciente(self, pai):
        aba = ttk.Frame(pai, padding=10)
        ttk.Label(aba, text="Paciente:").grid(row=0, column=0, sticky="e")
        self.combo_paciente = ttk.Combobox(aba, state="readonly", width=50)
        self.combo_paciente.grid(row=0, column=1, columnspan=3, sticky="w", pady=4)
        self.combo_paciente.bind("<<ComboboxSelected>>", lambda _: self._carregar_paciente())

        self.campos_pessoa = self._campos(aba, 1, [
            ("nome", "Nome *"), ("cpf", "CPF"), ("data_nascimento", "Nascimento (DD/MM/AAAA)"),
            ("telefone", "Telefone"), ("email", "E-mail (para a ficha)")])
        ttk.Label(aba, text="Sexo").grid(row=6, column=0, sticky="e")
        self.combo_sexo = ttk.Combobox(aba, state="readonly", values=["", "M", "F", "O"], width=5)
        self.combo_sexo.grid(row=6, column=1, sticky="w", pady=2)

        ttk.Label(aba, text="Prontuário", font=("Arial", 11, "bold")).grid(row=7, column=0, sticky="w", pady=(14, 4))
        self.campos_prontuario = self._campos(aba, 8, [
            ("tipo_sanguineo", "Tipo sanguíneo"), ("alergias", "Alergias"),
            ("comorbidades", "Comorbidades"), ("observacoes", "Observações")])
        ttk.Button(aba, text="Salvar paciente e prontuário", command=self.salvar_paciente).grid(
            row=13, column=1, sticky="w", pady=12)
        return aba

    def _campos(self, pai, linha_inicial, lista, largura=50):
        campos = {}
        for i, (chave, rotulo) in enumerate(lista):
            ttk.Label(pai, text=rotulo).grid(row=linha_inicial + i, column=0, sticky="e", padx=4)
            entrada = ttk.Entry(pai, width=largura)
            entrada.grid(row=linha_inicial + i, column=1, columnspan=3, sticky="w", pady=2)
            campos[chave] = entrada
        return campos

    def _preencher(self, campos, dados):
        for chave, entrada in campos.items():
            entrada.delete(0, "end")
            entrada.insert(0, (dados or {}).get(chave) or "")

    def _carregar_paciente(self):
        pessoa_id = self._id_escolhido(self.combo_paciente)
        pessoa = self.local.buscar_pessoa(pessoa_id) if pessoa_id else None
        self._preencher(self.campos_pessoa, pessoa)
        self.combo_sexo.set((pessoa or {}).get("sexo") or "")
        self._preencher(self.campos_prontuario,
                        self.local.buscar_prontuario_da_pessoa(pessoa_id) if pessoa_id else None)

    def salvar_paciente(self):
        pessoa = {c: (e.get().strip() or None) for c, e in self.campos_pessoa.items()}
        if not pessoa["nome"]:
            messagebox.showwarning("Paciente", "Informe o nome.")
            return
        if pessoa["data_nascimento"]:
            pessoa["data_nascimento"] = data_iso(pessoa["data_nascimento"])
            if not pessoa["data_nascimento"]:
                messagebox.showwarning("Paciente", "Nascimento inválido. Use DD/MM/AAAA (ex.: 20/03/1985).")
                return
        pessoa["sexo"] = self.combo_sexo.get() or None
        pessoa["id"] = self._id_escolhido(self.combo_paciente)  # None = paciente novo
        prof = self.profissional["id"]
        pessoa_id = self.local.salvar_pessoa(pessoa, prof)
        prontuario = {c: (e.get().strip() or None) for c, e in self.campos_prontuario.items()}
        prontuario["pessoa_id"] = pessoa_id
        self.local.salvar_prontuario(prontuario, prof)
        self.local.registrar_log("SALVAR_PACIENTE", f"{pessoa['nome']} ({'online' if self.rede.online else 'offline'})")
        self._depois_de_gravar(f"Paciente {pessoa['nome']} gravado no banco local.")
        self.combo_paciente.set(NOVO)
        self._carregar_paciente()

    # ---------------- aba 2: atendimento ----------------

    def _aba_atendimento(self, pai):
        aba = ttk.Frame(pai, padding=10)
        ttk.Label(aba, text="Paciente *").grid(row=0, column=0, sticky="e")
        self.combo_paciente_atend = ttk.Combobox(aba, state="readonly", width=50)
        self.combo_paciente_atend.grid(row=0, column=1, columnspan=5, sticky="w", pady=4)

        self.campos_atend = {}
        geral = [("data_hora", "Data e hora *"), ("local", "Local")]
        vitais = [("pa_sistolica", "PA sistólica (mmHg)"), ("pa_diastolica", "PA diastólica (mmHg)"),
                  ("freq_cardiaca", "Freq. cardíaca (bpm)"), ("freq_respiratoria", "Freq. respiratória (irpm)"),
                  ("temperatura", "Temperatura (°C)"), ("saturacao_o2", "Saturação O2 (%)"),
                  ("glicemia", "Glicemia (mg/dL)")]
        for i, (chave, rotulo) in enumerate(geral):
            ttk.Label(aba, text=rotulo).grid(row=1 + i, column=0, sticky="e", padx=4)
            entrada = ttk.Entry(aba, width=30)
            entrada.grid(row=1 + i, column=1, columnspan=3, sticky="w", pady=2)
            self.campos_atend[chave] = entrada

        ttk.Label(aba, text="Sinais vitais", font=("Arial", 11, "bold")).grid(row=3, column=0, sticky="w", pady=(10, 2))
        for i, (chave, rotulo) in enumerate(vitais):
            linha, coluna = 4 + i // 2, (i % 2) * 2
            ttk.Label(aba, text=rotulo).grid(row=linha, column=coluna, sticky="e", padx=4)
            entrada = ttk.Entry(aba, width=10)
            entrada.grid(row=linha, column=coluna + 1, sticky="w", pady=2)
            self.campos_atend[chave] = entrada

        ttk.Label(aba, text="Escala de Glasgow", font=("Arial", 11, "bold")).grid(row=8, column=0, sticky="w", pady=(10, 2))
        self.glasgow = {}
        for i, (chave, rotulo, maximo) in enumerate([("glasgow_ocular", "Ocular", 4), ("glasgow_verbal", "Verbal", 5),
                                                     ("glasgow_motora", "Motora", 6)]):
            ttk.Label(aba, text=f"{rotulo} (1-{maximo})").grid(row=9, column=i * 2, sticky="e", padx=4)
            combo = ttk.Combobox(aba, state="readonly", width=4, values=[""] + [str(n) for n in range(1, maximo + 1)])
            combo.grid(row=9, column=i * 2 + 1, sticky="w")
            combo.bind("<<ComboboxSelected>>", lambda _: self._atualizar_glasgow())
            self.glasgow[chave] = combo
        self.rotulo_glasgow = ttk.Label(aba, text="Total: -", font=("Arial", 10, "bold"))
        self.rotulo_glasgow.grid(row=10, column=1, sticky="w")

        ttk.Label(aba, text="Triagem", font=("Arial", 11, "bold")).grid(row=11, column=0, sticky="w", pady=(10, 2))
        ttk.Label(aba, text="Manchester").grid(row=12, column=0, sticky="e", padx=4)
        self.combo_manchester = ttk.Combobox(aba, state="readonly", width=10,
                                             values=["", "VERMELHO", "LARANJA", "AMARELO", "VERDE", "AZUL"])
        self.combo_manchester.grid(row=12, column=1, sticky="w")
        ttk.Label(aba, text="START").grid(row=12, column=2, sticky="e", padx=4)
        self.combo_start = ttk.Combobox(aba, state="readonly", width=10,
                                        values=["", "VERMELHO", "AMARELO", "VERDE", "PRETO"])
        self.combo_start.grid(row=12, column=3, sticky="w")

        ttk.Label(aba, text="Medicamentos administrados", font=("Arial", 11, "bold")).grid(
            row=13, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self.combo_medicamento = ttk.Combobox(aba, state="readonly", width=30)
        self.combo_medicamento.grid(row=14, column=0, columnspan=2, sticky="w")
        ttk.Label(aba, text="Dose").grid(row=14, column=2, sticky="e")
        self.entrada_dose = ttk.Entry(aba, width=10)
        self.entrada_dose.grid(row=14, column=3, sticky="w")
        ttk.Label(aba, text="Via").grid(row=14, column=4, sticky="e")
        self.entrada_via = ttk.Entry(aba, width=12)
        self.entrada_via.grid(row=14, column=5, sticky="w")
        ttk.Button(aba, text="Adicionar", command=self._adicionar_medicamento).grid(row=14, column=6, padx=4)
        self.lista_medicamentos = tk.Listbox(aba, height=4, width=70)
        self.lista_medicamentos.grid(row=15, column=0, columnspan=6, sticky="w", pady=4)

        ttk.Label(aba, text="Observações").grid(row=16, column=0, sticky="e", padx=4)
        self.entrada_obs = ttk.Entry(aba, width=70)
        self.entrada_obs.grid(row=16, column=1, columnspan=5, sticky="w")
        ttk.Button(aba, text="Salvar atendimento", command=self.salvar_atendimento).grid(
            row=17, column=1, sticky="w", pady=12)
        self._limpar_atendimento()
        return aba

    def _atualizar_glasgow(self):
        valores = [c.get() for c in self.glasgow.values()]
        total = sum(int(v) for v in valores) if all(valores) else "-"
        self.rotulo_glasgow.config(text=f"Total: {total}")

    def _adicionar_medicamento(self):
        indice = self.combo_medicamento.current()
        dose = self.entrada_dose.get().strip()
        if indice < 0 or not dose:
            messagebox.showwarning("Medicamento", "Escolha o medicamento e informe a dose.")
            return
        med = self.medicamentos_disponiveis[indice]
        self.medicamentos_da_ficha.append({"medicamento_id": med["id"], "dose": dose,
                                           "via": self.entrada_via.get().strip() or None})
        self.lista_medicamentos.insert("end", f"{med['nome']} - {dose} - {self.entrada_via.get().strip()}")
        self.entrada_dose.delete(0, "end")
        self.entrada_via.delete(0, "end")

    def _numero(self, chave, tipo=int):
        texto = self.campos_atend[chave].get().strip().replace(",", ".")
        return tipo(texto) if texto else None

    def salvar_atendimento(self):
        pessoa_id = self._id_escolhido(self.combo_paciente_atend)
        if not pessoa_id:
            messagebox.showwarning("Atendimento", "Escolha o paciente (cadastre na primeira aba).")
            return
        try:
            # A hora digitada é a do relógio do notebook; astimezone() acrescenta o fuso (-03:00)
            data_hora = datetime.strptime(self.campos_atend["data_hora"].get().strip(), "%Y-%m-%d %H:%M")
            atendimento = {
                "pessoa_id": pessoa_id,
                "data_hora": data_hora.astimezone().isoformat(),
                "local": self.campos_atend["local"].get().strip() or None,
                "pa_sistolica": self._numero("pa_sistolica"), "pa_diastolica": self._numero("pa_diastolica"),
                "freq_cardiaca": self._numero("freq_cardiaca"),
                "freq_respiratoria": self._numero("freq_respiratoria"),
                "temperatura": self._numero("temperatura", float), "saturacao_o2": self._numero("saturacao_o2"),
                "glicemia": self._numero("glicemia"),
                "manchester": self.combo_manchester.get() or None, "start": self.combo_start.get() or None,
                "observacoes": self.entrada_obs.get().strip() or None,
            }
        except ValueError:
            messagebox.showerror("Atendimento", "Confira a data (AAAA-MM-DD HH:MM) e os números dos sinais vitais.")
            return
        for chave, combo in self.glasgow.items():
            atendimento[chave] = int(combo.get()) if combo.get() else None
        partes = [atendimento["glasgow_ocular"], atendimento["glasgow_verbal"], atendimento["glasgow_motora"]]
        atendimento["glasgow_total"] = sum(partes) if None not in partes else None

        self.local.salvar_atendimento(atendimento, self.medicamentos_da_ficha, self.profissional["id"])
        self.local.registrar_log("SALVAR_ATENDIMENTO",
                                 f"{self.combo_paciente_atend.get()} ({'online' if self.rede.online else 'offline'})")
        self._depois_de_gravar("Atendimento gravado no banco local.")
        self._limpar_atendimento()

    def _limpar_atendimento(self):
        for entrada in self.campos_atend.values():
            entrada.delete(0, "end")
        self.campos_atend["data_hora"].insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        for combo in list(self.glasgow.values()) + [self.combo_manchester, self.combo_start]:
            combo.set("")
        self._atualizar_glasgow()
        self.entrada_obs.delete(0, "end")
        self.medicamentos_da_ficha = []
        self.lista_medicamentos.delete(0, "end")

    # ---------------- aba 3: registros locais e fila ----------------

    def _aba_registros(self, pai):
        aba = ttk.Frame(pai, padding=10)
        ttk.Label(aba, text="Atendimentos no banco local", font=("Arial", 11, "bold")).pack(anchor="w")
        self.tabela_atend = ttk.Treeview(aba, columns=("data", "pessoa", "glasgow", "manchester", "start", "situacao"),
                                         show="headings", height=8)
        for coluna, titulo, largura in [("data", "Data e hora", 150), ("pessoa", "Paciente", 200),
                                        ("glasgow", "Glasgow", 70), ("manchester", "Manchester", 100),
                                        ("start", "START", 80), ("situacao", "Situação", 140)]:
            self.tabela_atend.heading(coluna, text=titulo)
            self.tabela_atend.column(coluna, width=largura)
        self.tabela_atend.pack(fill="x", pady=4)

        ttk.Label(aba, text="Fila de envio (Outbox)", font=("Arial", 11, "bold")).pack(anchor="w", pady=(10, 0))
        self.tabela_outbox = ttk.Treeview(aba, columns=("criado", "entidade", "registro", "enviado", "resultado"),
                                          show="headings", height=10)
        for coluna, titulo, largura in [("criado", "Criada em", 160), ("entidade", "Entidade", 90),
                                        ("registro", "Registro", 110), ("enviado", "Enviada em", 160),
                                        ("resultado", "Resultado no servidor", 200)]:
            self.tabela_outbox.heading(coluna, text=titulo)
            self.tabela_outbox.column(coluna, width=largura)
        self.tabela_outbox.pack(fill="both", expand=True, pady=4)
        return aba

    # ---------------- comuns ----------------

    def _depois_de_gravar(self, texto):
        """Online: a fila é enviada na hora. Offline: fica guardada até a conexão voltar."""
        if self.rede.online:
            self.sincronizar()
        else:
            self.avisar(texto + " Offline: ficou na fila para enviar quando a conexão voltar.")

    def _id_escolhido(self, combo):
        indice = combo.current()
        if indice <= 0 and combo is self.combo_paciente:
            return None  # (novo paciente)
        if indice < 0:
            return None
        lista = self.pessoas if combo is self.combo_paciente_atend else [None] + self.pessoas
        return lista[indice]["id"] if lista[indice] else None

    def atualizar_listas(self):
        self.pessoas = self.local.listar_pessoas()
        nomes = [f"{p['nome']}  [{p['id'][:8]}]" for p in self.pessoas]
        escolhido = self.combo_paciente.get()
        self.combo_paciente.config(values=[NOVO] + nomes)
        self.combo_paciente.set(escolhido if escolhido in nomes else NOVO)
        escolhido_atend = self.combo_paciente_atend.get()
        self.combo_paciente_atend.config(values=nomes)
        if escolhido_atend not in nomes:
            self.combo_paciente_atend.set("")

        self.medicamentos_disponiveis = self.local.listar_medicamentos()
        self.combo_medicamento.config(
            values=[f"{m['nome']} ({m['apresentacao'] or ''})" for m in self.medicamentos_disponiveis])

        atendimentos = self.local.listar_atendimentos()
        self._atualizar_aba_dados(atendimentos)
        self.tabela_atend.delete(*self.tabela_atend.get_children())
        for a in atendimentos:
            self.tabela_atend.insert("", "end", values=(
                hora_local(a["data_hora"])[:16], a["pessoa_nome"], a["glasgow_total"] or "-",
                a["manchester"] or "-", a["start"] or "-",
                "pendente (na fila)" if a["pendente"] else "sincronizado"))
        self.tabela_outbox.delete(*self.tabela_outbox.get_children())
        for o in self.local.listar_outbox():
            self.tabela_outbox.insert("", "end", values=(
                hora_local(o["criado_em"]), o["entidade"], o["registro_id"][:8],
                hora_local(o["enviado_em"]), o["resultado"] or "aguardando"))
        self.rotulo_fila.config(text=f"Na fila: {self.local.quantidade_pendente()}")
