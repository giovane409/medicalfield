"""
Todo o SQL do serviço Clínico fica neste arquivo, um repositório por tabela.
As rotas (app.py) só chamam métodos como salvar() e listar() e nunca veem SQL.

"ON CONFLICT (id) DO NOTHING": o id (UUID) vem do cliente. Se o mesmo registro chegar
duas vezes (ex.: o cliente reenviou porque a rede caiu), a segunda vez não cria uma cópia (D4).
"""
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from banco import conectar


def para_json(linha):
    """Converte os tipos do banco (data, UUID, número decimal) em texto/número que o JSON aceita."""
    if linha is None:
        return None
    convertida = {}
    for chave, valor in linha.items():
        if isinstance(valor, (datetime, date)):
            valor = valor.isoformat()
        elif isinstance(valor, UUID):
            valor = str(valor)
        elif isinstance(valor, Decimal):
            valor = float(valor)
        convertida[chave] = valor
    return convertida


# PADRÃO: Repository — todo o SQL da tabela pessoa; a rota POST /pessoa não sabe que existe PostgreSQL
class PessoaRepositorio:

    def salvar(self, pessoa):
        with conectar() as conexao:
            conexao.execute(
                """INSERT INTO pessoa (id, nome, cpf, data_nascimento, sexo, telefone, email, profissional_id)
                   VALUES (%(id)s, %(nome)s, %(cpf)s, %(data_nascimento)s, %(sexo)s,
                           %(telefone)s, %(email)s, %(profissional_id)s)
                   ON CONFLICT (id) DO NOTHING""",
                pessoa,
            )

    def listar(self):
        with conectar() as conexao:
            linhas = conexao.execute("SELECT * FROM pessoa ORDER BY nome").fetchall()
        return [para_json(l) for l in linhas]


# PADRÃO: Repository — todo o SQL da tabela prontuario
class ProntuarioRepositorio:

    def salvar(self, prontuario):
        with conectar() as conexao:
            conexao.execute(
                """INSERT INTO prontuario (id, pessoa_id, tipo_sanguineo, alergias, comorbidades,
                                           observacoes, profissional_id)
                   VALUES (%(id)s, %(pessoa_id)s, %(tipo_sanguineo)s, %(alergias)s, %(comorbidades)s,
                           %(observacoes)s, %(profissional_id)s)
                   ON CONFLICT (id) DO NOTHING""",
                prontuario,
            )

    def listar(self):
        # JOIN para o portal mostrar o nome da pessoa junto
        with conectar() as conexao:
            linhas = conexao.execute(
                """SELECT pr.*, p.nome AS pessoa_nome
                   FROM prontuario pr JOIN pessoa p ON p.id = pr.pessoa_id
                   ORDER BY p.nome"""
            ).fetchall()
        return [para_json(l) for l in linhas]

    def buscar_da_pessoa(self, pessoa_id):
        with conectar() as conexao:
            linha = conexao.execute(
                """SELECT pr.*, p.nome AS pessoa_nome
                   FROM prontuario pr JOIN pessoa p ON p.id = pr.pessoa_id
                   WHERE pr.pessoa_id = %s""",
                (pessoa_id,),
            ).fetchone()
        return para_json(linha)


# PADRÃO: Repository — todo o SQL de atendimento e atendimento_medicamento
class AtendimentoRepositorio:

    CAMPOS = ["id", "pessoa_id", "data_hora", "local",
              "pa_sistolica", "pa_diastolica", "freq_cardiaca", "freq_respiratoria",
              "temperatura", "saturacao_o2", "glicemia",
              "glasgow_ocular", "glasgow_verbal", "glasgow_motora", "glasgow_total",
              "manchester", "start", "observacoes", "profissional_id"]

    def salvar(self, atendimento, medicamentos):
        colunas = ", ".join(self.CAMPOS)
        valores = ", ".join(f"%({c})s" for c in self.CAMPOS)
        # Um "with" = uma transação: o atendimento e os medicamentos dele entram juntos, ou nada entra
        with conectar() as conexao:
            resultado = conexao.execute(
                f"INSERT INTO atendimento ({colunas}) VALUES ({valores}) ON CONFLICT (id) DO NOTHING",
                atendimento,
            )
            if resultado.rowcount == 0:
                return  # já existia: não repete os medicamentos
            for med in medicamentos:
                conexao.execute(
                    """INSERT INTO atendimento_medicamento (id, atendimento_id, medicamento_id, dose, via, horario)
                       VALUES (%(id)s, %(atendimento_id)s, %(medicamento_id)s, %(dose)s, %(via)s, %(horario)s)
                       ON CONFLICT (id) DO NOTHING""",
                    med,
                )

    def _com_medicamentos(self, conexao, linhas):
        """Pendura em cada atendimento a lista dos medicamentos dados nele."""
        atendimentos = []
        for linha in linhas:
            meds = conexao.execute(
                """SELECT am.id, am.medicamento_id, m.nome, am.dose, am.via, am.horario
                   FROM atendimento_medicamento am JOIN medicamento m ON m.id = am.medicamento_id
                   WHERE am.atendimento_id = %s ORDER BY am.horario""",
                (linha["id"],),
            ).fetchall()
            atendimento = para_json(linha)
            atendimento["medicamentos"] = [para_json(m) for m in meds]
            atendimentos.append(atendimento)
        return atendimentos

    def listar(self):
        with conectar() as conexao:
            linhas = conexao.execute(
                """SELECT a.*, p.nome AS pessoa_nome
                   FROM atendimento a JOIN pessoa p ON p.id = a.pessoa_id
                   ORDER BY a.data_hora DESC"""
            ).fetchall()
            return self._com_medicamentos(conexao, linhas)

    def listar_da_pessoa(self, pessoa_id):
        with conectar() as conexao:
            linhas = conexao.execute(
                """SELECT a.*, p.nome AS pessoa_nome
                   FROM atendimento a JOIN pessoa p ON p.id = a.pessoa_id
                   WHERE a.pessoa_id = %s ORDER BY a.data_hora DESC""",
                (pessoa_id,),
            ).fetchall()
            return self._com_medicamentos(conexao, linhas)


# PADRÃO: Repository — o middleware de log não escreve SQL; só chama gravar()
class LogAcessoRepositorio:

    def gravar(self, ip, profissional_id, metodo, rota, status, tempo_ms):
        with conectar() as conexao:
            conexao.execute(
                """INSERT INTO log_acesso (ip, profissional_id, metodo, rota, status, tempo_ms, servico)
                   VALUES (%s, %s, %s, %s, %s, %s, 'clinico')""",
                (ip, profissional_id, metodo, rota, status, tempo_ms),
            )
