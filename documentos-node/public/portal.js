// Portal administrativo: JavaScript puro, sem framework.
// O token fica no sessionStorage (some quando a aba fecha) e vai em toda chamada às APIs.

let servicos = {}; // endereços do Java e do Python, lidos de /config.json (que vem do .env do Node)

// Faz uma chamada a uma API mandando o token. Se o token venceu (401), volta para o login.
async function api(url, opcoes = {}) {
  const resposta = await fetch(url, {
    ...opcoes,
    headers: {
      'Content-Type': 'application/json',
      Authorization: 'Bearer ' + sessionStorage.getItem('token'),
      ...(opcoes.headers || {}),
    },
  });
  if (resposta.status === 401) {
    sair();
    throw new Error('Sessão expirada. Entre de novo.');
  }
  if (!resposta.ok) {
    const corpo = await resposta.json().catch(() => ({}));
    throw new Error(corpo.erro || `Erro ${resposta.status}`);
  }
  return resposta;
}

async function apiJson(url, opcoes) {
  return (await api(url, opcoes)).json();
}

// ---------------- Login ----------------

document.getElementById('form-login').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const erro = document.getElementById('erro-login');
  erro.textContent = '';
  const resposta = await fetch(servicos.identidade + '/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      registro: document.getElementById('registro').value.trim(),
      senha: document.getElementById('senha').value,
    }),
  });
  const corpo = await resposta.json();
  if (!resposta.ok) {
    erro.textContent = corpo.erro;
    return;
  }
  sessionStorage.setItem('token', corpo.token);
  sessionStorage.setItem('nome', `${corpo.profissional.nome} (${corpo.profissional.registro})`);
  mostrarPortal();
});

function sair() {
  sessionStorage.clear();
  document.getElementById('tela-portal').hidden = true;
  document.getElementById('tela-login').hidden = false;
}
document.getElementById('sair').addEventListener('click', sair);

function mostrarPortal() {
  document.getElementById('tela-login').hidden = true;
  document.getElementById('tela-portal').hidden = false;
  document.getElementById('usuario').textContent = sessionStorage.getItem('nome');
  abrirAba('cadastros');
}

// ---------------- Abas ----------------

const abas = {
  cadastros: mostrarCadastros,
  prontuarios: mostrarProntuarios,
  atendimentos: mostrarAtendimentos,
  auditoria: mostrarAuditoria,
  logs: mostrarLogs,
};

document.querySelectorAll('[data-aba]').forEach((botao) =>
  botao.addEventListener('click', () => abrirAba(botao.dataset.aba))
);

async function abrirAba(nome) {
  document.querySelectorAll('[data-aba]').forEach((b) => b.classList.toggle('ativa', b.dataset.aba === nome));
  mensagem('');
  document.getElementById('conteudo').innerHTML = 'Carregando...';
  try {
    await abas[nome]();
  } catch (erro) {
    mensagem(erro.message, true);
  }
}

function mensagem(texto, ehErro = false) {
  const m = document.getElementById('mensagem');
  m.textContent = texto;
  m.className = ehErro ? 'erro' : '';
}

// Monta uma tabela HTML a partir de uma lista de objetos e das colunas desejadas
function tabela(linhas, colunas) {
  if (linhas.length === 0) return '<p>Nenhum registro.</p>';
  const cabecalho = colunas.map(([titulo]) => `<th>${titulo}</th>`).join('');
  const corpo = linhas
    .map((l) => '<tr>' + colunas.map(([, campo]) => `<td>${formatar(typeof campo === 'function' ? campo(l) : l[campo])}</td>`).join('') + '</tr>')
    .join('');
  return `<table><tr>${cabecalho}</tr>${corpo}</table>`;
}

function formatar(v) {
  if (v === null || v === undefined || v === '') return '-';
  if (typeof v === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(v)) return new Date(v).toLocaleString('pt-BR');
  return v;
}

// ---------------- Telas ----------------

async function mostrarCadastros() {
  const [medicamentos, profissionais] = await Promise.all([
    apiJson(servicos.identidade + '/medicamento'),
    apiJson(servicos.identidade + '/profissional'),
  ]);
  document.getElementById('conteudo').innerHTML =
    '<h2>Medicamentos</h2>' +
    tabela(medicamentos, [['Nome', 'nome'], ['Apresentação', 'apresentacao'], ['Ativo', (m) => (m.ativo ? 'sim' : 'não')], ['Atualizado em', 'updatedAt']]) +
    '<h2>Profissionais</h2>' +
    tabela(profissionais, [['Nome', 'nome'], ['Registro', 'registro'], ['Tipo', 'tipo'], ['Ativo', (p) => (p.ativo ? 'sim' : 'não')]]);
}

