// Serviço de Documentos e Logs (porta 8083). Também entrega as páginas do portal (pasta public/).
// Aqui fica a ordem da corrente de middlewares e todas as rotas.
const path = require('path');
const express = require('express');
const config = require('./config');
const { logAcesso, autenticacao, cors } = require('./middlewares');
const { logAcessoRepositorio, logOfflineRepositorio } = require('./repositorios');
const { buscarAtendimento, gerarPdf } = require('./ficha');
const { enviarFicha } = require('./email');
const swagger = require('./swagger');

const app = express();
app.set('trust proxy', false);
app.use(express.json());

// PADRÃO: Chain of Responsibility — log → (portal e /docs públicos) → auth → rota; cada elo passa adiante com next() ou barra
app.use(logAcesso);                                       // elo 1: mede o tempo e grava quando a resposta sai
app.use(cors);
app.use(express.static(path.join(__dirname, 'public'))); // portal: só HTML/CSS/JS, sem dado nenhum
app.get('/config.json', (req, res) => {                  // endereços dos serviços para o portal (sem segredo)
  res.json({ identidade: config.URL_PUBLICA_IDENTIDADE, clinico: config.URL_PUBLICA_CLINICO });
});
app.use('/docs', ...swagger);                             // documentação Swagger: pública, como o portal (os dados continuam exigindo token)
app.use(autenticacao);                                    // elo 2: daqui para baixo, sem token válido é 401

// ---------------- Ficha em PDF ----------------

app.get('/ficha/:atendimentoId/pdf', async (req, res) => {
  const atendimento = await buscarAtendimento(req.params.atendimentoId, req.token);
  if (!atendimento) return res.status(404).json({ erro: 'Atendimento não encontrado' });
  const pdf = await gerarPdf(atendimento);
  res.set('Content-Type', 'application/pdf');
  res.set('Content-Disposition', `attachment; filename="ficha-${atendimento.id}.pdf"`);
  res.send(pdf);
});

app.post('/ficha/:atendimentoId/email', async (req, res) => {
  const destinatario = req.body && req.body.destinatario;
  if (!destinatario) return res.status(400).json({ erro: 'Informe o destinatario' });
  const atendimento = await buscarAtendimento(req.params.atendimentoId, req.token);
  if (!atendimento) return res.status(404).json({ erro: 'Atendimento não encontrado' });
  const pdf = await gerarPdf(atendimento);
  await enviarFicha(destinatario, pdf, atendimento);
  res.json({ mensagem: `Ficha enviada para ${destinatario}` });
});

// ---------------- Logs ----------------

// Recebe os logs que o cliente gravou offline: { dispositivo_id, logs: [{id, data_hora, acao, detalhe}] }
app.post('/log', async (req, res) => {
  const { dispositivo_id: dispositivoId, logs = [] } = req.body || {};
  const novos = await logOfflineRepositorio.gravarVarios(logs, req.profissionalId, dispositivoId);
  res.status(201).json({ recebidos: logs.length, novos });
});

app.get('/log', async (req, res) => {
  res.json({
    acesso: await logAcessoRepositorio.listar(),
    offline: await logOfflineRepositorio.listar(),
  });
});

// Rota que não existe
app.use((req, res) => res.status(404).json({ erro: `Rota ${req.method} ${req.path} não existe` }));

// Erros viram JSON {"erro": "..."}, no mesmo formato nos 3 serviços
app.use((erro, req, res, next) => {
  console.log(`[ERRO] ${erro.stack || erro}`);
  res.status(500).json({ erro: `Erro interno: ${erro.message}` });
});

app.listen(config.PORTA, () => console.log(`Serviço de Documentos e portal em http://0.0.0.0:${config.PORTA}`));
