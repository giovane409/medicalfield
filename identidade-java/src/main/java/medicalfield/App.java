package medicalfield;

import io.javalin.Javalin;

/**
 * Ponto de entrada do serviço de Identidade e Cadastros (porta 8081).
 * Aqui fica a ordem da corrente de middlewares e a lista de rotas.
 */
public class App {

    public static void main(String[] args) {
        Config.carregar();

        MedicamentoRepositorio medicamentos = new MedicamentoRepositorio();
        ProfissionalRepositorio profissionais = new ProfissionalRepositorio();

        Javalin app = Javalin.create(config -> {
            // CORS: deixa o portal (que roda em outra porta) chamar este serviço pelo navegador
            config.bundledPlugins.enableCors(cors -> cors.addRule(regra -> regra.anyHost()));
        });

        // PADRÃO: Chain of Responsibility — log → auth → rota; cada elo faz sua parte ou barra a requisição
        app.before(LogAcesso::inicio);        // elo 1: anota a hora de chegada
        app.before(Autenticacao::verificar);  // elo 2: sem token válido, para aqui com 401
        app.after(LogAcesso::fim);            // na volta: grava o log já sabendo status, tempo e profissional

        // elo 3: as rotas
        app.post("/auth/login", LoginRota::entrar);
        app.get("/medicamento", ctx -> ctx.json(medicamentos.listar()));
        app.post("/medicamento", MedicamentoRota::cadastrar);
        app.get("/profissional", ctx -> ctx.json(profissionais.listar()));

        // Erros viram JSON {"erro": "..."}, no mesmo formato nos 3 serviços
        app.exception(io.javalin.http.HttpResponseException.class, (e, ctx) -> {
            ctx.status(e.getStatus()).json(java.util.Map.of("erro", e.getMessage()));
        });
        app.exception(Exception.class, (e, ctx) -> {
            System.out.println("[ERRO] " + e);
            ctx.status(500).json(java.util.Map.of("erro", "Erro interno: " + e.getMessage()));
        });

        app.start(Config.pegarInt("PORTA"));
    }
}
