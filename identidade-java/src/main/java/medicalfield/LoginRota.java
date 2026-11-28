package medicalfield;

import io.javalin.http.Context;
import io.javalin.http.UnauthorizedResponse;
import org.mindrot.jbcrypt.BCrypt;

import java.util.Map;

/**
 * POST /auth/login — a única rota sem token.
 * Recebe {"registro": "CRM-12345", "senha": "senha123"} e devolve o token.
 */
public class LoginRota {

    // O que o cliente manda no corpo da requisição
    public record PedidoLogin(String registro, String senha) {}

    private static final ProfissionalRepositorio repositorio = new ProfissionalRepositorio();

    public static void entrar(Context ctx) throws Exception {
        PedidoLogin pedido = ctx.bodyAsClass(PedidoLogin.class);

        Profissional profissional = repositorio.buscarPorRegistro(pedido.registro());

        // BCrypt.checkpw pega o sal guardado dentro do hash, refaz o hash da senha digitada
        // e compara. A senha nunca é guardada nem comparada em texto puro (D5).
        boolean senhaCerta = profissional != null
                && profissional.ativo()
                && pedido.senha() != null
                && BCrypt.checkpw(pedido.senha(), profissional.senhaHash());

        if (!senhaCerta) {
            // Mesma mensagem para "registro não existe" e "senha errada":
            // assim ninguém descobre quais registros existem tentando.
            throw new UnauthorizedResponse("Registro ou senha inválidos");
        }

        // Login certo: o log desta requisição já fica com o id do profissional
        ctx.attribute("profissionalId", profissional.id());

        ctx.json(Map.of(
                "token", Token.gerar(profissional),
                "profissional", Map.of(
                        "id", profissional.id(),
                        "registro", profissional.registro(),
                        "tipo", profissional.tipo(),
                        "nome", profissional.nome())));
    }
}
