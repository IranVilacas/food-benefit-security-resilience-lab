"""Laboratório simulado de segurança e resiliência para benefício alimentação.

Sem marca, sem dados reais e sem dinheiro real. Cada mecanismo abaixo corrige
uma falha plausível de um sistema de cartão alimentação/refeição.
"""
from __future__ import annotations
import hashlib, hmac, secrets, threading, time
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum

class Category(str, Enum):
    ALIMENTACAO="alimentacao"  # mercado/supermercado
    REFEICAO="refeicao"        # restaurante/lanchonete

# MCC simulado -> categoria permitida
MERCHANT_CATEGORY={"5411":Category.ALIMENTACAO,"5499":Category.ALIMENTACAO,
                   "5812":Category.REFEICAO,"5814":Category.REFEICAO}

def money(v)->Decimal:
    try: d=Decimal(str(v))
    except InvalidOperation: raise ValueError("valor inválido")
    if d<=0 or d!=d.quantize(Decimal("0.01")): raise ValueError("valor deve ser positivo com 2 casas")
    return d

@dataclass
class Card:
    id:str; owner_id:str; pin_hash:str; salt:str
    balances:dict=field(default_factory=lambda:{c:Decimal("0.00") for c in Category})
    blocked:bool=False; failed_pin:int=0; daily_limit:Decimal=Decimal("300.00")
    spent_today:Decimal=Decimal("0.00"); token:str=""

class CircuitBreaker:
    """Instabilidade do autorizador: abre após falhas, evita cascata, half-open depois."""
    def __init__(self,threshold=3,cooldown=30,clock=time.monotonic):
        self.threshold,self.cooldown,self.clock=threshold,cooldown,clock
        self.failures=0; self.opened_at=None
    def allow(self):
        if self.opened_at is None: return True
        if self.clock()-self.opened_at>=self.cooldown:
            self.opened_at=None; self.failures=0; return True
        return False
    def success(self): self.failures=0; self.opened_at=None
    def failure(self):
        self.failures+=1
        if self.failures>=self.threshold: self.opened_at=self.clock()

class FoodBenefitLab:
    def __init__(self):
        self.cards={}; self.lock=threading.RLock()
        self.idempotent={}          # chave -> resultado (retry de terminal não cobra 2x)
        self.transactions=[]; self.audit=[]; self.last_hash="GENESIS"
        self.pending_queue=[]       # fila offline com backoff
        self.breaker=CircuitBreaker()
        self.credit_batches=set()   # lote de crédito duplicado não credita 2x

    # --- segurança: PIN com PBKDF2+salt, token opaco (nunca número real do cartão)
    def create_card(self,owner_id,pin):
        if len(pin)<4 or not pin.isdigit(): raise ValueError("PIN inválido")
        salt=secrets.token_hex(16)
        h=hashlib.pbkdf2_hmac("sha256",pin.encode(),bytes.fromhex(salt),120_000).hex()
        card=Card(id=secrets.token_hex(6),owner_id=owner_id,pin_hash=h,salt=salt,
                  token="tok_"+secrets.token_urlsafe(18))
        self.cards[card.id]=card; self._audit("card_created",card.id); return card

    def _audit(self,event,ref):
        payload=f"{self.last_hash}|{event}|{ref}"
        self.last_hash=hashlib.sha256(payload.encode()).hexdigest()
        self.audit.append((event,ref,self.last_hash))
    def audit_intact(self):
        prev="GENESIS"
        for event,ref,h in self.audit:
            if hashlib.sha256(f"{prev}|{event}|{ref}".encode()).hexdigest()!=h: return False
            prev=h
        return True

    def credit_batch(self,batch_id,card_id,category,amount):
        """Falha: reenvio do arquivo de crédito da empresa. Correção: idempotência por lote."""
        with self.lock:
            if batch_id in self.credit_batches: return {"status":"duplicate_ignored"}
            self.credit_batches.add(batch_id)
            self.cards[card_id].balances[Category(category)]+=money(amount)
            self._audit("credit",batch_id); return {"status":"credited"}

    def _check_pin(self,card,pin):
        h=hashlib.pbkdf2_hmac("sha256",pin.encode(),bytes.fromhex(card.salt),120_000).hex()
        if not hmac.compare_digest(h,card.pin_hash):
            card.failed_pin+=1
            if card.failed_pin>=3: card.blocked=True  # força bruta de PIN
            raise PermissionError("PIN incorreto")
        card.failed_pin=0

    def authorize(self,card_id,requester_id,pin,mcc,amount,idempotency_key,authorizer_up=True):
        """Autorização atômica: lock evita gasto duplo em compras simultâneas."""
        with self.lock:
            if idempotency_key in self.idempotent:
                return {**self.idempotent[idempotency_key],"replayed":True}
            card=self.cards.get(card_id)
            if card is None: raise ValueError("cartão não encontrado")
            if card.owner_id!=requester_id: raise PermissionError("acesso negado")  # IDOR
            if card.blocked: raise PermissionError("cartão bloqueado")
            self._check_pin(card,pin)
            category=MERCHANT_CATEGORY.get(mcc)
            if category is None: raise ValueError("estabelecimento não credenciado")
            amt=money(amount)
            if card.balances[category]<amt: raise ValueError("saldo insuficiente na categoria")
            if card.spent_today+amt>card.daily_limit: raise ValueError("limite diário excedido")
            if not self.breaker.allow():
                self.pending_queue.append(idempotency_key)
                return {"status":"queued_offline","reason":"circuit_open"}
            if not authorizer_up:
                # Timeout: resultado desconhecido NÃO debita; vai para reconciliação/fila.
                self.breaker.failure(); self.pending_queue.append(idempotency_key)
                return {"status":"queued_offline","reason":"authorizer_timeout"}
            self.breaker.success()
            card.balances[category]-=amt; card.spent_today+=amt
            tx={"id":secrets.token_hex(6),"card_id":card_id,"category":category.value,
                "amount":str(amt),"status":"approved"}
            self.transactions.append(tx); self._audit("purchase",tx["id"])
            result={"status":"approved","tx_id":tx["id"],"balance":str(card.balances[category])}
            self.idempotent[idempotency_key]=result; return result

    def reverse(self,tx_id,idempotency_key):
        """Estorno único: repetir estorno não devolve saldo duas vezes."""
        with self.lock:
            if idempotency_key in self.idempotent:
                return {**self.idempotent[idempotency_key],"replayed":True}
            tx=next((t for t in self.transactions if t["id"]==tx_id),None)
            if tx is None or tx["status"]!="approved": raise ValueError("transação não estornável")
            card=self.cards[tx["card_id"]]; amt=Decimal(tx["amount"])
            card.balances[Category(tx["category"])]+=amt; card.spent_today-=amt
            tx["status"]="reversed"; self._audit("reversal",tx_id)
            result={"status":"reversed","tx_id":tx_id}
            self.idempotent[idempotency_key]=result; return result

    def reconcile(self,settlement:list[dict]):
        """Conciliação: divergência entre aprovado e liquidado vira alerta, não ajuste silencioso."""
        approved={t["id"]:t["amount"] for t in self.transactions if t["status"]=="approved"}
        diffs=[]
        for row in settlement:
            if approved.get(row["tx_id"])!=row["amount"]:
                diffs.append({"tx_id":row["tx_id"],"expected":approved.get(row["tx_id"]),"settled":row["amount"]})
        return {"ok":not diffs,"differences":diffs}
