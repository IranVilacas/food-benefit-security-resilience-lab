# Food Benefit Security & Resilience Lab

Projeto de portfólio **dedicado ao domínio de benefício alimentação** (cartão alimentação/refeição, como os operados por empresas do setor — ex.: Alelo), focado em **possíveis falhas de segurança, instabilidades e soluções de melhoria**.

> Simulação educacional: sem marca/assets, sem vínculo com a Alelo, sem dados reais e sem dinheiro real. Nenhuma falha real de empresa alguma é afirmada; são cenários plausíveis de sistemas de benefício.

## Falhas simuladas → soluções implementadas
| Falha / instabilidade | Solução no código |
|---|---|
| Gasto duplo em compras simultâneas | Lock atômico na autorização |
| Retry do terminal cobra 2x | Idempotência por chave |
| Lote de crédito da empresa reenviado | Idempotência por lote |
| Alimentação pagando restaurante (e vice-versa) | Saldo por categoria + MCC do estabelecimento |
| Força bruta de PIN | PBKDF2 com salt + bloqueio após 3 falhas |
| IDOR (usar cartão de outro) | Autorização por dono |
| Timeout do autorizador (resultado desconhecido) | Não debita; fila offline p/ reconciliação |
| Autorizador instável derruba tudo | Circuit breaker com cooldown |
| Estorno repetido devolve 2x | Estorno idempotente único |
| Divergência aprovado × liquidado | Conciliação com alerta |
| Adulteração de registros | Auditoria com hash encadeado |
| Vazamento de número do cartão | Token opaco |

Detalhes em [`docs/falhas-e-solucoes.md`](docs/falhas-e-solucoes.md) e guia de entrevista em [`docs/guia-entrevista.md`](docs/guia-entrevista.md).

```bash
python -m unittest discover -s tests -v   # 12 testes
python -m src.demo
```

## English
Simulated food-benefit (meal/grocery card) security & resilience lab: double-spend, idempotency, category/MCC rules, PIN brute-force lockout, IDOR, authorizer timeouts, circuit breaker, single reversal, settlement reconciliation and hash-chained audit. Portfolio project, no affiliation, no real data or money.

---
<!-- marca-iran-vilacas -->
### ✦ Marca do autor

<p align="center"><img src="https://raw.githubusercontent.com/IranVilacas/IranVilacas/main/assets/marca-iran.jpg" alt="Marca de Iran Vilacas" width="420"></p>

**Iran Vilacas** — Analista de Desenvolvimento Jr. | Sistemas de Informação  
[GitHub](https://github.com/IranVilacas) · [LinkedIn](https://www.linkedin.com/in/iran-vilacas-0ba99320a/) · Rio das Ostras/RJ, Brasil

> Construído com curiosidade, código e persistência. — **Iran Vilacas**
