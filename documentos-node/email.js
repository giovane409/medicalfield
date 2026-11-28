// Envia a ficha em PDF por e-mail, como anexo, pelo SMTP configurado no .env.
const nodemailer = require('nodemailer');
const config = require('./config');

const transporte = nodemailer.createTransport({
  host: config.SMTP_HOST,
  port: config.SMTP_PORTA,
  secure: false, // porta 587: começa sem criptografia e liga o TLS em seguida (STARTTLS)
  auth: { user: config.SMTP_USUARIO, pass: config.SMTP_SENHA },
});

async function enviarFicha(destinatario, pdf, atendimento) {
  const nome = atendimento.pessoa ? atendimento.pessoa.nome : 'paciente';
  await transporte.sendMail({
    from: `MedicalField <${config.SMTP_USUARIO}>`,
    to: destinatario,
    subject: `Ficha de Atendimento - ${nome}`,
    text: `Segue em anexo a Ficha de Atendimento de ${nome}.\n\nMedicalField`,
    attachments: [{ filename: `ficha-${atendimento.id}.pdf`, content: pdf }],
  });
}

module.exports = { enviarFicha };
