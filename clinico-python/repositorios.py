"""
Todo o SQL do serviço Clínico fica neste arquivo, um repositório por tabela.
As rotas (app.py) e a sincronização (sincronizacao.py) só chamam métodos como
salvar(), atualizar() e listar() e nunca veem SQL.

"ON CONFLICT (id) DO NOTHING": o id (UUID) vem do cliente. Se o mesmo registro chegar
duas vezes (ex.: o cliente reenviou porque a rede caiu), a segunda vez não cria uma cópia (D4).

Os métodos recebem uma "conexao" opcional. A sincronização passa a mesma conexão para
vários repositórios, e assim tudo de uma operação fica numa transação só.
"""
from contextlib import contextmanager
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


@contextmanager
def usar(conexao):
    """Usa a conexão recebida ou abre uma nova (que faz commit e fecha no fim)."""
    if conexao is not None:
        yield conexao
    else:
        with conectar() as nova:
            yield nova


def com_datas(dados):
    """created_at e updated_at vêm do cliente na sincronização; num POST simples, o banco usa now()."""
    dados = dict(dados)
    dados.setdefault("created_at", None)
    dados.setdefault("updated_at", None)
    return dados


# PADRÃO: Repository — todo o SQL da tabela pessoa; a rota POST /pessoa não sabe que existe PostgreSQL
class PessoaRepositorio:

    CAMPOS = ["nome", "cpf", "data_nascimento", "sexo", "telefone", "email", "profissional_id"]

    def salvar(self, pessoa, conexao=None):
        with usar(conexao) as c:
            c.execute(
                """INSERT INTO pessoa (id, nome, cpf, data_nascimento, sexo, telefone, email, profissional_id,
                                       created_at, updated_at)
                   VALUES (%(id)s, %(nome)s, %(cpf)s, %(data_nascimento)s, %(sexo)s, %(telefone)s, %(email)s,
                           %(profissional_id)s,
                           COALESCE(%(created_at)s::timestamptz, now()), COALESCE(%(updated_at)s::timestamptz, now()))
                   ON CONFLICT (id) DO NOTHING""",
                com_datas(pessoa),
            )

    def atualizar(self, pessoa, conexao=None):
        with usar(conexao) as c:
            c.execute(
                """UPDATE pessoa SET nome=%(nome)s, cpf=%(cpf)s, data_nascimento=%(data_nascimento)s,
                          sexo=%(sexo)s, telefone=%(telefone)s, email=%(email)s,
                          profissional_id=%(profissional_id)s,
                          updated_at=COALESCE(%(updated_at)s::timestamptz, now())
                   WHERE id=%(id)s""",
                com_datas(pessoa),
            )

    def buscar(self, id, conexao=None):
        with usar(conexao) as c:
            return c.execute("SELECT * FROM pessoa WHERE id = %s", (id,)).fetchone()

    def listar(self, desde=None):
        with conectar() as c:
            if desde:
                linhas = c.execute("SELECT * FROM pessoa WHERE updated_at > %s ORDER BY nome", (desde,)).fetchall()
            else:
                linhas = c.execute("SELECT * FROM pessoa ORDER BY nome").fetchall()
        return [para_json(l) for l in linhas]


