"""
Banco local do cliente (SQLite, um arquivo no notebook).
A tela nunca escreve SQL: ela chama os métodos daqui.

Regra mais importante (Outbox): toda gravação de dado clínico faz DUAS coisas na MESMA transação:
  1. grava o registro na tabela dele (pessoa, prontuario, atendimento);
  2. coloca uma operação na tabela outbox, com o registro inteiro em JSON.
Se a luz acabar no meio, ou entram as duas coisas ou nenhuma. Nada fica gravado sem ir para a fila.
Online ou offline, o caminho é o mesmo; a diferença é só QUANDO a fila é enviada.
"""
import json
import sqlite3
import uuid
from datetime import datetime, timezone

ESQUEMA = """
CREATE TABLE IF NOT EXISTS medicamento (
    id TEXT PRIMARY KEY, nome TEXT, apresentacao TEXT, ativo INTEGER, updated_at TEXT);
CREATE TABLE IF NOT EXISTS pessoa (
    id TEXT PRIMARY KEY, nome TEXT, cpf TEXT, data_nascimento TEXT, sexo TEXT, telefone TEXT, email TEXT,
    profissional_id TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS prontuario (
    id TEXT PRIMARY KEY, pessoa_id TEXT UNIQUE, tipo_sanguineo TEXT, alergias TEXT, comorbidades TEXT,
    observacoes TEXT, profissional_id TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS atendimento (
    id TEXT PRIMARY KEY, pessoa_id TEXT, data_hora TEXT, local TEXT,
    pa_sistolica INTEGER, pa_diastolica INTEGER, freq_cardiaca INTEGER, freq_respiratoria INTEGER,
    temperatura REAL, saturacao_o2 INTEGER, glicemia INTEGER,
    glasgow_ocular INTEGER, glasgow_verbal INTEGER, glasgow_motora INTEGER, glasgow_total INTEGER,
    manchester TEXT, start TEXT, observacoes TEXT, profissional_id TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS atendimento_medicamento (
    id TEXT PRIMARY KEY, atendimento_id TEXT, medicamento_id TEXT, dose TEXT, via TEXT, horario TEXT);

-- Fila de envio. op_id é a chave de idempotência: o servidor reconhece um reenvio por ele.
CREATE TABLE IF NOT EXISTS outbox (
    op_id TEXT PRIMARY KEY, entidade TEXT, registro_id TEXT, dados TEXT,
    criado_em TEXT, enviado_em TEXT, resultado TEXT);

-- Logs gravados no cliente; sobem pelo POST /log do serviço Node
CREATE TABLE IF NOT EXISTS log_local (
    id TEXT PRIMARY KEY, data_hora TEXT, acao TEXT, detalhe TEXT, enviado INTEGER DEFAULT 0);

-- Pequenos valores que o cliente precisa lembrar (ex.: data do último pull)
CREATE TABLE IF NOT EXISTS sync_estado (chave TEXT PRIMARY KEY, valor TEXT);
"""

CAMPOS_PESSOA = ["id", "nome", "cpf", "data_nascimento", "sexo", "telefone", "email",
                 "profissional_id", "created_at", "updated_at"]
CAMPOS_PRONTUARIO = ["id", "pessoa_id", "tipo_sanguineo", "alergias", "comorbidades", "observacoes",
                     "profissional_id", "created_at", "updated_at"]
CAMPOS_ATENDIMENTO = ["id", "pessoa_id", "data_hora", "local",
                      "pa_sistolica", "pa_diastolica", "freq_cardiaca", "freq_respiratoria",
                      "temperatura", "saturacao_o2", "glicemia",
                      "glasgow_ocular", "glasgow_verbal", "glasgow_motora", "glasgow_total",
                      "manchester", "start", "observacoes", "profissional_id", "created_at", "updated_at"]


def agora():
    """Data e hora atual em UTC, no formato ISO. É o que vai no updated_at."""
    return datetime.now(timezone.utc).isoformat()


def novo_id():
    """UUID gerado AQUI no cliente (D4). Funciona offline e é a base da idempotência."""
    return str(uuid.uuid4())


