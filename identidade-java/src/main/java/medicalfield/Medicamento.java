package medicalfield;

/** Uma linha da tabela medicamento, do jeito que sai no JSON do GET /medicamento. */
public record Medicamento(
        String id,
        String nome,
        String apresentacao,
        boolean ativo,
        String updatedAt) {
}
