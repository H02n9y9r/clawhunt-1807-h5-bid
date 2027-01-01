import {build} from 'esbuild';
import {mkdirSync,writeFileSync} from 'node:fs';
mkdirSync('dist',{recursive:true});
const result=await build({entryPoints:['src/main.jsx'],bundle:true,minify:true,sourcemap:false,outdir:'dist/assets',entryNames:'app',target:'es2020',format:'esm',metafile:true,legalComments:'linked',define:{'process.env.NODE_ENV':'"production"'}});
writeFileSync('dist/index.html','<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#164d43"><link rel="stylesheet" href="/assets/app.css"><title>青禾骑手 · 合成数据演示</title></head><body><div id="root"></div><script type="module" src="/assets/app.js"></script></body></html>');
writeFileSync('.cache/build-metafile.json',JSON.stringify(result.metafile,null,2));
console.log('React H5 built with esbuild; licenses linked alongside assets');
