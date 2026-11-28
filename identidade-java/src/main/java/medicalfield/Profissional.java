package medicalfield;

/**
 * Uma linha da tabela profissional.
 * "record" é uma classe de dados do Java: o compilador cria construtor e getters sozinho.
 */
public record Profissional(
        String id,
        String registro,   // CRM-12345, COREN-9876 ou SOC-0042
        String tipo,       // CRM, COREN ou SOCORRISTA
        String nome,
        String senhaHash,  // hash BCrypt; nunca sai na resposta da API
        boolean ativo) {
}
