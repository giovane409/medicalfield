package medicalfield;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

/**
 * Abre conexões com o PostgreSQL usando os dados do .env.
 * Cada chamada abre uma conexão nova, e quem usa fecha com try-with-resources.
 * É a forma mais simples; num sistema grande usaríamos um pool de conexões.
 */
public class Banco {

    public static Connection conectar() throws SQLException {
        return DriverManager.getConnection(
                Config.pegar("DB_URL"),
                Config.pegar("DB_USUARIO"),
                Config.pegar("DB_SENHA"));
    }
}
