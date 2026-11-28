package medicalfield;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

// PADRÃO: Repository — todo o SQL da tabela medicamento fica aqui; a rota GET /medicamento não vê SQL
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
}
