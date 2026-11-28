package medicalfield;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.sql.Types;

// PADRÃO: Repository — o middleware de log não escreve SQL; só chama gravar()
public class LogAcessoRepositorio {

    public void gravar(String ip, String profissionalId, String metodo, String rota,
                       int status, long tempoMs) throws SQLException {
        String sql = "INSERT INTO log_acesso (ip, profissional_id, metodo, rota, status, tempo_ms, servico) "
                   + "VALUES (?, ?::uuid, ?, ?, ?, ?, 'identidade')";
        try (Connection conexao = Banco.conectar();
             PreparedStatement comando = conexao.prepareStatement(sql)) {
            comando.setString(1, ip);
            // sem token válido, o profissional fica vazio (NULL) no log
            if (profissionalId == null) comando.setNull(2, Types.VARCHAR);
            else comando.setString(2, profissionalId);
            comando.setString(3, metodo);
            comando.setString(4, rota);
            comando.setInt(5, status);
            comando.setLong(6, tempoMs);
            comando.executeUpdate();
        }
    }
}
