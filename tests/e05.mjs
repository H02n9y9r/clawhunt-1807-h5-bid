// Focused E05 regression only: no screenshot or heavyweight original E2E rerun.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {cleanupProfile} from '../scripts/cleanup-profile.mjs';
process.chdir(path.resolve(import.meta.dirname,'..'));
const temp=path.resolve('.cache/playwright-temp');fs.mkdirSync(temp,{recursive:true});os.tmpdir=()=>temp;
const {chromium}=await import('playwright');
const base='http://127.0.0.1:5187',profile=path.resolve('.cache/edge-profile-e05-'+Date.now());
const report={at:new Date().toISOString(),scope:'E05 self-service prefill regression only',screenshots_recreated:false,synthetic_only:true,steps:[]};
let context,page,auth;
const click=async l=>{await l.waitFor({state:'visible'});await l.evaluate(el=>el.click())};
async function until(fn){for(let i=0;i<80;i++){if(await fn())return;await new Promise(r=>setTimeout(r,50))}throw Error('Expected E05 state not reached')}
try{
 context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,args:['--enable-gpu','--use-angle=d3d11'],viewport:{width:390,height:900},locale:'zh-CN'});
 await context.route('**/*',r=>r.request().url().startsWith(base)?r.continue():r.abort());page=context.pages()[0];
 await page.goto(base+'/?source_channel=e05_regression');
 await until(()=>page.locator('.privacy').innerText().then(t=>t.includes('demo-privacy-1.0')));
 await click(page.locator('.consent-row .adm-checkbox'));await click(page.getByRole('button',{name:/同意并开始/}));
 await page.getByTestId('progress').waitFor();auth=await page.evaluate(()=>JSON.parse(localStorage.getItem('qinghe.synthetic.session')));
 await click(page.getByRole('button',{name:'我的信息',exact:true}));
 await page.getByLabel('更正工作类型').evaluate(el=>{Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(el,'fulltime');el.dispatchEvent(new Event('change',{bubbles:true}))});
 await until(async()=>!await page.getByRole('button',{name:'保存更正',exact:true}).isDisabled());
 await click(page.getByRole('button',{name:'保存更正',exact:true}));
 await until(async()=>{const r=await context.request.get(base+'/api/v1/sessions/'+auth.session_id+'/profile',{headers:{'X-Session-Token':auth.session_token}});return (await r.json()).job_type==='fulltime'});
 await click(page.getByRole('button',{name:'报名对话',exact:true}));
 await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith('1')));
 await page.getByRole('button',{name:'2000-06',exact:true}).waitFor();
 assert.equal(await page.getByRole('button',{name:'全职',exact:true}).count(),0);
 report.steps.push({prefilled:'job_type',done:1,first_quick_reply:'2000-06'});
 for(const [answer,count,next] of [['2000-06',2,'合成青禾街道'],['合成青禾街道',3,'有电动车'],['有电动车',4,'一周内'],['一周内',5,'没有经验'],['没有经验',6,'暂无健康证'],['暂无健康证',7,null]]){
   await click(page.getByRole('button',{name:answer,exact:true}));await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith(String(count))));
   if(next)await page.getByRole('button',{name:next,exact:true}).waitFor();
   report.steps.push({answer,done:count,next_quick_reply:next});
 }
 await page.getByRole('button',{name:/查看推荐站点/}).waitFor();
 const state=await context.request.get(base+'/api/v1/agent/sessions/'+auth.session_id,{headers:{'X-Session-Token':auth.session_token}}).then(r=>r.json());
 assert.equal(state.candidate.birth_ym,'2000-06');assert.equal(state.candidate.area_text,'合成青禾街道');assert.equal(state.candidate.job_type,'fulltime');assert.equal(state.progress.done,7);
 report.status='passed';report.profile_fields_correct=true;console.log(JSON.stringify(report,null,2));
}catch(e){report.status='failed';report.failure=e.stack;throw e}
finally{
 if(auth&&context){const response=await context.request.delete(base+'/api/v1/sessions/'+auth.session_id,{headers:{'X-Session-Token':auth.session_token}});report.test_session_deleted=response.ok()}
 fs.writeFileSync('evidence/e05-ui.json',JSON.stringify(report,null,2));await context?.close();cleanupProfile(profile);
}
