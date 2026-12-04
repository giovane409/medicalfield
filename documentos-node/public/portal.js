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
  abrirAba('resumo');
}

// ---------------- Abas ----------------

const abas = {
  resumo: mostrarResumo,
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

// Painel: os totais do banco central e os últimos atendimentos, logo depois do login
async function mostrarResumo() {
  const [medicamentos, profissionais, pessoas, prontuarios, atendimentos] = await Promise.all([
    apiJson(servicos.identidade + '/medicamento'),
    apiJson(servicos.identidade + '/profissional'),
    apiJson(servicos.clinico + '/pessoa'),
    apiJson(servicos.clinico + '/prontuario'),
    apiJson(servicos.clinico + '/atendimento'),
  ]);
  const cartao = (numero, titulo, aba) =>
    `<div class="total" onclick="abrirAba('${aba}')"><strong>${numero}</strong><span>${titulo}</span></div>`;
  document.getElementById('conteudo').innerHTML =
    '<h2>Painel administrativo</h2>' +
    '<div class="totais">' +
    cartao(pessoas.length, 'Pacientes', 'prontuarios') +
    cartao(prontuarios.length, 'Prontuários', 'prontuarios') +
    cartao(atendimentos.length, 'Atendimentos', 'atendimentos') +
    cartao(medicamentos.length, 'Medicamentos', 'cadastros') +
    cartao(profissionais.length, 'Profissionais', 'cadastros') +
    '</div>' +
    '<h2>Últimos atendimentos</h2>' +
    tabela(atendimentos.slice(0, 5), [
      ['Data e hora', 'data_hora'],
      ['Pessoa', 'pessoa_nome'],
      ['Local', 'local'],
      ['Manchester', 'manchester'],
      ['Ficha', (a) => `<button onclick="verAtendimento('${a.id}')">Ver</button>`],
    ]);
}

async function mostrarCadastros() {
  const [medicamentos, profissionais] = await Promise.all([
    apiJson(servicos.identidade + '/medicamento'),
    apiJson(servicos.identidade + '/profissional'),
  ]);
  document.getElementById('conteudo').innerHTML =
    '<h2>Novo medicamento</h2>' +
    `<form id="form-medicamento" class="linha">
       <label>Nome <input id="med-nome" required placeholder="ex.: Diazepam"></label>
       <label>Apresentação <input id="med-apresentacao" placeholder="ex.: ampola 5 mg/ml"></label>
       <button type="submit">Salvar medicamento</button>
     </form>` +
    `<h2>Medicamentos (${medicamentos.length})</h2>` +
    tabela(medicamentos, [['Nome', 'nome'], ['Apresentação', 'apresentacao'], ['Ativo', (m) => (m.ativo ? 'sim' : 'não')], ['Atualizado em', 'updatedAt']]) +
    '<h2>Profissionais</h2>' +
    tabela(profissionais, [['Nome', 'nome'], ['Registro', 'registro'], ['Tipo', 'tipo'], ['Ativo', (p) => (p.ativo ? 'sim' : 'não')]]);
  document.getElementById('form-medicamento').addEventListener('submit', salvarMedicamento);
}

// POST /medicamento no Java; depois recarrega a aba para o novo aparecer na lista
async function salvarMedicamento(evento) {
  evento.preventDefault();
  try {
    const medicamento = await apiJson(servicos.identidade + '/medicamento', {
      method: 'POST',
      body: JSON.stringify({
        nome: document.getElementById('med-nome').value.trim(),
        apresentacao: document.getElementById('med-apresentacao').value.trim(),
      }),
    });
    await abrirAba('cadastros');
    mensagem(`Medicamento ${medicamento.nome} cadastrado.`);
  } catch (erro) {
    mensagem(erro.message, true);
  }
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
      ['Ficha', (a) => `<button onclick="verAtendimento('${a.id}')">Ver</button><button onclick="baixarPdf('${a.id}')">PDF</button><button onclick="enviarEmail('${a.id}')">E-mail</button>`],
    ]);
}

// Tela com TODOS os dados de um atendimento (o mesmo JSON que o Node usa para montar o PDF)
async function verAtendimento(id) {
  mensagem('');
  try {
    const a = await apiJson(`${servicos.clinico}/atendimento/${id}/completo`);
    const p = a.pessoa || {};
    const pr = a.prontuario || {};
    const prof = a.profissional || {};
    const campos = (lista) =>
      '<table class="ficha">' + lista.map(([rotulo, valor]) => `<tr><th>${rotulo}</th><td>${formatar(valor)}</td></tr>`).join('') + '</table>';
    const juntar = (...partes) => (partes.some((x) => x !== null && x !== undefined) ? partes.map((x) => x ?? '-').join(' / ') : null);
    document.getElementById('conteudo').innerHTML =
      `<p><button onclick="abrirAba('atendimentos')">← Voltar</button>
          <button onclick="baixarPdf('${a.id}')">PDF</button>
          <button onclick="enviarEmail('${a.id}')">E-mail</button></p>` +
      '<h2>Atendimento</h2>' +
      campos([['Data e hora', a.data_hora], ['Local', a.local], ['Profissional', prof.nome ? `${prof.nome} (${prof.registro})` : null],
              ['Registrado em', a.created_at], ['Atualizado em', a.updated_at]]) +
      '<h2>Paciente</h2>' +
      campos([['Nome', p.nome], ['CPF', p.cpf], ['Nascimento', p.data_nascimento], ['Sexo', p.sexo],
              ['Telefone', p.telefone], ['E-mail', p.email]]) +
      '<h2>Prontuário</h2>' +
      campos([['Tipo sanguíneo', pr.tipo_sanguineo], ['Alergias', pr.alergias], ['Comorbidades', pr.comorbidades],
              ['Observações', pr.observacoes]]) +
      '<h2>Sinais vitais</h2>' +
      campos([['Pressão arterial (mmHg)', a.pa_sistolica ? `${a.pa_sistolica} / ${a.pa_diastolica ?? '-'}` : null],
              ['Freq. cardíaca (bpm)', a.freq_cardiaca], ['Freq. respiratória (irpm)', a.freq_respiratoria],
              ['Temperatura (°C)', a.temperatura], ['Saturação O2 (%)', a.saturacao_o2], ['Glicemia (mg/dL)', a.glicemia]]) +
      '<h2>Glasgow e triagem</h2>' +
      campos([['Glasgow (ocular / verbal / motora)', juntar(a.glasgow_ocular, a.glasgow_verbal, a.glasgow_motora)],
              ['Glasgow total', a.glasgow_total], ['Manchester', a.manchester], ['START', a.start]]) +
      '<h2>Medicamentos administrados</h2>' +
      tabela(a.medicamentos, [['Medicamento', 'nome'], ['Dose', 'dose'], ['Via', 'via'], ['Horário', 'horario']]) +
      '<h2>Observações</h2>' +
      `<p>${formatar(a.observacoes)}</p>`;
  } catch (erro) {
    mensagem(erro.message, true);
  }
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
