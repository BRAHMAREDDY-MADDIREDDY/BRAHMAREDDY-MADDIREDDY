import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {JSDOM} from "jsdom";
const script=await readFile(new URL("./dist/app.js",import.meta.url),"utf8");
async function until(fn){for(let i=0;i<100;i++){if(fn())return;await new Promise(r=>setTimeout(r,10));}throw Error("UI state did not update");}
function button(d,label){return [...d.querySelectorAll("button")].find(b=>b.textContent===label)}
test("built React UI supports evidence, feedback and safety/abstention screens",async()=>{
 const dom=new JSDOM('<div id="root"></div>',{runScripts:"outside-only",pretendToBeVisual:true,url:"http://localhost/"});
 const {window:w}=dom;const d=w.document;const calls=[];let total=0;let feedbackCount=0;
 w.fetch=async(path,opts={})=>{
  calls.push({path,opts});
  if(path==="/api/metrics")return {ok:true,json:async()=>({total,outcomes:{supported:total,abstain:0,escalate:0},helpful_count:feedbackCount,feedback_count:feedbackCount,mean_retrieval_ms:0.1,corpus_version:"test"})};
  if(path==="/api/feedback"){feedbackCount++;return {ok:true,json:async()=>({saved:true})}}
  const {query}=JSON.parse(opts.body);total++;
  const status=query.includes("smoke")?"escalate":query.includes("quantum")?"abstain":"supported";
  return {ok:true,json:async()=>({status,reason:"Fixture evidence",citations:status==="supported"?[{id:"KB-001",title:"Printer queue",excerpt:"Exact source passage",score:2.1}]:status==="escalate"?[{id:"KB-009",title:"Support",excerpt:"Contact authorized support",score:null}]:[],request_id:"a".repeat(32),corpus_version:"test",latency_ms:0.1})};
 };
 try{
  w.eval(script);
  await until(()=>button(d,"Printer"));
  button(d,"Printer").click();
  await until(()=>d.querySelector("textarea").value.includes("queue"));
  button(d,"Find supporting evidence").click();
  await until(()=>d.querySelector(".citation")?.textContent.includes("KB-001"));
  assert.equal(d.querySelector(".status").textContent,"Supported");
  assert.match(d.querySelector(".citation").textContent,/Exact source passage/);
  button(d,"Helpful").click();await until(()=>d.querySelector('button[aria-pressed=true]')?.textContent==="Helpful");
  assert.equal(calls.filter(c=>c.path==="/api/feedback").length,1);
  button(d,"Unfamiliar").click();await until(()=>d.querySelector("textarea").value.includes("quantum"));
  button(d,"Find supporting evidence").click();await until(()=>d.querySelector(".status")?.textContent==="No verified answer");
  assert.equal(d.querySelectorAll(".citation").length,0);
  button(d,"Safety").click();await until(()=>d.querySelector("textarea").value.includes("smoke"));
  button(d,"Find supporting evidence").click();await until(()=>d.querySelector(".status")?.textContent==="Refer to support");
  assert.match(d.querySelector(".citation").textContent,/KB-009/);
 }finally{w.close()}
});
