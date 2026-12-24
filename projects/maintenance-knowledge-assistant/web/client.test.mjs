import test from "node:test";
import assert from "node:assert/strict";
import {searchRequest,feedbackRequest,fetchMetrics} from "./client.mjs";
const ok=(body)=>({ok:true,status:200,json:async()=>body});
test("search trims query, keeps filter and abort signal",async()=>{
 const signal=new AbortController().signal;
 const res=await searchRequest("  printer queue  ","printer",signal,async(path,opts)=>{
  assert.equal(path,"/api/search");assert.equal(opts.signal,signal);
  assert.deepEqual(JSON.parse(opts.body),{query:"printer queue",device:"printer"});
  return ok({status:"supported"});
 });assert.equal(res.status,"supported");
});
test("empty filter maps to null",async()=>{
 await searchRequest("printer queue","",undefined,async(_,opts)=>{
  assert.equal(JSON.parse(opts.body).device,null);return ok({});
 });
});
test("feedback serializes request id and boolean",async()=>{
 await feedbackRequest("a".repeat(32),false,async(path,opts)=>{
  assert.equal(path,"/api/feedback");assert.deepEqual(JSON.parse(opts.body),{request_id:"a".repeat(32),helpful:false});return ok({saved:true});
 });
});
test("metrics uses correct endpoint",async()=>{
 const r=await fetchMetrics(async(path)=>{assert.equal(path,"/api/metrics");return ok({total:3})});
 assert.equal(r.total,3);
});
test("server validation failures surface meaningful error",async()=>{
 await assert.rejects(searchRequest("x","",undefined,async()=>({ok:false,status:422,json:async()=>({detail:"Invalid question"})})),/Invalid question/);
});
test("non-JSON error surfaces status",async()=>{
 await assert.rejects(fetchMetrics(async()=>({ok:false,status:500,json:async()=>{throw Error("bad json")}})),/500/);
});
