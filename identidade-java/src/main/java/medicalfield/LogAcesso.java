package medicalfield;

import io.javalin.http.Context;

/**
 * Middleware de log de acesso: primeiro elo da corrente (log → auth → rota).
 * Ele tem duas metades:
 *  - inicio(): roda ANTES de tudo e só anota a hora de chegada;
 *  - fim(): roda DEPOIS que a resposta foi montada e grava a linha (D9).
 * Gravar na volta é o que permite saber o status (200, 401...), o tempo em ms
 * e o id do profissional que o middleware de auth descobriu.
 */
public class LogAcesso {

    private static final LogAcessoRepositorio repositorio = new LogAcessoRepositorio();

    public static void inicio(Context ctx) {
        ctx.attribute("inicio", System.currentTimeMillis());
    }

    public static void fim(Context ctx) {
        Long inicio = ctx.attribute("inicio");
        long tempoMs = System.currentTimeMillis() - (inicio == null ? System.currentTimeMillis() : inicio);
        String profissionalId = ctx.attribute("profissionalId"); // fica null se o auth barrou
        String ip = ctx.ip();
        String metodo = ctx.method().name();
        String rota = ctx.path();
        int status = ctx.status().getCode();

        // Também mostra no console, para acompanhar ao vivo na apresentação
        System.out.printf("[LOG] %s %s %s -> %d (%d ms) profissional=%s%n",
                ip, metodo, rota, status, tempoMs, profissionalId);

        try {
            repositorio.gravar(ip, profissionalId, metodo, rota, status, tempoMs);
        } catch (Exception e) {
            // Se o banco falhar, a resposta já foi montada; só avisamos no console
            System.out.println("[LOG] não consegui gravar no banco: " + e.getMessage());
        }
    }
}
