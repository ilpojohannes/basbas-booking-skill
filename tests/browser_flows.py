"""Public UI assets; every provider request intercepted locally, no contact files."""
import unittest,sys,json,os,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import runner
C=json.loads((Path(__file__).resolve().parents[1]/'templates/campaign.example.json').read_text())
class BrowserTests(unittest.TestCase):
 def test_flows(self):
  cases=[('success','reserved',None,'mock-confirmed','18:00'),('fallback','reserved',['19:00','17:00'],'mock-confirmed','19:00'),('pending','pending',None,'submitted-or-ambiguous',None),('canceled','canceled',None,'submitted-or-ambiguous',None),('empty','reserved',[],'retryable-before-write',None)]
  with tempfile.TemporaryDirectory() as t:
   runner.STATE=Path(t)
   for label,status,slots,outcome,selected in cases:
    with self.subTest(label=label):
     result,code=runner.run(dict(C,campaign_id='mock-'+label),'mock',mock_status=status,mock_slots=slots)
     self.assertEqual(result['outcome'],outcome,result)
     if selected:self.assertEqual(result['slot'],selected)
     if outcome=='submitted-or-ambiguous':self.assertNotEqual(code,0)
   for party in [1,6]:
    with self.subTest(party=party):
     result,code=runner.run(dict(C,campaign_id='mock-party-'+str(party),party=party),'mock')
     self.assertEqual(result['outcome'],'mock-confirmed',result)
   with self.subTest(note='supported'):
    result,code=runner.run(dict(C,campaign_id='mock-note',note='TEST ONLY: vegetarian'),'mock')
    self.assertEqual(result['outcome'],'mock-confirmed',result)
    self.assertEqual(result['note_delivery'],'verified-mock-readback')
 def test_note_network_guards(self):
  from unittest.mock import patch
  from playwright.sync_api import Route,Request
  original_fulfill=Route.fulfill
  original_payload=Request.post_data_json.fget
  original_prepare=runner.prepare_details
  note='FICTIONAL dietary requirement\nPreserve exactly.'
  for branch in ['exact','empty','normalized','premature','outbound-omitted','outbound-wrong','readback-omitted','readback-wrong']:
   with self.subTest(branch=branch),tempfile.TemporaryDirectory() as t:
    runner.STATE=Path(t)
    accepted=[]
    def payload(req):
     data=original_payload(req)
     if req.method=='POST' and '/book?' in req.url:
      if branch=='outbound-omitted':data['customer'].pop('note',None)
      if branch=='outbound-wrong':data['customer']['note']='NOT APPROVED'
     return data
    def fulfill(route,*args,**kwargs):
     if route.request.method=='POST':accepted.append(original_payload(route.request))
     data=kwargs.get('json')
     if isinstance(data,dict) and 'customer' in data and data.get('id','').startswith('bkg_'):
      if branch=='readback-omitted':data['customer'].pop('note',None)
      if branch=='readback-wrong':data['customer']['note']='NOT APPROVED'
     return original_fulfill(route,*args,**kwargs)
    def prepare(page,contact,note,arm):
     if branch=='premature':
      # Dangerous provider behavior: submit as soon as final contact is typed,
      # even with terms off and before the newly revealed note can be filled.
      page.locator('#phone').evaluate("el=>el.addEventListener('input',()=>fetch('https://api.tableonline.com/restaurant/res_0VWSAUspRta7lU/book?lang=en',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).catch(()=>{}),{once:true})")
     return original_prepare(page,contact,note,arm)
    with patch.object(Route,'fulfill',fulfill),patch.object(Request,'post_data_json',property(payload)),patch.object(runner,'prepare_details',prepare):
     result,code=runner.run(dict(C,campaign_id='mock-note-guards',note='' if branch=='empty' else (' '+note+' ' if branch=='normalized' else note)),'mock')
    if branch in ['exact','empty']:
     self.assertEqual(result['outcome'],'mock-confirmed',result)
     self.assertEqual(code,0)
     self.assertEqual(len(accepted),1)
     self.assertEqual(accepted[0]['customer'].get('note',''),'' if branch=='empty' else note)
    elif branch.startswith('readback'):
     self.assertEqual(result['outcome'],'submitted-or-ambiguous',result)
     self.assertEqual(len(accepted),1)
     self.assertEqual(result['note_delivery'],'unverified')
     self.assertTrue(result['reason'].startswith('readback_note_'),result)
    else:
     self.assertEqual(result['outcome'],'fatal-before-write',result)
     self.assertEqual(accepted,[])
     self.assertGreater(result['blocked_requests'],0)
     if branch=='premature':self.assertEqual(result['reason'],'premature_write_blocked')
     if branch=='normalized':self.assertEqual(result['reason'],'write_note_mismatch')
    # Reports/diagnostics never include the user's exact dietary text.
    for file in Path(t).rglob('*.json'):
     self.assertNotIn(note,json.dumps(json.loads(file.read_text()),ensure_ascii=False))
 def test_watch_browser_poll_and_booking(self):
  import watch,safety
  from datetime import datetime,timedelta
  from unittest.mock import patch
  from playwright.sync_api import Route
  now=safety.aware('2026-11-01T12:00:00+02:00')
  c=dict(C,windows=[{'start':now.isoformat(),'end':(now+timedelta(days=1)).isoformat()}])
  w=dict(watch_id='browser-watch',mode='notify-only',campaigns=[c],starts_at=now.isoformat(),deadline=(now+timedelta(days=1)).isoformat(),min_lead_minutes=60,poll_seconds=600)
  with tempfile.TemporaryDirectory() as t,patch.object(watch,'STATE',Path(t)),patch.object(runner,'STATE',Path(t)):
   posts=[];original=Route.fulfill
   def fulfill(route,*args,**kwargs):
    if route.request.method=='POST':posts.append(route.request.url)
    return original(route,*args,**kwargs)
   def probe(c):return runner.run(c,'mock',mock_readonly=True)
   with patch.object(Route,'fulfill',fulfill):
    r=watch.tick(w,now=now,probe=probe);self.assertEqual(len(r['events']),1)
    r=watch.tick(w,now=now+timedelta(minutes=11),probe=probe);self.assertEqual(r['events'],[])
    r=watch.tick(w,now=now+timedelta(minutes=22),probe=lambda c:runner.run(c,'mock',mock_readonly=True,mock_slots=[]));self.assertEqual(r['events'],[])
    self.assertEqual(posts,[])
    watch.stop(w)
    # Automatic state-machine handoff uses synthetic booking responses only.
    w=dict(w,watch_id='browser-auto',mode='auto-book');ap=Path(t)/'approval.json'
    module=json.loads((Path(__file__).resolve().parents[1]/'references/module.fixture.json').read_text())
    safety.atomic_private_json(ap,dict(approved=True,watch=w,terms_fingerprints={c['date']:runner.fingerprint(module)}))
    def book(c,*args,**kwargs):
     info,code=runner.run(c,'mock',mock_status='pending');return info,code
    r=watch.tick(w,now=now,probe=probe,book=book,approval_path=ap)
    self.assertEqual(r['status'],'ambiguous',r);self.assertEqual(len(posts),4) # three compatibility mocks + single pending attempt
    watch.tick(w,now=now+timedelta(hours=1),probe=probe,book=book,approval_path=ap)
    self.assertEqual(len(posts),4)
 def test_watch_browser_backend_backoff(self):
  from unittest.mock import patch
  from playwright.sync_api import Route
  original=Route.fulfill;posts=[]
  def fulfill(route,*args,**kwargs):
   if route.request.method=='POST':posts.append(route.request.url)
   if route.request.url.split('?')[0]==runner.API+runner.REST+'/availability':
    return original(route,status=429,json={'synthetic':'rate limit'},headers={'Retry-After':'4500'})
   return original(route,*args,**kwargs)
  with tempfile.TemporaryDirectory() as t,patch.object(runner,'STATE',Path(t)),patch.object(Route,'fulfill',fulfill):
   r,code=runner.run(C,'mock',mock_readonly=True)
   self.assertNotEqual(code,0);self.assertEqual(r['reason'],'provider_http_429',r)
   self.assertGreaterEqual(r['retry_after_seconds'],4500);self.assertEqual(posts,[])
 def test_watch_full_commit_intercepted(self):
  # Exercise the REAL commit gate and atomic attempt files, but intercept every
  # provider request locally. Only public UI assets can reach the network.
  import watch,safety
  from datetime import datetime,timedelta,timezone
  from urllib.parse import urlsplit,parse_qs
  from unittest.mock import patch
  from playwright.sync_api import Route
  original=Route.continue_
  for status in ['reserved','pending']:
   with self.subTest(status=status),tempfile.TemporaryDirectory() as t,patch.object(watch,'STATE',Path(t)),patch.object(runner,'STATE',Path(t)),patch.object(safety,'STATE',Path(t)):
    now=datetime.now(safety.HELSINKI);day=(now+timedelta(days=2)).date().isoformat()
    start=(now-timedelta(hours=1)).isoformat();end=(now+timedelta(hours=1)).isoformat()
    c=dict(C,campaign_id='commit-mock-'+status,date=day,release_at=(now-timedelta(days=1)).isoformat(),windows=[{'start':start,'end':end}])
    w=dict(watch_id='commit-watch',mode='auto-book',campaigns=[c],starts_at=start,deadline=end,min_lead_minutes=60,poll_seconds=600)
    fixture=json.loads((Path(__file__).resolve().parents[1]/'references/module.fixture.json').read_text());fixture['last_bookable_date']=day
    ap=Path(t)/'approval.json';cp=Path(t)/'contact.json'
    safety.atomic_private_json(ap,dict(approved=True,watch=w,terms_fingerprints={day:runner.fingerprint(fixture)}))
    safety.atomic_private_json(cp,dict(BASBAS_FIRSTNAME='Synthetic',BASBAS_LASTNAME='Test',BASBAS_EMAIL='synthetic@example.invalid',BASBAS_MOBILE='0400000000'))
    writes=[];bid='bkg_00000000000001'
    def service(route,*args,**kwargs):
     req=route.request;u=urlsplit(req.url)
     if u.netloc!='api.tableonline.com':return original(route,*args,**kwargs)
     headers={'Access-Control-Allow-Origin':'https://book.tableonline.com','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'GET,POST,OPTIONS'}
     if req.method=='OPTIONS':return route.fulfill(status=204,headers=headers)
     if u.path=='/module/'+runner.MID+'/book':data=fixture
     elif u.path==runner.REST:data={'id':runner.RID,'name':'Baskeri & Basso','timezone':'Europe/Helsinki','currency':'EUR'}
     elif u.path==runner.REST+'/availability/calendar':
      q=parse_qs(u.query);d=datetime.fromisoformat(q['start_date'][0]);data=[]
      while d.date().isoformat()<=q['end_date'][0]:
       data.append({'date':d.date().isoformat(),'persons':{'4':{'total_slots':1,'available_slots':1,'waitlist':False,'promotions':[]}}});d+=timedelta(days=1)
     elif u.path==runner.REST+'/availability':data=[{'time':day+'T18:00:00','shift':{'name':'Dinner','category':['dinner']},'tables':[{'area':{'id':'ara_00000000000001','name':'Bistro'},'duration':'02:30:00','priority':1,'table_ids':['tbl_00000000000001'],'promotions':[],'service_id':'svc_00000000000001','waitlist_only':False}]}]
     elif u.path in (runner.REST+'/book/items',runner.REST+'/book/promotions'):data={'items':[],'promotions':[],'booking_context':{}}
     elif req.method=='POST' and u.path==runner.REST+'/book':
      writes.append(req.post_data_json);data={'id':bid,'status':status,'booking_token':'synthetic-token'}
     elif u.path==runner.REST+'/book/'+bid:
      begin=datetime.fromisoformat(day+'T18:00').replace(tzinfo=safety.HELSINKI)
      data={'id':bid,'restaurant_id':runner.RID,'module_id':runner.MID,'date':day,'persons':4,'status':status,'time':[(begin+timedelta(minutes=n)).astimezone(timezone.utc).isoformat() for n in (0,165)],'customer':writes[0]['customer'],'guarantee':None,'state':{'current':status,'ttl':None,'missing_criteria':{'fields':[],'promotions':[]}},'payment':{'charges':0,'total':0,'balance':0}}
     elif u.path.startswith(runner.REST+'/book/'+bid+'/'):data={'items':[],'selected_items':[],'promotions':[],'carts':[]}
     else:raise AssertionError('unhandled synthetic provider request')
     return route.fulfill(json=data,headers=headers)
    with patch.object(Route,'continue_',service):
     r=watch.tick(w,approval_path=ap,contact_path=cp)
     self.assertEqual(r['status'],'confirmed' if status=='reserved' else 'ambiguous',r)
     self.assertEqual(len(writes),1)
     self.assertEqual(json.loads((Path(t)/'attempts'/(c['campaign_id']+'.json')).read_text())['stage'],'confirmed' if status=='reserved' else 'submitted-or-ambiguous')
     watch.tick(w,approval_path=ap,contact_path=cp)
     self.assertEqual(len(writes),1)
if __name__=='__main__':unittest.main()
