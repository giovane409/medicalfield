// Os dois middlewares da corrente log → auth → rota.
// No Express, cada middleware recebe (req, res, next). Chamar next() passa para o próximo elo;
// responder sem chamar next() para a corrente ali.
const jwt = require('jsonwebtoken');
const config = require('./config');
const { logAcessoRepositorio } = require('./repositorios');

// Elo 1: log de acesso. Anota a hora na ida e grava quando a resposta termina de sair (D9).
function logAcesso(req, res, next) {
  const inicio = Date.now();
  res.on('finish', async () => {
    const linha = {
      ip: (req.ip || '').replace('::ffff:', ''), // tira o prefixo que o Node põe em IPv4
      profissionalId: req.profissionalId || null, // o auth preenche; fica null se barrou
      metodo: req.method,
      rota: req.path,
      status: res.statusCode,
      tempoMs: Date.now() - inicio,
    };
    console.log(`[LOG] ${linha.ip} ${linha.metodo} ${linha.rota} -> ${linha.status} (${linha.tempoMs} ms) profissional=${linha.profissionalId}`);
    try {
      await logAcessoRepositorio.gravar(linha);
    } catch (erro) {
      console.log(`[LOG] não consegui gravar no banco: ${erro.message}`);
    }
  });
  next(); // passa para o próximo elo
}

// Elo 2: autenticação. Confere "Authorization: Bearer <token>" com o mesmo segredo do Java (D3).
function autenticacao(req, res, next) {
  if (req.method === 'OPTIONS') return next();

  const cabecalho = req.headers.authorization || '';
  if (!cabecalho.startsWith('Bearer ')) {
    return res.status(401).json({ erro: 'Token ausente' }); // não chama next(): a corrente para aqui
  }
  const token = cabecalho.slice('Bearer '.length);

  try {
    const dados = jwt.verify(token, config.JWT_SEGREDO, { algorithms: ['HS256'] });
    req.profissionalId = dados.sub; // o log e as rotas usam
    req.token = token;              // o PDF repassa o mesmo token ao serviço Python
    next();
  } catch (erro) {
    return res.status(401).json({ erro: 'Token inválido ou expirado' });
  }
}

// Deixa o navegador chamar este serviço a partir de outra porta
function cors(req, res, next) {
  res.set('Access-Control-Allow-Origin', '*');
  res.set('Access-Control-Allow-Headers', 'Authorization, Content-Type');
  res.set('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  if (req.method === 'OPTIONS') return res.sendStatus(204);
  next();
}

module.exports = { logAcesso, autenticacao, cors };
