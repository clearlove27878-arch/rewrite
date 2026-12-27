import {parse,travel,toMutableResult} from '../assets/vendor/zhlint/parser/index.js';
import width from '../assets/vendor/zhlint/rules/punctuation-width.js';
import spacing from '../assets/vendor/zhlint/rules/space-punctuation.js';
import fs from 'node:fs';
const checkWidth=width({fullwidthPunctuation:'，。：；？！'});
const checkSpace=spacing({noSpaceBeforePauseOrStop:true,noSpaceAfterFullwidthPauseOrStop:true});
function scan(p) {
 if(!/[\u3400-\u9fff]/.test(p))return [];
 if(p.length>24000)return [['标点检查','本段过长，标点专项跳过。']];
 // Preserve UTF-16 offsets while excluding verbatim code, URLs, references, expressions, and intervals.
 let masked=p.replace(/(?:https?:\/\/|www\.)[^\s，。！？；“”]+|[a-z\w.-]+@[\w.-]+\.[A-Za-z]+|\x60[^\x60]*\x60|\$[^$\n]*\$|\\\(.+?\\\)|\\\[.+?\\\]|(?:[\[(（])\s*[+\-−\d.∞]+\s*[,，]\s*[+\-−\d.∞]+\s*[\])）]|[（(][^\n()（）]*?(?:19|20)\d{2}[a-z]?[^\n()（）]*[）)]|\b[A-Za-z.]+(?:,?\s+[A-Za-z.]+)+\s*,?\s*(?:19|20)\d{2}|(?:\d+[,.:]\d+)+(?:%|％)?|(?:\.\.\.+)/g, v=>'X'.repeat(v.length));
 const parsed=toMutableResult(parse(masked),{noSinglePair:true}),out=[],used=new Set();
 function add(i,why,label){
  if(used.has(i+why))return;used.add(i+why);
  const ctx=p.slice(Math.max(0,i-9),i+10);
  out.push([label,'第 '+(Array.from(p.slice(0,i)).length+1)+' 字附近　'+ctx+'　'+why]);
 }
 for (let err of parsed.errors) {
  if(/括号/.test(err.message)&&!/[《》【】]/.test(masked))add(err.index,err.message,'括号配对');
 }
 for(let h of [checkWidth,checkSpace])travel(parsed.tokens,h);
 travel(parsed.tokens,t=>{
  for(const e of t.validations||[]){
   let i=e.index;
   if(e.target==='spaceAfter')i+=e.length;
   let ctx=masked.slice(Math.max(0,i-2),i+3);
   if(!/[\u3400-\u9fff]/.test(ctx)||/[=<>\\^]/.test(ctx))continue;
   if(e.target==='value'&&(!/[,.:;?!]/.test(p[i])||/[A-Za-z0-9]/.test(p[i-1]||'')&&/[a-zA-Z\d]/.test(p[i+1]||'')))continue;
   if(e.target==='spaceAfter'&&!/\s/.test(p[i]||''))continue;
   add(i,e.message,'标点规范');
  }
 });
 return out;
}
let ps=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(ps.map(p=>{try{return scan(p)}catch{return [['标点检查','本段未能完成标点解析。']]}})));
