"""Live loopback contract tests; no TestClient/httpx or external service."""
from datetime import datetime,timezone
from pathlib import Path
import json
import sys
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
BASE=sys.argv[1] if len(sys.argv)>1 and sys.argv[1].startswith('http') else 'http://127.0.0.1:8187'
if len(sys.argv)>1 and sys.argv[1].startswith('http'):sys.argv.pop(1)

class Contracts(unittest.TestCase):
    def api(self,method,path,body=None,token=None,status=200):
        headers={'Content-Type':'application/json'}
        if token:headers['X-Session-Token']=token
        request=Request(BASE+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
        try:
            with urlopen(request,timeout=10) as response:code,value=response.status,json.load(response)
        except HTTPError as response:code,value=response.code,json.load(response)
        self.assertEqual(code,status,value)
        if code>=400:self.assertEqual(set(value),{'code','message'})
        return value
    def create(self):
        value=self.api('POST','/api/v1/agent/sessions',dict(accepted=True,consent_version='demo-privacy-1.0',consent_at=datetime.now(timezone.utc).isoformat(),source_channel='contract_test'),status=201)
        self.addCleanup(lambda:self.api('DELETE','/api/v1/sessions/'+value['session_id'],token=value['session_token']))
        return value
    def populate(self,s):
        for index,text in enumerate(['2000-06','合成街道','全职','有电动车','一周内','没有经验','暂无健康证']):
            result=self.api('POST','/api/v1/agent/sessions/'+s['session_id']+'/messages',dict(text=text,client_message_id='field-'+str(index)),s['session_token'])
            self.assertEqual(result['progress']['done'],index+1)
        self.assertEqual(result['actions'],['show_stations'])
    def test_consent_gate_schema_and_token(self):
        body=dict(accepted=False,consent_version='demo-privacy-1.0',consent_at=datetime.now(timezone.utc).isoformat())
        self.api('POST','/api/v1/agent/sessions',body,status=400)
        body.update(accepted=True,consent_version='old');self.api('POST','/api/v1/agent/sessions',body,status=409)
        body.update(consent_version='demo-privacy-1.0',consent_at='2000-01-01');self.api('POST','/api/v1/agent/sessions',body,status=400)
        self.api('POST','/api/v1/agent/sessions',{},status=422)
        s=self.create();self.api('GET','/api/v1/agent/sessions/'+s['session_id'],status=401)
        current=self.api('GET','/api/v1/agent/sessions/'+s['session_id'],token=s['session_token'])
        c=current['candidate'];self.assertEqual(c['source_channel'],'contract_test');self.assertEqual(c['consent_version'],'demo-privacy-1.0')
        self.assertIsNotNone(c['consent_at']);self.assertIsNotNone(c['retention_until']);self.assertTrue(c['phone_token'].startswith('demo-phone-'))
    def test_seven_fields_policy_and_idempotency(self):
        s=self.create();self.populate(s);path='/api/v1/agent/sessions/'+s['session_id']+'/messages'
        duplicate=self.api('POST',path,dict(text='2000-06',client_message_id='field-0'),s['session_token']);self.assertEqual(duplicate['progress']['done'],1)
        self.api('POST',path,dict(text='1990-01',client_message_id='field-0'),s['session_token'],status=409)
        policy=self.api('POST',path,dict(text='了解政策'),s['session_token']);card=policy['cards'][0]
        self.assertIn('source',card);self.assertIn('disclaimer',card);self.assertTrue(card['source']['id'].startswith('DEMO-'))
        profile=self.api('GET','/api/v1/sessions/'+s['session_id']+'/profile',token=s['session_token'])
        self.assertEqual(profile['job_type'],'fulltime');self.assertEqual(profile['health_cert'],'none')
    def test_booking_reschedule_cancel_and_isolation(self):
        s=self.create();other=self.create();self.populate(s)
        self.api('GET','/api/v1/stations?session_id='+s['session_id'],token=other['session_token'],status=401)
        stations=self.api('GET','/api/v1/stations?session_id='+s['session_id'],token=s['session_token'])['items']
        station=stations[0];body=dict(station_id=station['id'],slot_start=station['slots'][0],request_id='create-one')
        path='/api/v1/sessions/'+s['session_id']+'/bookings'
        booking=self.api('POST',path,body,s['session_token'],201)
        again=self.api('POST',path,body,s['session_token'],201);self.assertEqual(booking['id'],again['id'])
        body.update(slot_start=station['slots'][1],request_id='reschedule-one')
        changed=self.api('PATCH',path+'/'+booking['id'],body,s['session_token']);self.assertNotEqual(booking['id'],changed['id'])
        self.assertEqual(changed['slot_start'],station['slots'][1])
        cancelled=self.api('DELETE',path+'/'+changed['id'],token=s['session_token']);self.assertEqual(cancelled['status'],'cancelled')
    def test_self_service_correction_export_and_deletion(self):
        s=self.create();self.populate(s);path='/api/v1/sessions/'+s['session_id']
        corrected=self.api('PATCH',path+'/profile',dict(area_text='合成更正街道'),s['session_token']);self.assertEqual(corrected['area_text'],'合成更正街道')
        value=self.api('GET',path+'/export',token=s['session_token']);self.assertTrue(value['synthetic_only']);self.assertNotIn('session_token',value)
        self.api('PATCH',path+'/profile',dict(area_text='13812345678'),s['session_token'],400)
        self.api('POST','/api/v1/vault/detokenize',dict(token='demo',reason='无权限'),status=403)
        self.api('GET','/api/v1/sessions/not-found/profile',token=s['session_token'],status=401)
    def test_minor_stops_and_no_model(self):
        s=self.create();path='/api/v1/agent/sessions/'+s['session_id']+'/messages'
        value=self.api('POST',path,dict(text='2020-01'),s['session_token']);self.assertEqual(value['actions'],['end_minor'])
        self.api('POST',path,dict(text='继续'),s['session_token'],409)
        self.api('GET','/api/v1/stations?session_id='+s['session_id'],token=s['session_token'],status=409)
        self.assertEqual(self.api('GET','/api/v1/health')['model_requests'],0)
    def test_openapi_paths_and_fixed_contract(self):
        value=self.api('GET','/openapi.json');paths=value['paths']
        for path in ['/api/v1/agent/sessions','/api/v1/agent/sessions/{id}/messages','/api/v1/vault/tokenize','/api/v1/vault/detokenize']:
            self.assertIn(path,paths)
        message=value['components']['schemas']['Message'];self.assertIn('text',message['properties'])
        ROOT.joinpath('openapi.json').write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf8')
    def test_self_service_prefill_later_field_resumes_first_missing(self):
        s=self.create();token=s['session_token'];path='/api/v1/agent/sessions/'+s['session_id']
        self.api('PATCH','/api/v1/sessions/'+s['session_id']+'/profile',dict(job_type='fulltime'),token)
        current=self.api('GET',path,token=token)
        self.assertEqual(current['progress'],dict(done=1,total=7,fields=['job_type']))
        self.assertIn('出生年月',current['next_prompt'])
        steps=[]
        for answer,field,next_field in [('2000-06','birth_ym','area_text'),('合成回归街道','area_text','has_ebike'),('有电动车','has_ebike','start_text'),('一周内','start_text','experience_text'),('没有经验','experience_text','health_cert'),('暂无健康证','health_cert',None)]:
            reply=self.api('POST',path+'/messages',dict(text=answer,client_message_id='e05-'+field),token)
            state=self.api('GET',path,token=token)
            self.assertEqual(state['candidate']['job_type'],'fulltime')
            self.assertEqual(next((key for key in ['birth_ym','area_text','job_type','has_ebike','start_text','experience_text','health_cert'] if state['candidate'][key] is None),None),next_field)
            if next_field=='area_text':self.assertIn('街道',reply['reply']);self.assertIn('合成青禾街道',reply['quick_replies'])
            if next_field=='has_ebike':self.assertIn('电动车',reply['reply']);self.assertEqual(reply['quick_replies'],['有电动车','没有电动车'])
            steps.append(dict(answered_field=field,done=state['progress']['done'],next_field=next_field))
        self.assertEqual(state['candidate']['birth_ym'],'2000-06');self.assertEqual(state['candidate']['area_text'],'合成回归街道')
        self.assertEqual(state['progress']['done'],7);self.assertIn('show_stations',reply['actions'])
        ROOT.joinpath('evidence/e05-api.json').write_text(json.dumps(dict(status='passed',scope='E05 only',prefilled='job_type',steps=steps,complete=True,synthetic_only=True),ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':unittest.main()
