import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {cleanupProfile} from '../scripts/cleanup-profile.mjs';
const root=path.resolve(import.meta.dirname,'..');process.chdir(root);
const artifact=path.join(root,'.cache','playwright-temp');fs.mkdirSync(artifact,{recursive:true});
// Keep Playwright's own temporary artifacts inside the authorized delivery; no env/settings change.
os.tmpdir=()=>artifact;
const {chromium}=await import('playwright');
const base=process.argv[2]??'http://127.0.0.1:5188';
const profile=path.join(root,'.cache','edge-profile-'+Date.now());
fs.mkdirSync('evidence',{recursive:true});
const evidence={at:new Date().toISOString(),browser:'msedge headless persistent',base,synthetic_only:true,network:[],screens:[],requests:0,external_requests:[],checks:[],console_errors:[]};
let context;
const click=async locator=>{await locator.waitFor({state:'visible'});await locator.evaluate(el=>el.click())};
const input=async(locator,value)=>{await locator.evaluate((el,value)=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,value);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}))},value)};
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function until(fn,description){for(let i=0;i<100;i++){if(await fn())return;await delay(100)}throw Error('Timeout: '+description)}
try{
 context=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,args:['--enable-gpu','--use-angle=d3d11','--disable-background-networking','--no-first-run'],viewport:{width:390,height:900},deviceScaleFactor:1,locale:'zh-CN',downloadsPath:path.join(root,'.cache','downloads'),tracesDir:path.join(root,'.cache','traces')});
 const page=context.pages()[0]??await context.newPage();
 page.on('pageerror',error=>evidence.console_errors.push(error.message));
 await context.route('**/*',route=>{const url=route.request().url();if(url.startsWith(base)||url.startsWith('blob:')||url.startsWith('data:')){evidence.requests++;return route.continue()}evidence.external_requests.push(url);return route.abort()});
 const cdp=await context.newCDPSession(page);
 await cdp.send('Network.enable');
 try{const browserSession=await context.browser().newBrowserCDPSession();const info=await browserSession.send('SystemInfo.getInfo');evidence.gpu={devices:info.gpu.devices.map(({vendorString,deviceString})=>({vendorString,deviceString})),featureStatus:info.gpu.featureStatus};await browserSession.detach()}catch{evidence.gpu={state:'not_available'}}
 async function visibleAI(){const rect=await page.locator('.ai-banner').evaluate(el=>{const r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom,text:el.textContent}});assert(rect.bottom>0&&rect.top<900);assert(rect.text.includes('本服务由 AI 提供'));}
 async function capture(screen){
   for(const width of [375,390,414])for(const scale of [1,1.5]){
     await page.setViewportSize({width,height:900});await page.evaluate(scale=>{document.documentElement.style.fontSize=(16*scale)+'px';window.scrollTo(0,0)},scale);await delay(60);
     const layout=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,rootFont:getComputedStyle(document.documentElement).fontSize,first:performance.getEntriesByType('paint').map(x=>({name:x.name,startTime:x.startTime}))}));
     assert(layout.document<=width+1,screen+' horizontal overflow '+JSON.stringify(layout));await visibleAI();
     const name=screen+'-'+width+'-'+Math.round(scale*100)+'.png';const shot=await cdp.send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});fs.writeFileSync(path.join(root,'evidence',name),Buffer.from(shot.data,'base64'));evidence.screens.push({screen,width,scale,...layout,file:name});
   }
   await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.style.fontSize='16px');
 }
 await page.goto(base+'/?source_channel=e2e_poster');await page.locator('.privacy').waitFor();await until(()=>page.locator('.privacy').innerText().then(t=>t.includes('demo-privacy-1.0')),'privacy version');
 assert(await page.getByRole('button',{name:/同意并开始/}).isDisabled());
 await capture('consent');
 await click(page.getByRole('button',{name:'暂不同意，电话咨询'}));await capture('decline');
 assert.equal(await page.getByRole('link',{name:'拨打虚拟咨询电话'}).getAttribute('href'),'tel:00000000000');
 await click(page.getByRole('button',{name:'返回报名对话'}));
 await click(page.locator('.consent-row .adm-checkbox'));await click(page.getByRole('button',{name:/同意并开始/}));
 await until(()=>page.getByTestId('progress').innerText().then(t=>t.includes('0')),'session created');
 const original=await page.evaluate(()=>JSON.parse(localStorage.getItem('qinghe.synthetic.session')));
 const consent=await context.request.get(base+'/api/v1/sessions/'+original.session_id+'/profile',{headers:{'X-Session-Token':original.session_token}}).then(r=>r.json());
 assert.equal(consent.consent_version,'demo-privacy-1.0');assert(consent.consent_at);assert.equal(consent.source_channel,'e2e_poster');
 await click(page.getByRole('button',{name:'2000-06',exact:true}));await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith('1')),'first field');
 await page.evaluate(()=>{class FailedLocalSpeech{start(){queueMicrotask(()=>this.onerror?.({error:'audio-capture'}))}abort(){}}Object.defineProperty(FailedLocalSpeech.prototype,'processLocally',{value:true,writable:true});window.SpeechRecognition=FailedLocalSpeech});
 await click(page.getByRole('button',{name:'语音输入'}));await page.getByText(/语音识别失败，请使用文字输入/).waitFor();
 const beforeOffline=Date.now();await context.setOffline(true);await input(page.getByRole('textbox',{name:'报名消息'}),'合成离线街道');await page.locator('form.composer').evaluate(el=>el.requestSubmit());
 await delay(10100);assert(await page.getByTestId('progress').innerText().then(t=>t.startsWith('1')));await context.setOffline(false);
 await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith('2')),'offline recovery');
 evidence.network.push({offline_ms:Date.now()-beforeOffline,progress_before:1,progress_after:2,session_id_unchanged:original.session_id===(await page.evaluate(()=>JSON.parse(localStorage.getItem('qinghe.synthetic.session')))).session_id});
 await page.reload();await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith('2')),'page reload preserves progress');
 for(const [answer,count] of [['全职',3],['有电动车',4],['一周内',5],['没有经验',6],['暂无健康证',7]]){await click(page.getByRole('button',{name:answer,exact:true}));await until(()=>page.getByTestId('progress').innerText().then(t=>t.startsWith(String(count))),'field '+count)}
 await click(page.getByRole('button',{name:'了解政策',exact:true}));await page.locator('.source-tag').last().waitFor();assert((await page.locator('.disclaimer').last().innerText()).includes('人工确认'));await capture('chat');
 await click(page.getByRole('button',{name:/查看推荐站点/}));await page.locator('.station').first().waitFor();await capture('stations');
 await click(page.locator('.station').first().locator('.slot-list button').first());await click(page.getByRole('button',{name:'确认预约',exact:true}));await page.getByRole('heading',{name:'面试已预约',exact:true}).waitFor();await capture('result');
 await click(page.getByRole('button',{name:'演示导航',exact:true}));await page.getByLabel('合成导航示意').waitFor();assert.equal(await page.getByRole('link',{name:'拨打站长虚拟号'}).getAttribute('href'),'tel:00000000000');
 await click(page.getByRole('button',{name:'修改时间或站点',exact:true}));await page.locator('.station').first().waitFor();await click(page.locator('.station').last().locator('.slot-list button').last());await click(page.getByRole('button',{name:'确认改约',exact:true}));await page.getByRole('heading',{name:'面试已预约',exact:true}).waitFor();assert((await page.locator('.ticket').innerText()).includes('云杉示范站'));
 await click(page.getByRole('button',{name:'取消预约',exact:true}));await page.getByRole('heading',{name:'预约已取消',exact:true}).waitFor();
 await click(page.getByRole('button',{name:'我的信息',exact:true}));await page.getByRole('heading',{name:'我的合成资料',exact:true}).waitFor();await capture('profile');
 await input(page.getByRole('textbox',{name:'更正意向街道'}),'合成更正街道');await click(page.getByRole('button',{name:'保存更正',exact:true}));await until(()=>page.getByRole('button',{name:'保存更正',exact:true}).isDisabled(),'correction saved');
 const downloadEvent=page.waitForEvent('download');await click(page.getByRole('button',{name:/下载我的信息副本/}));const download=await downloadEvent;await download.saveAs(path.join(root,'.cache','downloads','e2e-export.json'));const exported=JSON.parse(fs.readFileSync(path.join(root,'.cache','downloads','e2e-export.json'),'utf8'));assert.equal(exported.candidate.area_text,'合成更正街道');assert.equal(exported.session_token,undefined);
 await click(page.getByRole('button',{name:/联系人工专员/}));await page.getByRole('heading',{name:'想和真人聊一聊？',exact:true}).waitFor();await visibleAI();
 await click(page.getByRole('button',{name:'我的信息',exact:true}));await page.getByRole('heading',{name:'我的合成资料',exact:true}).waitFor();await click(page.getByRole('button',{name:/撤回授权并删除/}));await page.getByRole('alertdialog').waitFor();await visibleAI();await click(page.getByRole('button',{name:'确认删除全部资料',exact:true}));await page.getByRole('button',{name:/同意并开始/}).waitFor();assert.equal(await page.evaluate(()=>localStorage.getItem('qinghe.synthetic.session')),null);
 const deleted=await context.request.get(base+'/api/v1/sessions/'+original.session_id+'/profile',{headers:{'X-Session-Token':original.session_token}});assert.equal(deleted.status(),401);
 // Cold first-contentful-paint with explicit 4G emulation, cache disabled.
 await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});await cdp.send('Network.emulateNetworkConditions',{offline:false,latency:150,downloadThroughput:1.6*1024*1024/8,uploadThroughput:750*1024/8});await page.goto(base+'/?source_channel=performance');await page.locator('.privacy').waitFor();await delay(200);
 evidence.performance=await page.evaluate(()=>({paint:performance.getEntriesByType('paint').map(p=>({name:p.name,ms:Math.round(p.startTime)})),navigation:performance.getEntriesByType('navigation').map(n=>({duration:n.duration,transferSize:n.transferSize})),profile:'Emulated 4G 1.6Mbps down / 150ms latency, desktop CPU, cold browser cache'}));
 const fcp=evidence.performance.paint.find(p=>p.name==='first-contentful-paint');evidence.performance.fcp_within_2000_ms=Boolean(fcp&&fcp.ms<=2000);
 assert.equal(evidence.external_requests.length,0);assert.equal(evidence.console_errors.length,0);evidence.checks=['consent gate/version/time/channel','AI marker all six screens','7 server fields','voice failure fallback','offline >10s same-session recovery','reload resume','policy source/disclaimer','station booking/reschedule/cancel/navigation/call links','profile correction/download','handoff','withdrawal local/server clearing','three widths x two text scales'];evidence.status='passed';
 console.log(JSON.stringify({status:evidence.status,screens:evidence.screens.length,network:evidence.network,performance:evidence.performance},null,2));
}catch(error){evidence.status='failed';evidence.failure=error.stack;throw error}
finally{fs.writeFileSync(path.join(root,'evidence','e2e-results.json'),JSON.stringify(evidence,null,2));await context?.close();cleanupProfile(profile)}
