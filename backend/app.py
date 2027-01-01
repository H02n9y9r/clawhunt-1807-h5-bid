"""Synthetic recruiting mock. No model, telephony or webhook network calls."""
from contextlib import contextmanager
from datetime import datetime,timedelta,timezone
from pathlib import Path
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
from uuid import uuid4
from urllib.parse import urlparse

from fastapi import FastAPI,Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from pydantic import BaseModel,ConfigDict,Field

ROOT=Path(__file__).resolve().parents[1]
CONSENT_VERSION='demo-privacy-1.0'
FIELDS=['birth_ym','area_text','job_type','has_ebike','start_text','experience_text','health_cert']
PROMPTS=['你的出生年月是？只需年月，不收身份证。','你希望在哪条街道附近工作？不需要门牌号。','你想做全职、兼职，还是先了解？','你有可用的电动车吗？','你计划什么时候开始？','你有配送经验吗？简单说说即可。','你目前的健康证状态是？']
OPTIONS=[['2000-06','1995-03'],['合成青禾街道','合成云杉街道'],['全职','兼职','先了解'],['有电动车','没有电动车'],['一周内','两周内','时间待定'],['没有经验','有一年经验'],['暂无健康证','已有健康证','正在办理','尚不清楚']]
STATIONS=[dict(id='demo-station-qh',name='青禾示范站',lat=0.012,lng=0.025,open_quota=12,distance_km=1.2,address='合成青禾街道示范路（演示地点）',phone='00000000000'),dict(id='demo-station-ys',name='云杉示范站',lat=0.018,lng=0.031,open_quota=8,distance_km=2.6,address='合成云杉街道示范路（演示地点）',phone='00000000000')]
app=FastAPI(title='青禾 H5 · Synthetic Recruiting Mock',version='1.0.0',description='共用接口契约 v1 合成数据联调；无外部模型、招聘或电话服务。')
LOCK=threading.RLock()
app.add_middleware(GZipMiddleware,minimum_size=500)
def stamp(): return datetime.now(timezone.utc).isoformat()
def pack(value): return json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True)

class ApiError(Exception):
    def __init__(self,code,message,status=400): self.code,self.message,self.status=code,message,status

@app.exception_handler(ApiError)
async def api_error(request,exc): return JSONResponse(status_code=exc.status,content=dict(code=exc.code,message=exc.message))
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc): return JSONResponse(status_code=422,content=dict(code='INVALID_REQUEST',message='输入格式不符合接口契约，请核对后重试。'))
@app.exception_handler(404)
async def missing(request,exc): return JSONResponse(status_code=404,content=dict(code='NOT_FOUND',message='没有这个接口或记录。'))
@app.exception_handler(500)
async def failure(request,exc): return JSONResponse(status_code=500,content=dict(code='SERVICE_ERROR',message='演示服务暂时不可用，请保留会话稍后重试。'))

