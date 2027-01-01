// Download pinned wheels directly; all downloads/extraction remain in this project.
import { readFileSync,mkdirSync,writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..');
const target=path.join(root,'.cache','python'),wheels=path.join(root,'.cache','wheels');
mkdirSync(target,{recursive:true});mkdirSync(wheels,{recursive:true});
const manifest=[];
for(const line of readFileSync(path.join(root,'requirements.lock'),'utf8').trim().split(/\r?\n/)){
  const [name,version]=line.split('==');
  const metadata=await fetch(`https://pypi.org/pypi/${name}/${version}/json`).then(r=>{if(!r.ok)throw Error(name+': metadata '+r.status);return r.json();});
  const wheel=metadata.urls.find(x=>x.filename.endsWith('py3-none-any.whl'))??metadata.urls.find(x=>x.filename.endsWith('cp312-cp312-win_amd64.whl'));
  if(!wheel)throw Error('No safe wheel: '+name);
  const buffer=Buffer.from(await fetch(wheel.url).then(r=>r.arrayBuffer()));
  if(createHash('sha256').update(buffer).digest('hex')!==wheel.digests.sha256)throw Error('Checksum mismatch');
  const filename=path.join(wheels,wheel.filename);writeFileSync(filename,buffer);
  const python=process.argv[2]??'python';
  const unzip=spawnSync(python,['-I','-B','-c','import zipfile,sys; z=zipfile.ZipFile(sys.argv[1]); assert all(not n.startswith("/") and chr(92) not in n and ":" not in n and ".." not in n.split("/") for n in z.namelist()); z.extractall(sys.argv[2])',filename,target],{stdio:'inherit'});
  if(unzip.status!==0)throw Error('Wheel extraction failed');
  manifest.push({name,version,filename:wheel.filename,sha256:wheel.digests.sha256,license:metadata.info.license,license_expression:metadata.info.license_expression,license_classifiers:metadata.info.classifiers.filter(x=>x.startsWith('License ::'))});
}
writeFileSync(path.join(root,'.cache','python-packages.json'),JSON.stringify(manifest,null,2));
console.log('Pinned Python wheels ready in project cache');
