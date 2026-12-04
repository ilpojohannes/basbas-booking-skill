"""Optional host notification contract; no built-in transport or credentials."""
from typing import Protocol
class Delivery(Protocol):
 def capabilities(self)->dict:...
 def verify_target(self,target:str)->bool:...
 def send_once(self,target:str,event:dict,idempotency_key:str)->str:...
 def read(self,receipt:str)->dict:...
def deliver(host:Delivery,target:str,event:dict,*,approved=False):
 """Only a verified receipt means delivered; an event on stdout does not.
 Host must durably deduplicate send_once across retries using the event ID.
 """
 if approved is not True:raise PermissionError('delivery_requires_approval')
 caps=host.capabilities()
 if caps.get('private_delivery') is not True or caps.get('durable_idempotency') is not True or host.verify_target(target) is not True:raise ValueError('verified_private_delivery_required')
 if set(event)!={'kind','date','slot','party','event_id'} or event['kind']!='availability':raise ValueError('availability_event_required')
 receipt=host.send_once(target,event,event['event_id'])
 if host.read(receipt)!={'receipt':receipt,'target':target,'event_id':event['event_id'],'status':'delivered'}:raise RuntimeError('delivery_unverified')
 return {'event_id':event['event_id'],'status':'delivered'}
