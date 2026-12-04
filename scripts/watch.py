"""Bounded availability watch. No scheduler or message transport is installed.
Events are at-most-once stdout handoffs, not proof of notification delivery.
"""
import argparse,json,random,time,fcntl,os
from pathlib import Path
from datetime import datetime,timedelta
from contextlib import contextmanager
from safety import STATE,HELSINKI,aware,validate_config,scope_hash,private_file,atomic_private_json,_parent
TERMINAL={'expired','stopped','confirmed','ambiguous','booking-started','lead-time-ended','blocked'}
def validate(w):
 if set(w)!={'watch_id','mode','campaigns','starts_at','deadline','min_lead_minutes','poll_seconds'}:raise ValueError('watch_keys')
 import re
 if not re.fullmatch(r'[A-Za-z0-9_-]{6,80}',w['watch_id']):raise ValueError('watch_id')
 if w['mode'] not in ('notify-only','auto-book'):raise ValueError('watch_mode')
 if type(w['poll_seconds']) is not int or not 600<=w['poll_seconds']<=900:raise ValueError('poll_600_to_900_seconds')
 if type(w['min_lead_minutes']) is not int or w['min_lead_minutes']<1:raise ValueError('min_lead_required')
 if aware(w['deadline'])<=aware(w['starts_at']):raise ValueError('watch_bounds')
 if not isinstance(w['campaigns'],list) or not 1<=len(w['campaigns'])<=7:raise ValueError('one_to_seven_dates')
 for c in w['campaigns']:
  validate_config(c)
  if aware(w['starts_at'])<aware(c['release_at']):raise ValueError('watch_only_after_release')
  if c['campaign_id']!=w['campaigns'][0]['campaign_id'] or c['party']!=w['campaigns'][0]['party'] or c['note']!=w['campaigns'][0]['note']:raise ValueError('one_booking_mandate')
  if not any(aware(x['start'])<=aware(w['starts_at']) and aware(x['end'])>=aware(w['deadline']) for x in c['windows']):raise ValueError('campaign_window_must_cover_watch')
 if len({c['date'] for c in w['campaigns']})!=len(w['campaigns']):raise ValueError('duplicate_date')
 return w
def external_path(value):
 if Path(value).resolve().is_relative_to(Path(__file__).resolve().parents[1]):raise ValueError('private_runtime_must_be_outside_package')
def path(w):return STATE/'watches'/(w['watch_id']+'.json')
@contextmanager
def lock(w):
 external_path(STATE)
 p=STATE/'watches'/'watch.lock';_parent(p)
 fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
 finally:os.close(fd)
def load(w):
 p=path(w)
 if not p.exists():return {'scope_hash':scope_hash(w),'status':'watching','seen':[],'failures':0,'deadline':w['deadline']}
 private_file(p);s=json.loads(p.read_text())
 if s['scope_hash']!=scope_hash(w):raise ValueError('watch_id_scope_changed')
 return s
def authorize(w,p,c,terms,now=None):
 validate(w)
 if not p:raise ValueError('watch_approval_required')
 external_path(p);private_file(p);a=json.loads(Path(p).read_text());now=now or datetime.now(HELSINKI)
 if a.get('approved') is not True or scope_hash(a.get('watch'))!=scope_hash(w) or w['mode']!='auto-book' or c not in w['campaigns']:raise ValueError('watch_approval_scope')
 if not aware(w['starts_at'])<=now<=aware(w['deadline']):raise ValueError('watch_approval_expired')
 if a.get('terms_fingerprints',{}).get(c['date'])!=terms or not terms:raise ValueError('watch_terms_changed')
 return a
def eligible(c,w,now):
 return [s for s in c['slot_preferences'] if datetime.fromisoformat(c['date']+'T'+s).replace(tzinfo=HELSINKI) >= now+timedelta(minutes=w['min_lead_minutes'])]
def evidence_path(c,name):return STATE/c['campaign_id']/c['date']/(name+'.json')
def prepare_candidate(w,c,probe):
 # A new failure always supersedes any older evidence, including startup errors.
 info={'mode':'dry-run','scope_hash':scope_hash(c),'watch_hash':scope_hash(w),'at':datetime.now(HELSINKI).isoformat(),'outcome':'blocked'}
 atomic_private_json(evidence_path(c,'watch-compatibility'),info)
 from runner import run
 checks=[]
 for status in ('reserved','pending','canceled'):
  r,code=run(c,'mock',mock_status=status)
  checks.append(r.get('outcome')==('mock-confirmed' if status=='reserved' else 'submitted-or-ambiguous'))
 live,code=probe(c)
 if code!=0 or live.get('outcome')!='dry-run-ready' or not all(checks):raise ValueError('watch_compatibility_failed')
 info.update(outcome='compatibility-ready',terms_fingerprint=live.get('terms_fingerprint'),at=datetime.now(HELSINKI).isoformat())
 atomic_private_json(evidence_path(c,'watch-compatibility'),info)
 # Distinct fresh writes-blocked rehearsal, not the mock or compatibility run.
 rehearsal={**info,'outcome':'blocked'}
 atomic_private_json(evidence_path(c,'watch-rehearsal'),rehearsal)
 live,code=probe(c)
 rehearsal.update(live,at=datetime.now(HELSINKI).isoformat())
 atomic_private_json(evidence_path(c,'watch-rehearsal'),rehearsal)
 if code!=0 or live.get('outcome')!='dry-run-ready':raise ValueError('watch_rehearsal_failed')
