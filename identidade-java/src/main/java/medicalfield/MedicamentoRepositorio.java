package medicalfield;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

// PADRÃO: Repository — todo o SQL da tabela medicamento fica aqui; as rotas GET e POST /medicamento não veem SQL
public class MedicamentoRepositorio {

    public List<Medicamento> listar() throws SQLException {
        String sql = "SELECT id, nome, apresentacao, ativo, updated_at FROM medicamento ORDER BY nome";
        List<Medicamento> lista = new ArrayList<>();
        try (Connection conexao = Banco.conectar();
             PreparedStatement comando = conexao.prepareStatement(sql);
             ResultSet linha = comando.executeQuery()) {
            while (linha.next()) {
                lista.add(new Medicamento(
                        linha.getString("id"),
                        linha.getString("nome"),
                        linha.getString("apresentacao"),
                        linha.getBoolean("ativo"),
                        linha.getString("updated_at")));
            }
        }
        return lista;
    }

    /** Grava um medicamento novo e devolve ele como ficou no banco (com id e data). */
    public Medicamento salvar(String nome, String apresentacao) throws SQLException {
        String sql = "INSERT INTO medicamento (id, nome, apresentacao) VALUES (?, ?, ?) "
                + "RETURNING id, nome, apresentacao, ativo, updated_at";
        try (Connection conexao = Banco.conectar();
             PreparedStatement comando = conexao.prepareStatement(sql)) {
            comando.setObject(1, UUID.randomUUID());
            comando.setString(2, nome);
            comando.setString(3, apresentacao);
            try (ResultSet linha = comando.executeQuery()) {
                linha.next();
                return new Medicamento(
                        linha.getString("id"),
                        linha.getString("nome"),
                        linha.getString("apresentacao"),
                        linha.getBoolean("ativo"),
                        linha.getString("updated_at"));
            }
        }
    }
}