async function mostrarProntuarios() {
  const [pessoas, prontuarios] = await Promise.all([
    apiJson(servicos.clinico + '/pessoa'),
    apiJson(servicos.clinico + '/prontuario'),
  ]);
  document.getElementById('conteudo').innerHTML =
    '<h2>Prontuários</h2>' +
    tabela(prontuarios, [['Pessoa', 'pessoa_nome'], ['Tipo sanguíneo', 'tipo_sanguineo'], ['Alergias', 'alergias'], ['Comorbidades', 'comorbidades'], ['Atualizado em', 'updated_at']]) +
    '<h2>Pessoas</h2>' +
    tabela(pessoas, [['Nome', 'nome'], ['CPF', 'cpf'], ['Nascimento', 'data_nascimento'], ['Sexo', 'sexo'], ['Telefone', 'telefone'], ['E-mail', 'email']]);
}

async function mostrarAtendimentos() {
  const atendimentos = await apiJson(servicos.clinico + '/atendimento');
  document.getElementById('conteudo').innerHTML =
    '<h2>Atendimentos</h2>' +
    tabela(atendimentos, [
      ['Data e hora', 'data_hora'],
      ['Pessoa', 'pessoa_nome'],
      ['Local', 'local'],
      ['PA', (a) => (a.pa_sistolica ? `${a.pa_sistolica}/${a.pa_diastolica}` : '')],
      ['FC', 'freq_cardiaca'],
      ['SpO2', 'saturacao_o2'],
      ['Glasgow', 'glasgow_total'],
      ['Manchester', 'manchester'],
      ['START', 'start'],
      ['Medicamentos', (a) => a.medicamentos.map((m) => `${m.nome} ${m.dose}`).join(', ')],
      ['Ficha', (a) => `<button onclick="baixarPdf('${a.id}')">PDF</button><button onclick="enviarEmail('${a.id}')">E-mail</button>`],
    ]);
}

// O PDF precisa do token, então não dá para usar um link simples: buscamos o arquivo e abrimos.
async function baixarPdf(atendimentoId) {
  try {
    const resposta = await api(`/ficha/${atendimentoId}/pdf`);
    const arquivo = URL.createObjectURL(await resposta.blob());
    const link = document.createElement('a');
    link.href = arquivo;
    link.download = `ficha-${atendimentoId}.pdf`;
    link.click();
    mensagem('PDF gerado.');
  } catch (erro) {
    mensagem(erro.message, true);
  }
}

async function enviarEmail(atendimentoId) {
  const destinatario = prompt('Enviar a ficha para qual e-mail?');
  if (!destinatario) return;
  mensagem('Enviando...');
  try {
    const corpo = await apiJson(`/ficha/${atendimentoId}/email`, {
      method: 'POST',
      body: JSON.stringify({ destinatario }),
    });
    mensagem(corpo.mensagem);
  } catch (erro) {
    mensagem(erro.message, true);
  }
}

async function mostrarAuditoria() {
  const auditoria = await apiJson(servicos.clinico + '/auditoria');
  document.getElementById('conteudo').innerHTML =
    '<h2>Auditoria da sincronização</h2>' +
    tabela(auditoria, [['Quando', 'data_hora'], ['Profissional', 'profissional_nome'], ['Dispositivo', 'dispositivo_id'], ['Entidade', 'entidade'], ['Registro', 'registro_id'], ['Resultado', 'resultado'], ['Detalhe', 'detalhe']]);
}

async function mostrarLogs() {
  const logs = await apiJson('/log');
  document.getElementById('conteudo').innerHTML =
    '<h2>Logs gerados offline no cliente</h2>' +
    tabela(logs.offline, [['Quando', 'data_hora'], ['Profissional', 'profissional_nome'], ['Dispositivo', 'dispositivo_id'], ['Ação', 'acao'], ['Detalhe', 'detalhe'], ['Recebido em', 'recebido_em']]) +
    '<h2>Logs de acesso (3 serviços)</h2>' +
    tabela(logs.acesso, [['Quando', 'data_hora'], ['Serviço', 'servico'], ['IP', 'ip'], ['Profissional', 'profissional_nome'], ['Método', 'metodo'], ['Rota', 'rota'], ['Status', 'status'], ['Tempo (ms)', 'tempo_ms']]);
}

// ---------------- Início ----------------

(async function iniciar() {
  servicos = await (await fetch('/config.json')).json();
  if (sessionStorage.getItem('token')) mostrarPortal();
})();
