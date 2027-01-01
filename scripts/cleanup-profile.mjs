// Review before running. Exact subtree only; no recursive delete API or shell.
import fs from 'node:fs';
import path from 'node:path';
export function cleanupProfile(profile){
 const base=path.resolve('.cache'),target=path.resolve(profile);
 if(!target.startsWith(base+path.sep)||!path.basename(target).startsWith('edge-profile-'))throw Error('Unsafe cleanup target');
 if(!fs.existsSync(target))return;
 const nodes=[];
 function scan(dir){for(const entry of fs.readdirSync(dir,{withFileTypes:true})){const p=path.join(dir,entry.name);if(entry.isDirectory()&&!entry.isSymbolicLink())scan(p);nodes.push({path:p,directory:entry.isDirectory()&&!entry.isSymbolicLink()})}}
 scan(target);
 // Phase 2: exact dry run, persisted for review; nothing deleted yet.
 fs.writeFileSync(path.join(base,'profile-cleanup-preview.json'),JSON.stringify({target,nodes},null,2));
 const quarantine=path.join(base,'quarantine-'+path.basename(target));
 if(fs.existsSync(quarantine))throw Error('Quarantine already exists');
 // Phase 3: move entire verified profile, verify again, then unlink files and empty dirs.
 fs.renameSync(target,quarantine);
 const shifted=nodes.map(item=>({...item,path:path.join(quarantine,path.relative(target,item.path))}));
 if(shifted.some(item=>!item.path.startsWith(quarantine+path.sep)))throw Error('Outside quarantine');
 for(const item of shifted){item.directory?fs.rmdirSync(item.path):fs.unlinkSync(item.path)}
 fs.rmdirSync(quarantine);
 console.log('Closed isolated profile, dry-run list saved, exact quarantined subtree cleaned');
}
