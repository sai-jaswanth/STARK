// Capture the actual public fictional case without changing shared evidence.
import {createRequire} from 'node:module';
import {mkdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const require=createRequire(new URL('../frontend/package.json',import.meta.url));
const {chromium}=require('playwright');
const base=process.env.STARK_SCREENSHOT_URL||'https://stark-forensics.vercel.app';
const browser=await chromium.launch({channel:process.env.STARK_BROWSER_CHANNEL||(process.platform==='win32'?'msedge':'chromium')});
try {
  const page=await browser.newPage({viewport:{width:1600,height:1050},deviceScaleFactor:1});
  await page.goto(base,{waitUntil:'domcontentloaded'});
  const response=await page.request.get(`${base}/api/cases`);
  if(!response.ok())throw new Error('Cannot read case library');
  const cases=await response.json();
  const demo=cases.find(c=>c.title==='The Aster-9 Incident'&&c.kind==='case');
  if(!demo)throw new Error('Load a fictional Aster-9 demo before capturing screenshots');
  await page.getByLabel('Select investigation').selectOption(demo.id);
  await page.getByRole('heading',{name:'The Aster-9 Incident',exact:true}).waitFor();
  await page.evaluate(()=>document.fonts.ready);
  const output=new URL('../docs/images/',import.meta.url);
  await mkdir(output,{recursive:true});
  for(const [view,file] of [['Overview','command-center.png'],['Hypotheses','hypotheses.png'],['Truth graph','truth-graph.png']]) {
    await page.getByRole('button',{name:view,exact:true}).click();
    await page.screenshot({path:fileURLToPath(new URL(file,output)),animations:'disabled'});
  }
  console.log('Captured three read-only screenshots from the public fictional case.');
} finally {await browser.close();}