# PADRÃO: Repository — a tela não sabe que existe SQLite; ela só chama salvar_..., listar_...
class RepositorioLocal:

    def __init__(self, caminho):
        self.conexao = sqlite3.connect(caminho)
        self.conexao.row_factory = sqlite3.Row  # cada linha funciona como dicionário
        self.conexao.executescript(ESQUEMA)

    # ---------- gravação comum: registro + Outbox na mesma transação ----------

    def _gravar_com_outbox(self, tabela, campos, registro, dados_outbox):
        colunas = ", ".join(campos)
        marcas = ", ".join("?" for _ in campos)
        with self.conexao:  # um "with" = uma transação (commit no fim, rollback se der erro)
            self.conexao.execute(f"INSERT OR REPLACE INTO {tabela} ({colunas}) VALUES ({marcas})",
                                 [registro.get(c) for c in campos])
            self.conexao.execute(
                "INSERT INTO outbox (op_id, entidade, registro_id, dados, criado_em) VALUES (?, ?, ?, ?, ?)",
                (novo_id(), tabela, registro["id"], json.dumps(dados_outbox), agora()))

    def salvar_pessoa(self, pessoa, profissional_id):
        existente = self.buscar_pessoa(pessoa.get("id")) if pessoa.get("id") else None
        pessoa["id"] = pessoa.get("id") or novo_id()
        pessoa["profissional_id"] = profissional_id
        pessoa["created_at"] = existente["created_at"] if existente else agora()
        pessoa["updated_at"] = agora()
        self._gravar_com_outbox("pessoa", CAMPOS_PESSOA, pessoa, pessoa)
        return pessoa["id"]

    def salvar_prontuario(self, prontuario, profissional_id):
        existente = self.buscar_prontuario_da_pessoa(prontuario["pessoa_id"])
        prontuario["id"] = existente["id"] if existente else novo_id()  # um prontuário por pessoa
        prontuario["profissional_id"] = profissional_id
        prontuario["created_at"] = existente["created_at"] if existente else agora()
        prontuario["updated_at"] = agora()
        self._gravar_com_outbox("prontuario", CAMPOS_PRONTUARIO, prontuario, prontuario)
        return prontuario["id"]

    def salvar_atendimento(self, atendimento, medicamentos, profissional_id):
        atendimento["id"] = novo_id()
        atendimento["profissional_id"] = profissional_id
        atendimento["created_at"] = atendimento["updated_at"] = agora()
        for med in medicamentos:
            med["id"] = novo_id()
            med["atendimento_id"] = atendimento["id"]
            med["horario"] = med.get("horario") or atendimento["data_hora"]
        dados_outbox = dict(atendimento, medicamentos=medicamentos)
        colunas = ", ".join(CAMPOS_ATENDIMENTO)
        marcas = ", ".join("?" for _ in CAMPOS_ATENDIMENTO)
        with self.conexao:  # atendimento + medicamentos + Outbox: tudo ou nada
            self.conexao.execute(f"INSERT INTO atendimento ({colunas}) VALUES ({marcas})",
                                 [atendimento.get(c) for c in CAMPOS_ATENDIMENTO])
            for med in medicamentos:
                self.conexao.execute(
                    "INSERT INTO atendimento_medicamento (id, atendimento_id, medicamento_id, dose, via, horario) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (med["id"], med["atendimento_id"], med["medicamento_id"], med["dose"], med.get("via"),
                     med["horario"]))
            self.conexao.execute(
                "INSERT INTO outbox (op_id, entidade, registro_id, dados, criado_em) VALUES (?, ?, ?, ?, ?)",
                (novo_id(), "atendimento", atendimento["id"], json.dumps(dados_outbox), agora()))
        return atendimento["id"]

    # ---------- leitura ----------

    def listar_pessoas(self):
        return [dict(l) for l in self.conexao.execute("SELECT * FROM pessoa ORDER BY nome")]

    def buscar_pessoa(self, pessoa_id):
        linha = self.conexao.execute("SELECT * FROM pessoa WHERE id = ?", (pessoa_id,)).fetchone()
        return dict(linha) if linha else None

    def buscar_prontuario_da_pessoa(self, pessoa_id):
        linha = self.conexao.execute("SELECT * FROM prontuario WHERE pessoa_id = ?", (pessoa_id,)).fetchone()
        return dict(linha) if linha else None

    def listar_atendimentos(self):
        """Atendimentos locais, com o nome da pessoa e se ainda estão na fila (pendente)."""
        return [dict(l) for l in self.conexao.execute(
            """SELECT a.id, a.data_hora, p.nome AS pessoa_nome, a.glasgow_total, a.manchester, a.start,
                      a.pa_sistolica, a.pa_diastolica, a.freq_cardiaca, a.saturacao_o2,
                      EXISTS (SELECT 1 FROM outbox o WHERE o.registro_id = a.id AND o.enviado_em IS NULL)
                        AS pendente
               FROM atendimento a LEFT JOIN pessoa p ON p.id = a.pessoa_id
               ORDER BY a.data_hora DESC""")]

    def listar_medicamentos(self):
        """Só os ativos: são os que aparecem para escolher na ficha."""
        return [dict(l) for l in self.conexao.execute("SELECT * FROM medicamento WHERE ativo = 1 ORDER BY nome")]

    # ---------- Outbox ----------

    def pendentes(self):
        """Operações ainda não enviadas, na ordem em que foram feitas (pessoa antes do prontuário dela)."""
        linhas = self.conexao.execute(
            "SELECT op_id, entidade, dados FROM outbox WHERE enviado_em IS NULL ORDER BY criado_em, rowid")
        return [{"op_id": l["op_id"], "entidade": l["entidade"], "dados": json.loads(l["dados"])} for l in linhas]

    def quantidade_pendente(self):
        return self.conexao.execute("SELECT COUNT(*) FROM outbox WHERE enviado_em IS NULL").fetchone()[0]

    def marcar_enviado(self, op_id, resultado):
        with self.conexao:
            self.conexao.execute("UPDATE outbox SET enviado_em = ?, resultado = ? WHERE op_id = ?",
                                 (agora(), resultado, op_id))

    def listar_outbox(self):
        return [dict(l) for l in self.conexao.execute(
            "SELECT op_id, entidade, registro_id, criado_em, enviado_em, resultado FROM outbox "
            "ORDER BY criado_em DESC, rowid DESC LIMIT 200")]

    # ---------- logs locais ----------

    def registrar_log(self, acao, detalhe=""):
        with self.conexao:
            self.conexao.execute("INSERT INTO log_local (id, data_hora, acao, detalhe) VALUES (?, ?, ?, ?)",
                                 (novo_id(), agora(), acao, detalhe))

    def logs_pendentes(self):
        return [dict(l) for l in self.conexao.execute(
            "SELECT id, data_hora, acao, detalhe FROM log_local WHERE enviado = 0 ORDER BY data_hora")]

    def marcar_logs_enviados(self, ids):
        with self.conexao:
            self.conexao.executemany("UPDATE log_local SET enviado = 1 WHERE id = ?", [(i,) for i in ids])

    # ---------- dados que chegam do servidor (pull) ----------

    def substituir_medicamentos(self, medicamentos):
        with self.conexao:
            self.conexao.execute("DELETE FROM medicamento")
            for m in medicamentos:
                self.conexao.execute(
                    "INSERT INTO medicamento (id, nome, apresentacao, ativo, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (m["id"], m["nome"], m.get("apresentacao"), 1 if m.get("ativo", True) else 0, m.get("updatedAt")))

    def aplicar_novidades(self, novidades):
        """
        Grava o que veio do servidor. Um registro que ainda tem alteração local na fila NÃO é
        sobrescrito: a versão local vai subir e o servidor decide o conflito (Strategy).
        """
        pendentes = {l[0] for l in self.conexao.execute(
            "SELECT registro_id FROM outbox WHERE enviado_em IS NULL")}
        with self.conexao:
            for tabela, campos, lista in [("pessoa", CAMPOS_PESSOA, novidades["pessoas"]),
                                          ("prontuario", CAMPOS_PRONTUARIO, novidades["prontuarios"]),
                                          ("atendimento", CAMPOS_ATENDIMENTO, novidades["atendimentos"])]:
                for registro in lista:
                    if registro["id"] in pendentes:
                        continue
                    colunas = ", ".join(campos)
                    marcas = ", ".join("?" for _ in campos)
                    self.conexao.execute(f"INSERT OR REPLACE INTO {tabela} ({colunas}) VALUES ({marcas})",
                                         [registro.get(c) for c in campos])
                    if tabela == "atendimento":
                        self.conexao.execute("DELETE FROM atendimento_medicamento WHERE atendimento_id = ?",
                                             (registro["id"],))
                        for m in registro.get("medicamentos", []):
                            self.conexao.execute(
                                "INSERT INTO atendimento_medicamento (id, atendimento_id, medicamento_id, dose, via, horario) "
                                "VALUES (?, ?, ?, ?, ?, ?)",
                                (m["id"], registro["id"], m["medicamento_id"], m["dose"], m.get("via"), m.get("horario")))

    def ler_estado(self, chave):
        linha = self.conexao.execute("SELECT valor FROM sync_estado WHERE chave = ?", (chave,)).fetchone()
        return linha[0] if linha else None

    def gravar_estado(self, chave, valor):
        with self.conexao:
            self.conexao.execute("INSERT OR REPLACE INTO sync_estado (chave, valor) VALUES (?, ?)", (chave, valor))
