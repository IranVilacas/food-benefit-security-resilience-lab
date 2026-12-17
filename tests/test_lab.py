import threading, unittest
from decimal import Decimal
from src.lab import FoodBenefitLab, Category

class LabTest(unittest.TestCase):
    def setUp(self):
        self.lab=FoodBenefitLab(); self.card=self.lab.create_card("u1","1234")
        self.lab.credit_batch("lote1",self.card.id,Category.ALIMENTACAO,"200.00")
        self.lab.credit_batch("lote2",self.card.id,Category.REFEICAO,"100.00")
    def buy(self,**kw):
        d=dict(card_id=self.card.id,requester_id="u1",pin="1234",mcc="5411",amount="50.00",idempotency_key="k1")
        d.update(kw); return self.lab.authorize(**d)
    def test_category_separation(self):
        with self.assertRaises(ValueError): self.buy(mcc="5812",amount="150.00")  # refeição só tem 100
    def test_idempotent_retry_no_double_charge(self):
        self.buy(); r=self.buy(); self.assertTrue(r["replayed"])
        self.assertEqual(self.card.balances[Category.ALIMENTACAO],Decimal("150.00"))
    def test_duplicate_credit_batch_ignored(self):
        self.assertEqual(self.lab.credit_batch("lote1",self.card.id,Category.ALIMENTACAO,"200.00")["status"],"duplicate_ignored")
        self.assertEqual(self.card.balances[Category.ALIMENTACAO],Decimal("200.00"))
    def test_idor_blocked(self):
        with self.assertRaises(PermissionError): self.buy(requester_id="outro")
    def test_pin_bruteforce_blocks(self):
        for i in range(3):
            with self.assertRaises(PermissionError): self.buy(pin="9999",idempotency_key=f"p{i}")
        self.assertTrue(self.card.blocked)
    def test_concurrent_no_double_spend(self):
        results=[]
        def attempt(n):
            try: results.append(self.buy(amount="150.00",idempotency_key=f"c{n}")["status"])
            except ValueError: results.append("denied")
        ts=[threading.Thread(target=attempt,args=(i,)) for i in range(10)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(results.count("approved"),1)
        self.assertGreaterEqual(self.card.balances[Category.ALIMENTACAO],Decimal("0"))
    def test_timeout_queues_without_debit(self):
        r=self.buy(authorizer_up=False)
        self.assertEqual(r["status"],"queued_offline")
        self.assertEqual(self.card.balances[Category.ALIMENTACAO],Decimal("200.00"))
    def test_circuit_breaker_opens(self):
        for i in range(3): self.buy(authorizer_up=False,idempotency_key=f"t{i}")
        self.assertEqual(self.buy(idempotency_key="t9")["reason"],"circuit_open")
    def test_daily_limit(self):
        self.card.daily_limit=Decimal("60.00"); self.buy()
        with self.assertRaises(ValueError): self.buy(idempotency_key="k2",amount="20.00")
    def test_reverse_once(self):
        tx=self.buy()["tx_id"]; self.lab.reverse(tx,"r1"); r=self.lab.reverse(tx,"r1")
        self.assertTrue(r["replayed"]); self.assertEqual(self.card.balances[Category.ALIMENTACAO],Decimal("200.00"))
    def test_reconcile_detects_difference(self):
        tx=self.buy()["tx_id"]
        self.assertTrue(self.lab.reconcile([{"tx_id":tx,"amount":"50.00"}])["ok"])
        self.assertFalse(self.lab.reconcile([{"tx_id":tx,"amount":"55.00"}])["ok"])
    def test_audit_chain_and_token(self):
        self.buy(); self.assertTrue(self.lab.audit_intact()); self.assertTrue(self.card.token.startswith("tok_"))
if __name__=="__main__": unittest.main()