# PADRÃO: Repository — todo o SQL da tabela prontuario
class ProntuarioRepositorio:

    CAMPOS = ["pessoa_id", "tipo_sanguineo", "alergias", "comorbidades", "observacoes", "profissional_id"]

    def salvar(self, prontuario, conexao=None):
        with usar(conexao) as c:
            c.execute(
                """INSERT INTO prontuario (id, pessoa_id, tipo_sanguineo, alergias, comorbidades, observacoes,
                                           profissional_id, created_at, updated_at)
                   VALUES (%(id)s, %(pessoa_id)s, %(tipo_sanguineo)s, %(alergias)s, %(comorbidades)s,
                           %(observacoes)s, %(profissional_id)s,
                           COALESCE(%(created_at)s::timestamptz, now()), COALESCE(%(updated_at)s::timestamptz, now()))
                   ON CONFLICT (id) DO NOTHING""",
                com_datas(prontuario),
            )

    def atualizar(self, prontuario, conexao=None):
        with usar(conexao) as c:
            c.execute(
                """UPDATE prontuario SET tipo_sanguineo=%(tipo_sanguineo)s, alergias=%(alergias)s,
                          comorbidades=%(comorbidades)s, observacoes=%(observacoes)s,
                          profissional_id=%(profissional_id)s,
                          updated_at=COALESCE(%(updated_at)s::timestamptz, now())
                   WHERE id=%(id)s""",
                com_datas(prontuario),
            )

    def buscar(self, id, conexao=None):
        with usar(conexao) as c:
            return c.execute("SELECT * FROM prontuario WHERE id = %s", (id,)).fetchone()

    SELECT = """SELECT pr.*, p.nome AS pessoa_nome
                FROM prontuario pr JOIN pessoa p ON p.id = pr.pessoa_id"""

    def listar(self, desde=None):
        with conectar() as c:
            if desde:
                linhas = c.execute(self.SELECT + " WHERE pr.updated_at > %s ORDER BY p.nome", (desde,)).fetchall()
            else:
                linhas = c.execute(self.SELECT + " ORDER BY p.nome").fetchall()
        return [para_json(l) for l in linhas]

    def buscar_da_pessoa(self, pessoa_id):
        with conectar() as c:
            linha = c.execute(self.SELECT + " WHERE pr.pessoa_id = %s", (pessoa_id,)).fetchone()
        return para_json(linha)


# PADRÃO: Repository — todo o SQL de atendimento e atendimento_medicamento
class AtendimentoRepositorio:

    CAMPOS = ["pessoa_id", "data_hora", "local",
              "pa_sistolica", "pa_diastolica", "freq_cardiaca", "freq_respiratoria",
              "temperatura", "saturacao_o2", "glicemia",
              "glasgow_ocular", "glasgow_verbal", "glasgow_motora", "glasgow_total",
              "manchester", "start", "observacoes", "profissional_id"]

    def salvar(self, atendimento, medicamentos, conexao=None):
        colunas = ", ".join(self.CAMPOS)
        valores = ", ".join(f"%({c})s" for c in self.CAMPOS)
        # Um "with" = uma transação: o atendimento e os medicamentos dele entram juntos, ou nada entra
        with usar(conexao) as c:
            resultado = c.execute(
                f"""INSERT INTO atendimento (id, {colunas}, created_at, updated_at)
                    VALUES (%(id)s, {valores},
                            COALESCE(%(created_at)s::timestamptz, now()), COALESCE(%(updated_at)s::timestamptz, now()))
                    ON CONFLICT (id) DO NOTHING""",
                com_datas(atendimento),
            )
            if resultado.rowcount == 0:
                return  # já existia: não repete os medicamentos
            self._gravar_medicamentos(c, medicamentos)

    def atualizar(self, atendimento, medicamentos, conexao=None):
        sets = ", ".join(f"{c}=%({c})s" for c in self.CAMPOS)
        with usar(conexao) as c:
            c.execute(
                f"UPDATE atendimento SET {sets}, updated_at=COALESCE(%(updated_at)s::timestamptz, now()) WHERE id=%(id)s",
                com_datas(atendimento),
            )
            # Os medicamentos são trocados pela lista nova
            c.execute("DELETE FROM atendimento_medicamento WHERE atendimento_id = %s", (atendimento["id"],))
            self._gravar_medicamentos(c, medicamentos)

    def _gravar_medicamentos(self, c, medicamentos):
        for med in medicamentos:
            c.execute(
                """INSERT INTO atendimento_medicamento (id, atendimento_id, medicamento_id, dose, via, horario)
                   VALUES (%(id)s, %(atendimento_id)s, %(medicamento_id)s, %(dose)s, %(via)s, %(horario)s)
                   ON CONFLICT (id) DO NOTHING""",
                med,
            )

    def buscar(self, id, conexao=None):
        with usar(conexao) as c:
            return c.execute("SELECT * FROM atendimento WHERE id = %s", (id,)).fetchone()

    def buscar_completo(self, id):
        """Um atendimento com a pessoa, o prontuário e os medicamentos (o Node usa para montar o PDF)."""
        with conectar() as c:
            linha = c.execute(self.SELECT + " WHERE a.id = %s", (id,)).fetchone()
            if linha is None:
                return None
            atendimento = self._com_medicamentos(c, [linha])[0]
            pessoa = c.execute("SELECT * FROM pessoa WHERE id = %s", (linha["pessoa_id"],)).fetchone()
            prontuario = c.execute("SELECT * FROM prontuario WHERE pessoa_id = %s", (linha["pessoa_id"],)).fetchone()
            profissional = c.execute("SELECT nome, registro, tipo FROM profissional WHERE id = %s",
                                     (linha["profissional_id"],)).fetchone()
        atendimento["pessoa"] = para_json(pessoa)
        atendimento["prontuario"] = para_json(prontuario)
        atendimento["profissional"] = para_json(profissional)
        return atendimento

    SELECT = """SELECT a.*, p.nome AS pessoa_nome
                FROM atendimento a JOIN pessoa p ON p.id = a.pessoa_id"""

    def _com_medicamentos(self, c, linhas):
        """Pendura em cada atendimento a lista dos medicamentos dados nele."""
        atendimentos = []
        for linha in linhas:
            meds = c.execute(
                """SELECT am.id, am.medicamento_id, m.nome, am.dose, am.via, am.horario
                   FROM atendimento_medicamento am JOIN medicamento m ON m.id = am.medicamento_id
                   WHERE am.atendimento_id = %s ORDER BY am.horario""",
                (linha["id"],),
            ).fetchall()
            atendimento = para_json(linha)
            atendimento["medicamentos"] = [para_json(m) for m in meds]
            atendimentos.append(atendimento)
        return atendimentos

    def listar(self, desde=None):
        with conectar() as c:
            if desde:
                linhas = c.execute(self.SELECT + " WHERE a.updated_at > %s ORDER BY a.data_hora DESC",
                                   (desde,)).fetchall()
            else:
                linhas = c.execute(self.SELECT + " ORDER BY a.data_hora DESC").fetchall()
            return self._com_medicamentos(c, linhas)

    def listar_da_pessoa(self, pessoa_id):
        with conectar() as c:
            linhas = c.execute(self.SELECT + " WHERE a.pessoa_id = %s ORDER BY a.data_hora DESC",
                               (pessoa_id,)).fetchall()
            return self._com_medicamentos(c, linhas)