def evidence_gate(w,c):
 now=datetime.now(HELSINKI)
 for name,outcome in [('watch-compatibility','compatibility-ready'),('watch-rehearsal','dry-run-ready')]:
  p=evidence_path(c,name);private_file(p);d=json.loads(p.read_text());t=aware(d['at'])
  if d.get('watch_hash')!=scope_hash(w) or d.get('scope_hash')!=scope_hash(c) or d.get('mode')!='dry-run' or d.get('outcome')!=outcome or not timedelta(0)<=now-t<=timedelta(minutes=5):raise ValueError('fresh_watch_evidence_required')
def stop(w):
 validate(w)
 with lock(w):
  s=load(w);s['status']='stopped';atomic_private_json(path(w),s)
def tick(w,*,approval_path=None,contact_path=None,now=None,probe=None,book=None,jitter=None):
 validate(w);now=now or datetime.now(HELSINKI)
 for value in (approval_path,contact_path):
  if value is not None:external_path(value)
 if probe is None or book is None:
  from runner import run
  probe=probe or (lambda c:run(c,'dry-run',watch_context=w));book=book or run
 jitter=jitter or (lambda:random.uniform(0,60))
 with lock(w):
  s=load(w);events=[]
  def save():atomic_private_json(path(w),s);return {**s,'events':events}
  if s['status'] in TERMINAL:return save()
  attempt=STATE/'attempts'/(w['campaigns'][0]['campaign_id']+'.json')
  if attempt.exists():
   private_file(attempt);a=json.loads(attempt.read_text())
   s['status']='confirmed' if a.get('stage')=='confirmed' else 'ambiguous';return save()
  if now>=aware(w['deadline']):s['status']='expired';return save()
  if now<aware(w['starts_at']) or (s.get('next_poll') and now<aware(s['next_poll'])):return save()
  if not any(eligible(c,w,now) for c in w['campaigns']):s['status']='lead-time-ended';return save()
  if w['mode']=='auto-book':
   if not approval_path:raise ValueError('watch_approval_required')
   # Validate exact approval before even reading provider inventory.
   private_file(approval_path);a=json.loads(Path(approval_path).read_text())
   if a.get('approved') is not True or scope_hash(a.get('watch'))!=scope_hash(w):raise ValueError('watch_approval_scope')
  for other in (STATE/'watches').glob('*.json'):
   if other==path(w):continue
   private_file(other);prior=json.loads(other.read_text())
   if prior.get('status')=='watching' and aware(prior['deadline'])>now:raise ValueError('only_one_active_watch')
  # Persist a conservative crash/restart cooldown BEFORE the first provider read.
  s['next_poll']=(now+timedelta(seconds=w['poll_seconds']*2**min(s['failures']+1,6))).isoformat();save()
  failed=False;retry_after=0
  for c in w['campaigns']:
   allowed=eligible(c,w,now)
   if not allowed:continue
   try:r,code=probe(c)
   except Exception:r,code={'outcome':'fatal-before-write'},11
   if code==10 and r.get('reason') in (None,'no_authorized_slot'):continue
   if code!=0 or r.get('outcome')!='dry-run-ready':
    reason=r.get('reason')
    if reason and reason not in ('TimeoutError','Error','provider_http_429') and not reason.startswith('provider_http_5'):
     s['status']='blocked';return save()
    failed=True;retry_after=max(retry_after,r.get('retry_after_seconds',0));break
   slot=r.get('slot')
   if slot not in allowed:continue
   key=c['date']+'T'+slot
   if w['mode']=='notify-only':
    if key not in s['seen']:
     s['seen'].append(key);events.append({'kind':'availability','date':c['date'],'slot':slot,'party':c['party'],'event_id':scope_hash({'watch':scope_hash(w),'slot':key})})
    break
   try:
    authorize(w,approval_path,c,r.get('terms_fingerprint'),now)
    prepare_candidate(w,c,probe)
   except Exception:s['status']='blocked';return save()
   # Crash-safe terminal marker before calling the existing one-write runner.
   s['status']='booking-started';save()
   try:
    r,code=book(c,'commit',approval_path,contact_path,watch_context=w)
    s['booking_result']={k:v for k,v in r.items() if k in {'outcome','reason','booking_id','slot','local_datetime','timezone','provider_status','note_delivery','warning'}}
    s['status']='confirmed' if r.get('outcome')=='confirmed' else 'ambiguous'
   except Exception as e:s['status']='ambiguous';s['booking_result']={'outcome':'submitted-or-ambiguous','reason':type(e).__name__}
   return save()
  s['failures']=s['failures']+1 if failed else 0
  delay=min(max(w['poll_seconds']*2**min(s['failures'],6),retry_after)+jitter(),max(0,(aware(w['deadline'])-now).total_seconds()))
  s['next_poll']=(now+timedelta(seconds=delay)).isoformat()
  return save()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['tick','run','stop','validate']);p.add_argument('--config',required=True);p.add_argument('--approval-file');p.add_argument('--contact-file');a=p.parse_args()
 external_path(a.config);private_file(a.config);w=validate(json.loads(Path(a.config).read_text()))
 if a.action=='validate':print(json.dumps({'outcome':'valid','scope_hash':scope_hash(w)}));return
 if a.action=='stop':stop(w);print(json.dumps({'status':'stopped'}));return
 while True:
  r=tick(w,approval_path=a.approval_file,contact_path=a.contact_file);print(json.dumps(r),flush=True)
  if a.action=='tick' or r['status'] in TERMINAL:return
  now=datetime.now(HELSINKI);wake=min(aware(r.get('next_poll',w['starts_at'])),aware(w['deadline']))
  # Short sleeps observe manual stop without issuing provider requests.
  while datetime.now(HELSINKI)<wake:
   time.sleep(min(5,max(0,(wake-datetime.now(HELSINKI)).total_seconds())))
   if load(w)['status'] in TERMINAL:return
if __name__=='__main__':main()
