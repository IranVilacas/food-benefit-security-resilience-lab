from src.lab import FoodBenefitLab, Category
lab=FoodBenefitLab(); card=lab.create_card("colaborador-1","1234")
print(lab.credit_batch("lote-janeiro",card.id,Category.ALIMENTACAO,"600.00"))
print(lab.credit_batch("lote-janeiro",card.id,Category.ALIMENTACAO,"600.00"))  # duplicado ignorado
print(lab.authorize(card.id,"colaborador-1","1234","5411","150.00","compra-1"))
print(lab.authorize(card.id,"colaborador-1","1234","5411","150.00","compra-1"))  # retry sem cobrar 2x
print("saldo alimentação:",card.balances[Category.ALIMENTACAO],"| auditoria íntegra:",lab.audit_intact())