# PADRÃO: Repository — tabela sync_operacao, a memória da idempotência
class SyncOperacaoRepositorio:

    def buscar(self, op_id, conexao=None):
        with usar(conexao) as c:
            return c.execute("SELECT * FROM sync_operacao WHERE op_id = %s", (op_id,)).fetchone()

    def registrar(self, op_id, entidade, registro_id, resultado, conexao=None):
        with usar(conexao) as c:
            c.execute(
                """INSERT INTO sync_operacao (op_id, entidade, registro_id, resultado)
                   VALUES (%s, %s, %s, %s)""",
                (op_id, entidade, registro_id, resultado),
            )


# PADRÃO: Repository — tabela auditoria_sync
class AuditoriaRepositorio:

    def registrar(self, profissional_id, dispositivo_id, op_id, entidade, registro_id, resultado, detalhe):
        # Conexão própria: a auditoria é gravada mesmo se a operação deu erro e foi desfeita
        with conectar() as c:
            c.execute(
                """INSERT INTO auditoria_sync (profissional_id, dispositivo_id, op_id, entidade, registro_id,
                                               resultado, detalhe)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (profissional_id, dispositivo_id, op_id, entidade, registro_id, resultado, detalhe),
            )

    def listar(self):
        with conectar() as c:
            linhas = c.execute(
                """SELECT a.*, p.nome AS profissional_nome
                   FROM auditoria_sync a LEFT JOIN profissional p ON p.id = a.profissional_id
                   ORDER BY a.id DESC LIMIT 500"""
            ).fetchall()
        return [para_json(l) for l in linhas]


# PADRÃO: Repository — o middleware de log não escreve SQL; só chama gravar()
class LogAcessoRepositorio:

    def gravar(self, ip, profissional_id, metodo, rota, status, tempo_ms):
        with conectar() as c:
            c.execute(
                """INSERT INTO log_acesso (ip, profissional_id, metodo, rota, status, tempo_ms, servico)
                   VALUES (%s, %s, %s, %s, %s, %s, 'clinico')""",
                (ip, profissional_id, metodo, rota, status, tempo_ms),
            )
