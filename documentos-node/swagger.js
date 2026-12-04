// Documentação Swagger (OpenAPI) das rotas dos 3 serviços, na página /docs.
// O arquivo openapi.json descreve cada rota; aqui só dizemos em qual endereço cada grupo de rotas mora,
// usando os mesmos endereços do .env que o portal usa. Assim o "Try it out" chama o serviço certo.
const swaggerUi = require('swagger-ui-express');
const config = require('./config');
const especificacao = require('./openapi.json');

// Primeira palavra da tag de cada rota → endereço do serviço dono dela
const enderecos = {
  Identidade: config.URL_PUBLICA_IDENTIDADE, // Java
  'Clínico': config.URL_PUBLICA_CLINICO,     // Python
  'Sincronização': config.URL_PUBLICA_CLINICO, // Python
  Documentos: '/',                           // este próprio serviço (Node)
};

for (const caminho of Object.values(especificacao.paths)) {
  const tag = Object.values(caminho)[0].tags[0];
  caminho.servers = [{ url: enderecos[tag.split(' ')[0]] }];
}

// Devolve os dois middlewares do Express que montam a página: arquivos do Swagger UI + a página com o nosso JSON
module.exports = [swaggerUi.serve, swaggerUi.setup(especificacao, {
  customSiteTitle: 'MedicalField - Swagger',
  swaggerOptions: { persistAuthorization: true }, // o token colado no Authorize continua depois do F5
})];
