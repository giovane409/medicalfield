package medicalfield;

import com.auth0.jwt.JWT;
import com.auth0.jwt.algorithms.Algorithm;
import com.auth0.jwt.interfaces.DecodedJWT;

import java.time.Instant;
import java.time.temporal.ChronoUnit;

/**
 * Cria e confere o token JWT.
 * O token tem 3 partes: cabeçalho.dados.assinatura.
 * Os dados (id, nome, tipo, validade) são legíveis por qualquer um; o que protege é a assinatura,
 * feita com o JWT_SEGREDO. Sem o segredo, ninguém consegue criar uma assinatura válida.
 */
public class Token {

    /** Monta o token depois de um login certo. */
    public static String gerar(Profissional profissional) {
        Algorithm algoritmo = Algorithm.HMAC256(Config.pegar("JWT_SEGREDO"));
        Instant validoAte = Instant.now().plus(Config.pegarInt("JWT_EXPIRACAO_MIN"), ChronoUnit.MINUTES);
        return JWT.create()
                .withSubject(profissional.id())             // "sub": quem é o dono do token
                .withClaim("nome", profissional.nome())
                .withClaim("tipo", profissional.tipo())
                .withClaim("registro", profissional.registro())
                .withExpiresAt(validoAte)                    // "exp": depois disso, o token não vale mais
                .sign(algoritmo);                            // assina com HS256 e o segredo
    }

    /**
     * Confere a assinatura e a validade.
     * Se o token foi alterado, foi assinado com outro segredo ou já venceu,
     * a biblioteca lança uma exceção (JWTVerificationException).
     */
    public static DecodedJWT validar(String token) {
        Algorithm algoritmo = Algorithm.HMAC256(Config.pegar("JWT_SEGREDO"));
        return JWT.require(algoritmo).build().verify(token);
    }
}
