# Falhas, instabilidades e melhorias — benefício alimentação

## Segurança
- **Gasto duplo (corrida):** duas autorizações simultâneas leem o mesmo saldo. Correção: transação/lock atômico e saldo nunca negativo (teste com 10 threads).
- **Retry sem idempotência:** terminal repete após timeout e cobra de novo. Correção: chave de idempotência por compra/estorno/lote de crédito.
- **Categoria/MCC:** saldo alimentação usado em restaurante viola regra do benefício. Correção: saldo separado e validação do MCC do credenciado.
- **PIN:** força bruta e PIN em texto puro. Correção: PBKDF2+salt, comparação constante, bloqueio após 3 falhas.
- **IDOR:** trocar o ID do cartão na API. Correção: autorização por dono em toda operação.
- **Dados do cartão:** nunca armazenar/expor número real; token opaco.

## Instabilidade
- **Timeout do autorizador:** resultado desconhecido não pode debitar nem aprovar no escuro; enfileirar e reconciliar.
- **Cascata de falhas:** circuit breaker abre, fila offline com backoff e half-open após cooldown.
- **Divergência de liquidação:** conciliação diária aprovado × liquidado gera alerta; nunca ajuste silencioso.

## Melhorias futuras (produção)
Fila durável (outbox), banco transacional, observabilidade/alertas, testes de carga, antifraude por velocidade/localização, 3-D Secure/app approval e plano de contingência offline com limite de risco.
