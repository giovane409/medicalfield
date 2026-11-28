package medicalfield;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;

/**
 * Lê o arquivo .env (linhas CHAVE=valor) uma vez, quando o serviço sobe.
 * Todo valor que alguém pode querer mudar (porta, banco, segredo, expiração) vem daqui,
 * e não fica escrito no meio do código.
 */
public class Config {

    private static final Map<String, String> valores = new HashMap<>();

    /** Carrega o .env da pasta onde o comando java foi rodado. */
    public static void carregar() {
        try {
            for (String linha : Files.readAllLines(Path.of(".env"))) {
                linha = linha.trim();
                // pula linha vazia e comentário
                if (linha.isEmpty() || linha.startsWith("#")) continue;
                int igual = linha.indexOf('=');
                if (igual < 0) continue;
                valores.put(linha.substring(0, igual).trim(), linha.substring(igual + 1).trim());
            }
        } catch (IOException e) {
            throw new RuntimeException("Não achei o arquivo .env nesta pasta. Rode: cp .env.exemplo .env", e);
        }
    }

    /** Devolve o valor da chave; se ela faltar no .env, para o serviço com uma mensagem clara. */
    public static String pegar(String chave) {
        String valor = valores.get(chave);
        if (valor == null || valor.isEmpty()) {
            throw new RuntimeException("Falta a chave " + chave + " no arquivo .env");
        }
        return valor;
    }

    public static int pegarInt(String chave) {
        return Integer.parseInt(pegar(chave));
    }
}
