package medicalfield;

import com.auth0.jwt.exceptions.JWTVerificationException;
import com.auth0.jwt.interfaces.DecodedJWT;
import io.javalin.http.Context;
import io.javalin.http.HandlerType;
import io.javalin.http.UnauthorizedResponse;

import java.util.Set;

/**
 * Middleware de autenticação: segundo elo da corrente (log → auth → rota).
 * Confere o cabeçalho "Authorization: Bearer <token>".
 * Se o token for válido, guarda o id do profissional na requisição (o log usa) e deixa passar.
 * Se não for, barra com 401 e a rota nem chega a rodar.
 */
public class Autenticacao {

    // Únicas rotas que não pedem token. O enunciado só libera o login.
    private static final Set<String> ROTAS_PUBLICAS = Set.of("/auth/login");

    public static void verificar(Context ctx) {
        // OPTIONS é a "pergunta prévia" que o navegador faz antes de chamar outra porta (CORS).
        // Ela não carrega token, então deixamos passar.
        if (ctx.method() == HandlerType.OPTIONS) return;
        if (ROTAS_PUBLICAS.contains(ctx.path())) return;

        String cabecalho = ctx.header("Authorization");
        if (cabecalho == null || !cabecalho.startsWith("Bearer ")) {
            throw new UnauthorizedResponse("Token ausente");
        }
        String token = cabecalho.substring("Bearer ".length());

        try {
            DecodedJWT dados = Token.validar(token);
            // "sub" do token = id do profissional. A partir daqui, o log sabe quem fez a requisição.
            ctx.attribute("profissionalId", dados.getSubject());
        } catch (JWTVerificationException e) {
            throw new UnauthorizedResponse("Token inválido ou expirado");
        }
    }
}
