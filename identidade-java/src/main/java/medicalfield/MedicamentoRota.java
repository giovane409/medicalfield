package medicalfield;

import io.javalin.http.BadRequestResponse;
import io.javalin.http.Context;

/**
 * POST /medicamento — cadastra um medicamento novo (usado pelo portal e pelo Postman).
 * Recebe {"nome": "Diazepam", "apresentacao": "ampola 5 mg/ml"} e devolve o medicamento com id (201).
 * O cliente recebe o novo no próximo "Receber dados" (GET /medicamento).
 */
public class MedicamentoRota {

    // O que chega no corpo da requisição
    public record PedidoMedicamento(String nome, String apresentacao) {}

    private static final MedicamentoRepositorio repositorio = new MedicamentoRepositorio();

    public static void cadastrar(Context ctx) throws Exception {
        PedidoMedicamento pedido = ctx.bodyAsClass(PedidoMedicamento.class);
        if (pedido.nome() == null || pedido.nome().isBlank()) {
            throw new BadRequestResponse("Informe o nome do medicamento");
        }
        String apresentacao = pedido.apresentacao() == null || pedido.apresentacao().isBlank()
                ? null : pedido.apresentacao().trim();
        ctx.status(201).json(repositorio.salvar(pedido.nome().trim(), apresentacao));
    }
}
