import unittest,sys,json,tempfile
from pathlib import Path
from datetime import datetime,timedelta
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import watch,safety
C=json.loads((Path(__file__).resolve().parents[1]/'templates/campaign.example.json').read_text())
NOW=safety.aware('2026-11-01T12:00:00+02:00')
def config(mode='notify-only'):
 return dict(watch_id='test-watch',mode=mode,campaigns=[dict(C,windows=[{'start':NOW.isoformat(),'end':(NOW+timedelta(days=1)).isoformat()}])],starts_at=NOW.isoformat(),deadline=(NOW+timedelta(days=1)).isoformat(),min_lead_minutes=60,poll_seconds=600)
class WatchTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=watch.STATE;watch.STATE=Path(self.tmp.name)
 def tearDown(self):watch.STATE=self.old;self.tmp.cleanup()
 def tick(self,w=None,result=None,now=NOW):
  return watch.tick(w or config(),now=now,probe=lambda c:result or ({'outcome':'dry-run-ready','slot':'18:00'},0),jitter=lambda:0)
 def test_found_restart_dedupe_disappeared(self):
  w=config();a=self.tick(w);self.assertEqual(len(a['events']),1)
  self.assertEqual(self.tick(w,now=NOW+timedelta(minutes=11))['events'],[])
  self.assertEqual(self.tick(w,result=({'outcome':'retryable-before-write'},10),now=NOW+timedelta(minutes=22))['events'],[])
  self.assertEqual(self.tick(w,now=NOW+timedelta(minutes=33))['events'],[])
 def test_expiry_stop(self):
  self.assertEqual(self.tick(now=NOW+timedelta(days=2))['status'],'expired')
  self.assertEqual(self.tick()['status'],'expired')
 def test_manual_stop(self):
  watch.stop(config());self.assertEqual(self.tick()['status'],'stopped')
 def test_backend_backoff_restart(self):
  r=self.tick(result=({'outcome':'fatal-before-write','retry_after_seconds':2000},11))
  self.assertGreaterEqual((safety.aware(r['next_poll'])-NOW).total_seconds(),2000)
  self.assertEqual(self.tick(now=NOW+timedelta(minutes=11))['events'],[])
 def test_leadtime(self):
  w=config();w['min_lead_minutes']=60*24*30
  self.assertEqual(self.tick(w)['status'],'lead-time-ended')
 def test_scope_and_approval(self):
  w=config('auto-book');p=Path(self.tmp.name)/'approval.json'
  safety.atomic_private_json(p,{'approved':True,'watch':w,'terms_fingerprints':{C['date']:'terms'}})
  watch.authorize(w,p,w['campaigns'][0],'terms',NOW)
  changed=dict(w,poll_seconds=900)
  with self.assertRaises(ValueError):watch.authorize(changed,p,C,'terms',NOW)
 def test_no_booking_without_approval(self):
  with self.assertRaises(ValueError):self.tick(config('auto-book'))
 def test_auto_terminal_one_call(self):
  w=config('auto-book');p=Path(self.tmp.name)/'approval.json'
  safety.atomic_private_json(p,{'approved':True,'watch':w,'terms_fingerprints':{C['date']:'terms'}})
  calls=[]
  def book(*args,**kwargs):calls.append(1);return {'outcome':'submitted-or-ambiguous'},2
  probe=lambda c:({'outcome':'dry-run-ready','slot':'18:00','terms_fingerprint':'terms'},0)
  with patch.object(watch,'prepare_candidate',return_value=None):
   r=watch.tick(w,now=NOW,probe=probe,book=book,approval_path=p,jitter=lambda:0)
   self.assertEqual(r['status'],'ambiguous')
   watch.tick(w,now=NOW+timedelta(hours=1),probe=probe,book=book,approval_path=p)
  self.assertEqual(len(calls),1)
 def test_evidence_separate_fresh_scope_bound(self):
  from datetime import timezone
  w=config();c=w['campaigns'][0];now=datetime.now(safety.HELSINKI)
  for name,outcome in [('watch-compatibility','compatibility-ready'),('watch-rehearsal','dry-run-ready')]:
   safety.atomic_private_json(watch.evidence_path(c,name),dict(mode='dry-run',scope_hash=safety.scope_hash(c),watch_hash=safety.scope_hash(w),at=now.isoformat(),outcome=outcome))
  watch.evidence_gate(w,c)
  with self.assertRaises((ValueError,FileNotFoundError)):safety.evidence_gate(c)
  changed=dict(w,min_lead_minutes=120)
  with self.assertRaises(ValueError):watch.evidence_gate(changed,c)
  p=watch.evidence_path(c,'watch-rehearsal');d=json.loads(p.read_text());d['at']=(now-timedelta(minutes=6)).isoformat();safety.atomic_private_json(p,d)
  with self.assertRaises(ValueError):watch.evidence_gate(w,c)
 def test_prepare_crash_invalidates(self):
  w=config();c=w['campaigns'][0]
  safety.atomic_private_json(watch.evidence_path(c,'watch-compatibility'),{'outcome':'compatibility-ready'})
  with patch('runner.run',side_effect=RuntimeError('synthetic')):
   with self.assertRaises(RuntimeError):watch.prepare_candidate(w,c,lambda c:None)
  self.assertEqual(json.loads(watch.evidence_path(c,'watch-compatibility').read_text())['outcome'],'blocked')
 def test_restart_attempt_and_crash_stop(self):
  w=config()
  safety.atomic_private_json(watch.STATE/'attempts'/(C['campaign_id']+'.json'),{'stage':'submitted-or-ambiguous'})
  self.assertEqual(self.tick(w)['status'],'ambiguous')
 def test_deadline_and_date_rank_validation(self):
  for key,val in [('poll_seconds',1),('min_lead_minutes',0),('deadline',NOW.isoformat())]:
   with self.assertRaises(ValueError):watch.validate(dict(config(),**{key:val}))
 def test_confirmed_and_exception_terminal(self):
  for outcome in ['confirmed','exception']:
   w=config('auto-book');w['watch_id']='watch-'+outcome
   p=Path(self.tmp.name)/(outcome+'.json')
   safety.atomic_private_json(p,{'approved':True,'watch':w,'terms_fingerprints':{C['date']:'terms'}})
   def book(*a,**kw):
    if outcome=='exception':raise RuntimeError('synthetic')
    return {'outcome':'confirmed'},0
   with patch.object(watch,'prepare_candidate',return_value=None):
    r=watch.tick(w,now=NOW,probe=lambda c:({'outcome':'dry-run-ready','slot':'18:00','terms_fingerprint':'terms'},0),book=book,approval_path=p)
   self.assertEqual(r['status'],'confirmed' if outcome=='confirmed' else 'ambiguous')
 def test_one_watch_and_external_state(self):
  w=config();self.tick(w)
  with self.assertRaises(ValueError):self.tick(dict(w,watch_id='second-watch'))
  with self.assertRaises(ValueError):watch.external_path(Path(__file__).resolve().parents[1]/'runtime-state')
 def test_day_order_and_lead_cutoff(self):
  w=config();first=w['campaigns'][0];second=dict(first,date='2026-11-26')
  w['campaigns']=[first,second];calls=[]
  def probe(c):calls.append(c['date']);return {'outcome':'dry-run-ready','slot':'18:00'},0
  r=watch.tick(w,now=NOW,probe=probe,jitter=lambda:0)
  self.assertEqual(calls,[first['date']]);self.assertEqual(r['events'][0]['date'],first['date'])
  near=safety.aware(first['date']+'T17:01:00+02:00')
  self.assertEqual(watch.eligible(first,w,near),['19:00'])
 def test_delivery_contract(self):
  from watch_delivery import deliver
  class Host:
   def __init__(self):self.sent={}
   def capabilities(self):return {'private_delivery':True,'durable_idempotency':True}
   def verify_target(self,target):return target=='fictional-private-target'
   def send_once(self,target,event,idempotency_key):self.sent[idempotency_key]=event;return 'synthetic-receipt'
   def read(self,receipt):return dict(receipt=receipt,target='fictional-private-target',event_id='synthetic-key',status='delivered')
  event=dict(kind='availability',date=C['date'],slot='18:00',party=4,event_id='synthetic-key');host=Host()
  with self.assertRaises(PermissionError):deliver(host,'fictional-private-target',event)
  for _ in range(2):self.assertEqual(deliver(host,'fictional-private-target',event,approved=True)['status'],'delivered')
  self.assertEqual(len(host.sent),1)
  with self.assertRaises(ValueError):deliver(host,'wrong',event,approved=True)
  with patch.object(host,'read',return_value={}):
   with self.assertRaises(RuntimeError):deliver(host,'fictional-private-target',event,approved=True)
 def test_no_scope_leak_and_fatal_stop(self):
  w=config();w['campaigns'][0]['note']='FICTIONAL private diet text'
  r=self.tick(w,result=({'outcome':'fatal-before-write','reason':'financial_guarantee'},11))
  self.assertEqual(r['status'],'blocked');self.assertNotIn(w['campaigns'][0]['note'],watch.path(w).read_text())
if __name__=='__main__':unittest.main()
