import { chromium } from '../frontend/node_modules/playwright-core/index.mjs';
import { readFile,writeFile,mkdir,copyFile } from 'node:fs/promises';
const source=new URL('../frontend/public/branding/',import.meta.url);
const target=new URL('../backend/assets/branding/',import.meta.url);
await mkdir(target,{recursive:true});
const browser=await chromium.launch();
const page=await browser.newPage({deviceScaleFactor:1});
for(const name of ['traceqa-signin','traceqa-light','traceqa-dark','traceqa-monochrome','traceqa-monochrome-dark','isotype-light','isotype-dark','isotype-monochrome','favicon']){
 const svg=await readFile(new URL(name+'.svg',source),'utf8');
 const match=svg.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/);
 const width=name==='favicon'?64:name.startsWith('isotype')?1024:3200;
 const height=Math.round(width*Number(match[2])/Number(match[1]));
 await page.setViewportSize({width,height});
 await page.setContent(`<style>html,body{margin:0;background:transparent}svg{display:block;width:100vw;height:100vh}</style>${svg}`);
 const bytes=await page.screenshot({omitBackground:true});
 await writeFile(new URL(name+'.png',source),bytes);
 await copyFile(new URL(name+'.png',source),new URL(name+'.png',target));
}
await browser.close();
console.log('PNG transparentes generados desde los SVG vectoriales; copia de informes sincronizada.');
