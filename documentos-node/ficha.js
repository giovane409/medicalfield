// Monta a Ficha de Atendimento em PDF.
// Os dados não ficam neste serviço: ele pede o atendimento completo ao serviço Python,
// repassando o MESMO token que recebeu do usuário. Assim o Python valida o token normalmente
// e o log dele registra o profissional que pediu a ficha.
const PDFDocument = require('pdfkit');
const config = require('./config');

// Chamada entre serviços: Node → Python
async function buscarAtendimento(atendimentoId, token) {
  const resposta = await fetch(`${config.URL_CLINICO}/atendimento/${atendimentoId}/completo`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (resposta.status === 404) return null;
  if (!resposta.ok) throw new Error(`Serviço Clínico respondeu ${resposta.status}`);
  return resposta.json();
}

function dataBR(iso) {
  if (!iso) return '-';
  return new Date(iso).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' });
}

function valor(v, unidade = '') {
  return v === null || v === undefined || v === '' ? '-' : `${v}${unidade}`;
}

// Gera o PDF na memória e devolve um Buffer (serve tanto para download quanto para anexo do e-mail)
function gerarPdf(a) {
  return new Promise((resolve) => {
    const doc = new PDFDocument({ size: 'A4', margin: 50 });
    const partes = [];
    doc.on('data', (parte) => partes.push(parte));
    doc.on('end', () => resolve(Buffer.concat(partes)));

    const titulo = (texto) => {
      doc.moveDown(0.8).fontSize(13).font('Helvetica-Bold').text(texto).font('Helvetica').fontSize(11);
      doc.moveTo(50, doc.y + 2).lineTo(545, doc.y + 2).stroke().moveDown(0.4);
    };
    const linha = (rotulo, texto) => {
      doc.font('Helvetica-Bold').text(`${rotulo}: `, { continued: true }).font('Helvetica').text(texto);
    };

    doc.fontSize(18).font('Helvetica-Bold').text('MedicalField - Ficha de Atendimento', { align: 'center' });
    doc.fontSize(9).font('Helvetica').text(`Atendimento ${a.id}`, { align: 'center' });

    const p = a.pessoa || {};
    titulo('Paciente');
    linha('Nome', valor(p.nome));
    linha('CPF', valor(p.cpf));
    linha('Nascimento', p.data_nascimento ? new Date(p.data_nascimento + 'T12:00:00').toLocaleDateString('pt-BR') : '-');
    linha('Sexo', valor(p.sexo));
    linha('Telefone', valor(p.telefone));

    const pr = a.prontuario || {};
    titulo('Prontuário');
    linha('Tipo sanguíneo', valor(pr.tipo_sanguineo));
    linha('Alergias', valor(pr.alergias));
    linha('Comorbidades', valor(pr.comorbidades));

    const prof = a.profissional || {};
    titulo('Atendimento');
    linha('Data e hora', dataBR(a.data_hora));
    linha('Local', valor(a.local));
    linha('Profissional', `${valor(prof.nome)} (${valor(prof.registro)})`);

    titulo('Sinais vitais');
    linha('Pressão arterial', a.pa_sistolica ? `${a.pa_sistolica}/${valor(a.pa_diastolica)} mmHg` : '-');
    linha('Frequência cardíaca', valor(a.freq_cardiaca, ' bpm'));
    linha('Frequência respiratória', valor(a.freq_respiratoria, ' irpm'));
    linha('Temperatura', valor(a.temperatura, ' °C'));
    linha('Saturação de O2', valor(a.saturacao_o2, '%'));
    linha('Glicemia', valor(a.glicemia, ' mg/dL'));

    titulo('Escala de Glasgow e triagem');
    linha('Glasgow', `ocular ${valor(a.glasgow_ocular)} + verbal ${valor(a.glasgow_verbal)} + motora ${valor(a.glasgow_motora)} = ${valor(a.glasgow_total)}`);
    linha('Manchester', valor(a.manchester));
    linha('START', valor(a.start));

    titulo('Medicamentos administrados');
    if (!a.medicamentos || a.medicamentos.length === 0) {
      doc.text('Nenhum.');
    } else {
      for (const m of a.medicamentos) {
        doc.text(`• ${m.nome}: ${m.dose}, via ${valor(m.via)}, às ${dataBR(m.horario)}`);
      }
    }

    titulo('Observações');
    doc.text(valor(a.observacoes));

    doc.moveDown(2).fontSize(8).fillColor('gray').text(`Gerado em ${dataBR(new Date().toISOString())}`, { align: 'right' });
    doc.end();
  });
}

module.exports = { buscarAtendimento, gerarPdf };
