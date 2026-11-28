package medicalfield;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

// PADRÃO: Repository — todo o SQL da tabela profissional fica aqui; o login e as rotas só chamam métodos
public class ProfissionalRepositorio {

    /** Busca pelo registro (ex.: CRM-12345). Devolve null se não existir. */
    public Profissional buscarPorRegistro(String registro) throws SQLException {
        String sql = "SELECT id, registro, tipo, nome, senha_hash, ativo FROM profissional WHERE registro = ?";
        try (Connection conexao = Banco.conectar();
             PreparedStatement comando = conexao.prepareStatement(sql)) {
            // O "?" é preenchido pelo driver: isso impede SQL injection
            comando.setString(1, registro);
            try (ResultSet linha = comando.executeQuery()) {
                if (!linha.next()) return null;
                return new Profissional(
                        linha.getString("id"),
                        linha.getString("registro"),
                        linha.getString("tipo"),
                        linha.getString("nome"),
                        linha.getString("senha_hash"),
                        linha.getBoolean("ativo"));
            }
        }
    }

    /** Lista os profissionais para o portal, SEM o hash da senha. */
    public List<Map<String, Object>> listar() throws SQLException {
        String sql = "SELECT id, registro, tipo, nome, ativo FROM profissional ORDER BY nome";
        List<Map<String, Object>> lista = new ArrayList<>();
        try (Connection conexao = Banco.conectar();
             PreparedStatement comando = conexao.prepareStatement(sql);
             ResultSet linha = comando.executeQuery()) {
            while (linha.next()) {
                lista.add(Map.of(
                        "id", linha.getString("id"),
                        "registro", linha.getString("registro"),
                        "tipo", linha.getString("tipo"),
                        "nome", linha.getString("nome"),
                        "ativo", linha.getBoolean("ativo")));
            }
        }
        return lista;
    }
}
