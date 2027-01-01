import fs from 'node:fs';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..');process.chdir(root);
const lock=JSON.parse(fs.readFileSync('package-lock.json','utf8'));
const allowed=/^(MIT|MIT-0|Apache-2.0|BSD-3-Clause|BSD-2-Clause|0BSD)$/;
const packages=[],notices=['# 第三方版权与许可正文','由锁文件和实际安装包生成；未安装的异平台可选包只列锁定元数据。'];
const findLicenses=dir=>fs.existsSync(dir)?fs.readdirSync(dir).filter(name=>/^licen[sc]e|^copying|^notice/i.test(name)).filter(name=>fs.statSync(path.join(dir,name)).isFile()).map(name=>path.join(dir,name)):[];
for(const [name,value] of Object.entries(lock.packages)){
 if(!name)continue;packages.push({ecosystem:'npm',name:name.replace(/^node_modules\//,''),version:value.version,license:value.license,integrity:value.integrity,allowed:allowed.test(value.license??'')});
 for(const file of findLicenses(name))notices.push('\n## '+name+'/'+path.basename(file)+'\n\n'+fs.readFileSync(file,'utf8'));
}
const metadata=JSON.parse(fs.readFileSync('.cache/python-packages.json','utf8'));
for(const entry of metadata){
 const license=entry.name==='typing_extensions'?'PSF-2.0':entry.name==='scramp'?'MIT-0':entry.name==='starlette'||entry.name==='uvicorn'||entry.name==='pg8000'||entry.name==='idna'||entry.name==='click'||entry.name==='colorama'?'BSD-3-Clause':entry.name==='python-dateutil'?'Apache-2.0':entry.name==='sniffio'?'MIT':entry.license_expression??(/MIT/.test((entry.license??'')+entry.license_classifiers.join(' '))?'MIT':entry.license);
 packages.push({ecosystem:'python',name:entry.name,version:entry.version,license,sha256:entry.sha256,allowed:allowed.test(license??'')});
 const folder=fs.readdirSync('.cache/python').find(name=>name.endsWith('.dist-info')&&name.startsWith(entry.name.replaceAll('-','_')+'-'+entry.version));
 if(!folder)throw Error('Missing Python metadata '+entry.name);
 for(const directory of [path.join('.cache/python',folder),path.join('.cache/python',folder,'licenses')])for(const file of findLicenses(directory))notices.push('\n## '+entry.name+' '+entry.version+' / '+path.basename(file)+'\n\n'+fs.readFileSync(file,'utf8'));
}
const report={at:new Date().toISOString(),scope:'locked application and build/test packages; interpreter and container OS separately documented',packages,exceptions:packages.filter(p=>!p.allowed),strict_license_gate:packages.every(p=>p.allowed)};
fs.mkdirSync('evidence',{recursive:true});fs.writeFileSync('evidence/dependency-licenses.json',JSON.stringify(report,null,2));fs.writeFileSync('THIRD_PARTY_NOTICES.md',notices.join('\n'));
console.log(JSON.stringify({packages:packages.length,exceptions:report.exceptions,strict_license_gate:report.strict_license_gate},null,2));
if(process.argv.includes('--strict')&&!report.strict_license_gate)process.exitCode=2;
