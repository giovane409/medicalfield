// Todo o SQL do serviço de Documentos e Logs fica neste arquivo.
// As rotas (server.js) só chamam funções como gravar() e listar().
const { Pool } = require('pg');
const config = require('./config');

// O Pool guarda algumas conexões abertas e reaproveita (é o jeito padrão da biblioteca pg)
const banco = new Pool({ connectionString: config.DB_URL });

// PADRÃO: Repository — o middleware de log não escreve SQL; só chama gravar() e listar()
const logAcessoRepositorio = {
  async gravar({ ip, profissionalId, metodo, rota, status, tempoMs }) {
    await banco.query(
      `INSERT INTO log_acesso (ip, profissional_id, metodo, rota, status, tempo_ms, servico)
       VALUES ($1, $2, $3, $4, $5, $6, 'documentos')`,
      [ip, profissionalId, metodo, rota, status, tempoMs]
    );
  },

  async listar() {
    const { rows } = await banco.query(
      `SELECT l.*, p.nome AS profissional_nome
       FROM log_acesso l LEFT JOIN profissional p ON p.id = l.profissional_id
       ORDER BY l.id DESC LIMIT 300`
    );
    return rows;
  },
};

// PADRÃO: Repository — tabela log_offline (logs que o cliente gravou sem internet)
const logOfflineRepositorio = {
  // Devolve quantos logs eram novos. "ON CONFLICT DO NOTHING": o id vem do cliente,
  // então reenviar o mesmo log não duplica.
  async gravarVarios(logs, profissionalId, dispositivoId) {
    let novos = 0;
    for (const log of logs) {
      const resultado = await banco.query(
        `INSERT INTO log_offline (id, data_hora, profissional_id, dispositivo_id, acao, detalhe)
         VALUES ($1, $2, $3, $4, $5, $6)
         ON CONFLICT (id) DO NOTHING`,
        [log.id, log.data_hora, profissionalId, dispositivoId, log.acao, log.detalhe]
      );
      novos += resultado.rowCount;
    }
    return novos;
  },

  async listar() {
    const { rows } = await banco.query(
      `SELECT l.*, p.nome AS profissional_nome
       FROM log_offline l LEFT JOIN profissional p ON p.id = l.profissional_id
       ORDER BY l.data_hora DESC LIMIT 300`
    );
    return rows;
  },
};

module.exports = { logAcessoRepositorio, logOfflineRepositorio };