@contextmanager
def store():
    with LOCK:
        url=os.environ.get('DATABASE_URL','')
        if url:
            import pg8000.dbapi
            parsed=urlparse(url)
            db=pg8000.dbapi.connect(user=parsed.username,password=parsed.password,host=parsed.hostname,port=parsed.port or 5432,database=parsed.path.lstrip('/'))
            cursor=db.cursor();cursor.execute('CREATE TABLE IF NOT EXISTS mock_state (id TEXT PRIMARY KEY,payload TEXT NOT NULL)');db.commit()
            cursor.execute("INSERT INTO mock_state VALUES('all',%s) ON CONFLICT(id) DO NOTHING",(pack(dict(sessions={},vault={},outbox=[])),));db.commit()
            cursor.execute("SELECT payload FROM mock_state WHERE id='all' FOR UPDATE");state=json.loads(cursor.fetchone()[0])
        else:
            filename=Path(os.environ.get('MOCK_DB',str(ROOT/'.data'/'mock.sqlite3')))
            filename.parent.mkdir(parents=True,exist_ok=True)
            db=sqlite3.connect(filename,timeout=10);cursor=db.cursor()
            cursor.execute('CREATE TABLE IF NOT EXISTS mock_state (id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
            cursor.execute("INSERT OR IGNORE INTO mock_state VALUES('all',?)",(pack(dict(sessions={},vault={},outbox=[])),));db.commit()
            cursor.execute('BEGIN IMMEDIATE');cursor.execute("SELECT payload FROM mock_state WHERE id='all'");state=json.loads(cursor.fetchone()[0])
        try:
            expired={s['candidate']['id'] for s in state['sessions'].values() if datetime.fromisoformat(s['candidate']['retention_until'])<=datetime.now(timezone.utc)}
            if expired:
                state['sessions']={key:s for key,s in state['sessions'].items() if s['candidate']['id'] not in expired}
                state['vault']={key:value for key,value in state['vault'].items() if value['owner'] not in expired}
                state['outbox']=[row for row in state['outbox'] if row['body']['candidate_id'] not in expired]
            yield state
            cursor.execute("UPDATE mock_state SET payload="+('%s' if url else '?')+" WHERE id='all'",(pack(state),));db.commit()
        except BaseException: db.rollback();raise
        finally: db.close()

def event(state,kind,candidate_id,**extra):
    body=dict(id=str(uuid4()),type=kind,candidate_id=candidate_id,created_at=stamp(),**extra)
    signature=hmac.new(os.environ.get('WEBHOOK_SECRET','synthetic-demo-key-only').encode(),pack(body).encode(),hashlib.sha256).hexdigest()
    state['outbox'].append(dict(body=body,headers={'X-Signature-SHA256':signature},delivery='disabled_mock_only'))
def session(state,id,token):
    value=state['sessions'].get(id)
    if not value or not token or not secrets.compare_digest(value['session_token'],token): raise ApiError('SESSION_UNAUTHORIZED','会话不存在或令牌无效，请重新同意后开始。',401)
    return value
def progress(candidate):
    fields=[key for key in FIELDS if candidate.get(key) is not None]
    return dict(done=len(fields),total=7,fields=fields)
def first_missing(candidate):
    return next((key for key in FIELDS if candidate.get(key) is None),None)
def next_prompt(candidate):
    key=first_missing(candidate)
    return PROMPTS[FIELDS.index(key)] if key else '报名资料已收齐。先看政策或选择站点。'
def quick_replies(s):
    key=first_missing(s['candidate'])
    return [] if s.get('ended_minor') else (OPTIONS[FIELDS.index(key)] if key else ['了解政策','选择站点'])
def result(s):
    return dict(session_id=s['session_id'],candidate=s['candidate'],progress=progress(s['candidate']),messages=s['messages'],booking=s.get('booking'),ended_minor=s.get('ended_minor',False),next_prompt=next_prompt(s['candidate']))

class Strict(BaseModel): model_config=ConfigDict(extra='forbid')
class Consent(Strict):
    accepted:bool
    consent_version:str
    consent_at:str
    source_channel:str=Field(default='direct',max_length=80,pattern=r'^[a-zA-Z0-9_-]+$')
class Message(Strict):
    text:str=Field(min_length=1,max_length=1000)
    client_message_id:str=Field(default_factory=lambda:str(uuid4()),min_length=1,max_length=80)
class Booking(Strict):
    station_id:str
    slot_start:str
    request_id:str=Field(default_factory=lambda:str(uuid4()),max_length=80)
class Correction(Strict):
    birth_ym:str|None=None
    area_text:str|None=None
    job_type:str|None=None
    has_ebike:bool|None=None
    start_text:str|None=None
    experience_text:str|None=None
    health_cert:str|None=None
class Tokenize(Strict):
    type:str
    value:str=Field(min_length=1,max_length=40)
class Detokenize(Strict):
    token:str
    reason:str=Field(min_length=1,max_length=200)
class SessionCreated(Strict):
    session_id:str
    session_token:str
    consent_version:str
    consent_at:str
class Progress(Strict):
    done:int=Field(ge=0,le=7)
    total:int=7
    fields:list[str]
class MessageReply(Strict):
    reply:str
    quick_replies:list[str]
    progress:Progress
    actions:list[str]
    cards:list[dict]=[]
class Candidate(Strict):
    id:str
    name_token:str
    phone_token:str
    birth_ym:str|None
    area_text:str|None
    job_type:str|None
    has_ebike:bool|None
    start_text:str|None
    experience_text:str|None
    health_cert:str|None
    source_channel:str
    station_id:str|None
    status:str
    consent_version:str
    consent_at:str
    retention_until:str
    created_at:str
    updated_at:str
class SessionState(Strict):
    session_id:str
    candidate:Candidate
    progress:Progress
    messages:list[dict]
    booking:dict|None
    next_prompt:str
    ended_minor:bool=False

@app.get('/api/v1/health')
def health():
    with store(): pass
    cache='not_configured'
    if os.environ.get('REDIS_URL'):
        import redis
        client=redis.Redis.from_url(os.environ['REDIS_URL'],socket_timeout=2)
        cache='ok' if client.ping() else 'unavailable';client.close()
    return dict(status='ok',synthetic_only=True,storage='postgresql' if os.environ.get('DATABASE_URL') else 'sqlite',cache=cache,model_requests=0,webhook_delivery=False)
@app.get('/api/v1/privacy')
def privacy(): return dict(version=CONSENT_VERSION,retention_days=30,synthetic_only=True)
@app.post('/api/v1/agent/sessions',status_code=201,response_model=SessionCreated)
def create_session(data:Consent):
    if not data.accepted: raise ApiError('CONSENT_REQUIRED','请先阅读并勾选同意；也可选择电话咨询。')
    if data.consent_version!=CONSENT_VERSION: raise ApiError('CONSENT_VERSION_CHANGED','告知内容已更新，请重新阅读。',409)
    try:
        when=datetime.fromisoformat(data.consent_at.replace('Z','+00:00'))
        if not when.tzinfo or abs((datetime.now(timezone.utc)-when).total_seconds())>900: raise ValueError()
    except ValueError: raise ApiError('CONSENT_TIME_INVALID','同意时间需为当前15分钟内带时区时间。')
    id,token=str(uuid4()),secrets.token_urlsafe(32);created=stamp()
    candidate=dict(id=str(uuid4()),name_token='demo-name-'+uuid4().hex,phone_token='demo-phone-'+uuid4().hex,**{key:None for key in FIELDS},source_channel=data.source_channel,station_id=None,status='collecting',consent_version=data.consent_version,consent_at=data.consent_at,retention_until=(datetime.now(timezone.utc)+timedelta(days=30)).isoformat(),created_at=created,updated_at=created)
    with store() as state:
        state['sessions'][id]=dict(session_id=id,session_token=token,candidate=candidate,messages=[dict(role='assistant',text='你好，我是青禾 AI 报名助手。这里仅使用合成数据。'+PROMPTS[0])],processed={},booking=None)
        event(state,'candidate.created',candidate['id'])
    return dict(session_id=id,session_token=token,consent_version=data.consent_version,consent_at=data.consent_at)
@app.get('/api/v1/agent/sessions/{id}',response_model=SessionState)
def resume(id:str,x_session_token:str|None=Header(default=None)):
    with store() as state: return result(session(state,id,x_session_token))

def check_field(key,value):
    if key=='birth_ym':
        if not isinstance(value,str) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',value): raise ApiError('INVALID_BIRTH_YM','请输入 YYYY-MM 格式的出生年月。')
        year,month=map(int,value.split('-'));today=datetime.now(timezone.utc);age=today.year-year-(today.month<month)
        if age<18: return 'minor'
        if age>80: raise ApiError('INVALID_BIRTH_YM','请核对出生年月。')
    elif key=='job_type' and value not in {'fulltime','parttime','undecided'}: raise ApiError('INVALID_FIELD','请选择全职、兼职或先了解。')
    elif key=='has_ebike' and type(value) is not bool: raise ApiError('INVALID_FIELD','电动车状态格式错误。')
    elif key=='health_cert' and value not in {'none','holding','processing','unknown'}: raise ApiError('INVALID_FIELD','请选择健康证状态。')
    elif key in {'area_text','start_text','experience_text'} and (not isinstance(value,str) or not 1<=len(value.strip())<=120): raise ApiError('INVALID_FIELD','请使用1到120字的简短说明。')
    if isinstance(value,str) and re.search(r'1[3-9]\d{9}|\d{17}[0-9Xx]|sk-|cph_',value): raise ApiError('PERSONAL_DATA_NOT_ALLOWED','演示不接收真实手机号、证件或密钥，请用合成内容。')
    return 'ok'
def policy_card():
    return dict(type='policy',title='入职准备 · 合成政策示例',body='通常需要确认车辆条件并准备健康证明；具体安排由招聘专员核实。',source=dict(id='DEMO-POLICY-2027-01',title='合成骑手入职指引',version='1.0',section='第2节·到站准备',updated_at='2027-01-01'),disclaimer='合成演示资料，不代表任何企业政策或录用承诺；录用与淘汰由人工确认。')
@app.post('/api/v1/agent/sessions/{id}/messages',response_model=MessageReply)
def message(id:str,data:Message,x_session_token:str|None=Header(default=None)):
    with store() as state:
        s=session(state,id,x_session_token);c=s['candidate'];t=data.text.strip()
        if re.search(r'1[3-9]\d{9}|\d{17}[0-9Xx]|sk-|cph_',t): raise ApiError('PERSONAL_DATA_NOT_ALLOWED','演示不接收真实手机号、证件或密钥，请用合成内容。')
        if data.client_message_id in s['processed']:
            old=s['processed'][data.client_message_id]
            if old['text']!=t: raise ApiError('IDEMPOTENCY_CONFLICT','同一消息编号已有不同内容。',409)
            return old['result']
        if s.get('ended_minor'): raise ApiError('SESSION_ENDED','当前会话已停止采集，请联系人工了解。',409)
        actions=[];cards=[]
        if any(word in t for word in ['政策','健康证要求','收入','保险']): reply='下面是带出处的政策示例，具体条件请让招聘专员确认。';cards=[policy_card()]
        elif any(word in t for word in ['人工','联系专员']):
            c['status']='handoff';reply='已记录转人工请求。演示不会真的呼叫，仍可继续查看和更正资料。';actions=['handoff'];event(state,'handoff.requested',c['id'])
        else:
            key=first_missing(c)
            if key is None: reply='报名资料已经完整，请选择站点和可约时间。';actions=['show_stations']
            else:
                mapping={'全职':'fulltime','兼职':'parttime','先了解':'undecided','有电动车':True,'没有电动车':False,'暂无健康证':'none','已有健康证':'holding','正在办理':'processing','尚不清楚':'unknown'}
                value=mapping.get(t,t);verdict=check_field(key,value)
                if verdict=='minor':
                    c['status']='handoff';s['ended_minor']=True;reply='本演示仅面向成年人，已停止采集并转为人工咨询，不作录用决定。';actions=['end_minor']
                    for field in FIELDS: c[field]=None
                    event(state,'handoff.requested',c['id'],reason='minor_collection_stopped')
                else:
                    c[key]=value;complete=first_missing(c) is None;c['status']='complete' if complete else 'collecting'
                    reply=next_prompt(c) if not complete else '7项资料已收齐。可以了解政策，再选一个合适站点。'
                    if complete: actions=['show_stations'];event(state,'candidate.completed',c['id'])
                    event(state,'candidate.updated',c['id'],fields=[key])
        c['updated_at']=stamp();s['messages'] += [dict(role='user',text=t),dict(role='assistant',text=reply,cards=cards)]
        output=dict(reply=reply,quick_replies=quick_replies(s),progress=progress(c),actions=actions,cards=cards)
        s['processed'][data.client_message_id]=dict(text=t,result=output)
        return output
@app.get('/api/v1/stations')
def stations(session_id:str,x_session_token:str|None=Header(default=None)):
    with store() as state:
        if progress(session(state,session_id,x_session_token)['candidate'])['done']!=7: raise ApiError('PROFILE_INCOMPLETE','先完成7项报名信息。',409)
    day=datetime.now(timezone.utc).date()+timedelta(days=1)
    slots=[f'{day}T0{hour}:00:00+00:00' for hour in (1,2,3)]
    return dict(items=[dict(item,slots=slots,synthetic_only=True) for item in STATIONS])
def book(state,s,data,rebook=False):
    if progress(s['candidate'])['done']!=7 or s['candidate']['status']=='rejected': raise ApiError('PROFILE_INCOMPLETE','先完成成年人报名资料。',409)
    station=next((item for item in STATIONS if item['id']==data.station_id),None)
    try: time=datetime.fromisoformat(data.slot_start.replace('Z','+00:00'))
    except ValueError: raise ApiError('INVALID_SLOT','预约时间格式不正确。')
    if not station or not time.tzinfo or time<=datetime.now(timezone.utc) or time>datetime.now(timezone.utc)+timedelta(days=7) or time.hour not in {1,2,3} or time.minute!=0: raise ApiError('SLOT_UNAVAILABLE','该时段不可预约，请重新选取。',409)
    old=s.get('booking')
    if old and old.get('request_id')==data.request_id: return old
    if old and old['status']=='booked' and not rebook: raise ApiError('ALREADY_BOOKED','已有预约，请使用改约或取消。',409)
    if old and old['status']=='booked': event(state,'booking.cancelled',s['candidate']['id'],booking_id=old['id'],reason='reschedule')
    booking=dict(id=str(uuid4()),candidate_id=s['candidate']['id'],station_id=station['id'],slot_start=data.slot_start,status='booked',request_id=data.request_id,station=station)
    s['booking']=booking;s['candidate'].update(station_id=station['id'],status='booked',updated_at=stamp());event(state,'booking.created',s['candidate']['id'],booking_id=booking['id'])
    return booking
@app.post('/api/v1/sessions/{id}/bookings',status_code=201)
def create_booking(id:str,data:Booking,x_session_token:str|None=Header(default=None)):
    with store() as state: return book(state,session(state,id,x_session_token),data)
@app.patch('/api/v1/sessions/{id}/bookings/{booking_id}')
def rebook(id:str,booking_id:str,data:Booking,x_session_token:str|None=Header(default=None)):
    with store() as state:
        s=session(state,id,x_session_token)
        if not s.get('booking') or s['booking']['id']!=booking_id: raise ApiError('BOOKING_NOT_FOUND','找不到这条预约。',404)
        return book(state,s,data,True)
@app.delete('/api/v1/sessions/{id}/bookings/{booking_id}')
def cancel_booking(id:str,booking_id:str,x_session_token:str|None=Header(default=None)):
    with store() as state:
        s=session(state,id,x_session_token);booking=s.get('booking')
        if not booking or booking['id']!=booking_id: raise ApiError('BOOKING_NOT_FOUND','找不到这条预约。',404)
        if booking['status']!='cancelled': event(state,'booking.cancelled',s['candidate']['id'],booking_id=booking_id)
        booking['status']='cancelled';s['candidate'].update(status='complete',station_id=None,updated_at=stamp());return booking
@app.get('/api/v1/sessions/{id}/profile',response_model=Candidate)
def profile(id:str,x_session_token:str|None=Header(default=None)):
    with store() as state: return session(state,id,x_session_token)['candidate']
@app.patch('/api/v1/sessions/{id}/profile',response_model=Candidate)
def correct(id:str,data:Correction,x_session_token:str|None=Header(default=None)):
    updates=data.model_dump(exclude_unset=True)
    if not updates: raise ApiError('EMPTY_CORRECTION','请填写需要更正的资料。')
    for key,value in updates.items():
        if check_field(key,value)=='minor': raise ApiError('MANUAL_REVIEW_REQUIRED','年龄信息需人工核实，本次不自动更新。',409)
    with store() as state:
        s=session(state,id,x_session_token);s['candidate'].update(**updates,updated_at=stamp());event(state,'candidate.updated',s['candidate']['id'],fields=list(updates));return s['candidate']
@app.get('/api/v1/sessions/{id}/export')
def export(id:str,x_session_token:str|None=Header(default=None)):
    with store() as state: value=result(session(state,id,x_session_token))
    return Response(pack(dict(synthetic_only=True,exported_at=stamp(),**value)),media_type='application/json',headers={'Content-Disposition':'attachment; filename="my-synthetic-information.json"'})
@app.delete('/api/v1/sessions/{id}')
def withdraw(id:str,x_session_token:str|None=Header(default=None)):
    with store() as state:
        s=session(state,id,x_session_token);candidate_id=s['candidate']['id'];tokens={s['candidate']['name_token'],s['candidate']['phone_token']}
        state['vault']={key:value for key,value in state['vault'].items() if key not in tokens}
        state['outbox']=[row for row in state['outbox'] if row['body']['candidate_id']!=candidate_id];del state['sessions'][id]
    return dict(deleted=True,scope=['session','candidate','messages','booking','vault_tokens','outbox'],local_cleanup_required=True)
@app.post('/api/v1/vault/tokenize')
def tokenize(data:Tokenize,x_session_token:str|None=Header(default=None),x_session_id:str|None=Header(default=None)):
    if data.type not in {'name','phone'} or not data.value.startswith('SYNTHETIC:'): raise ApiError('SYNTHETIC_ONLY','仅接受以 SYNTHETIC: 开头的合成值。')
    with store() as state:
        s=session(state,x_session_id,x_session_token);token='demo-'+data.type+'-'+uuid4().hex;state['vault'].pop(s['candidate'][data.type+'_token'],None)
        state['vault'][token]=dict(type=data.type,value=data.value,owner=s['candidate']['id']);s['candidate'][data.type+'_token']=token
    return dict(token=token)
@app.post('/api/v1/vault/detokenize')
def detokenize(data:Detokenize): raise ApiError('STAFF_PERMISSION_REQUIRED','求职者无解密权限；本H5不提供员工解密能力。',403)

original_openapi=app.openapi
def contract_openapi():
    schema=original_openapi()
    schema['components']['schemas']['ApiError']=dict(type='object',required=['code','message'],additionalProperties=False,properties=dict(code=dict(type='string'),message=dict(type='string')))
    schema['components'].setdefault('securitySchemes',{})['SessionToken']=dict(type='apiKey',name='X-Session-Token',**{'in':'header'},description='求职者会话令牌；非员工JWT。')
    for path,methods in schema['paths'].items():
        for operation in methods.values():
            if not isinstance(operation,dict): continue
            for status in ['400','401','409','422']:
                operation.setdefault('responses',{})[status]=dict(description='结构化错误',content={'application/json':dict(schema={'$ref':'#/components/schemas/ApiError'})})
            if '{id}' in path or path=='/api/v1/stations':operation['security']=[dict(SessionToken=[])]
    return schema
app.openapi=contract_openapi
if (ROOT/'dist').is_dir(): app.mount('/',StaticFiles(directory=ROOT/'dist',html=True),name='h5')
