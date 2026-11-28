// Lê o .env uma vez, quando o serviço sobe. Todo valor configurável sai daqui.
// process.loadEnvFile já vem no Node 22: não precisa de biblioteca.
const path = require('path');

try {
  process.loadEnvFile(path.join(__dirname, '.env'));
} catch (erro) {
  throw new Error('Não achei o arquivo .env nesta pasta. Rode: cp .env.exemplo .env');
}

function pegar(chave) {
  const valor = process.env[chave];
  if (!valor) throw new Error(`Falta a chave ${chave} no arquivo .env`);
  return valor;
}

module.exports = {
  PORTA: Number(pegar('PORTA')),
  DB_URL: pegar('DB_URL'),
  JWT_SEGREDO: pegar('JWT_SEGREDO'),
  URL_CLINICO: pegar('URL_CLINICO'),
  URL_PUBLICA_IDENTIDADE: pegar('URL_PUBLICA_IDENTIDADE'),
  URL_PUBLICA_CLINICO: pegar('URL_PUBLICA_CLINICO'),
  SMTP_HOST: pegar('SMTP_HOST'),
  SMTP_PORTA: Number(pegar('SMTP_PORTA')),
  SMTP_USUARIO: pegar('SMTP_USUARIO'),
  SMTP_SENHA: pegar('SMTP_SENHA'),
};
