import React,{useEffect,useRef,useState} from "react";
import {createRoot} from "react-dom/client";
import {searchRequest,feedbackRequest,fetchMetrics} from "./client.mjs";
import "./style.css";
const examples=[
 ["Printer","Printer document stuck in queue","printer"],
 ["Display","Meeting screen has no sound","display"],
 ["Scanner","Scanner duplicate transaction","scanner"],
 ["Tablet","Tablet synchronization delay","tablet"],
 ["Unfamiliar","What is a quantum flux capacitor?",""],
 ["Safety","Printer emits smoke","printer"],
];
function App(){
 const [query,setQuery]=useState(""),[device,setDevice]=useState(""),[result,setResult]=useState(null),[metrics,setMetrics]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false),[feedback,setFeedback]=useState(null),[feedbackBusy,setFeedbackBusy]=useState(false);
 const current=useRef(null);const sequence=useRef(0);const feedbackSequence=useRef(0);
 async function refresh(){try{setMetrics(await fetchMetrics())}catch{setMetrics(null)}}
 useEffect(()=>{refresh();return()=>current.current?.abort()},[]);
 async function submit(e){
  e.preventDefault();current.current?.abort();const controller=new AbortController();current.current=controller;const seq=++sequence.current;
  feedbackSequence.current++;setBusy(true);setError("");setResult(null);setFeedback(null);setFeedbackBusy(false);
  try{const response=await searchRequest(query,device,controller.signal);if(seq===sequence.current){setResult(response);refresh()}}
  catch(err){if(err.name!=="AbortError"&&seq===sequence.current)setError(err.message)}
  finally{if(seq===sequence.current)setBusy(false)}
 }
 async function rate(helpful){const seq=++feedbackSequence.current;const id=result.request_id;setFeedbackBusy(true);setError("");
  try{await feedbackRequest(id,helpful);if(seq===feedbackSequence.current){setFeedback(helpful);refresh()}}
  catch(e){if(seq===feedbackSequence.current)setError(e.message)}
  finally{if(seq===feedbackSequence.current)setFeedbackBusy(false)}
 }
 return <main className="shell">
  <header><span className="eyebrow">PORTFOLIO • LOCAL DEMO</span><h1>Maintenance Knowledge Assistant</h1><p>Retrieve evidence from a fictional equipment-support corpus. Every result is traceable, and unknown or unsafe requests are routed to support.</p></header>
  <div className="layout"><section className="panel" aria-labelledby="search-title"><h2 id="search-title">Search support knowledge</h2><form onSubmit={submit}><label htmlFor="question">Question or observed symptom</label><textarea id="question" maxLength={300} minLength={3} required value={query} onChange={e=>setQuery(e.target.value)} placeholder="e.g. Printer document stuck in queue"/><label htmlFor="device">Device filter</label><select id="device" value={device} onChange={e=>setDevice(e.target.value)}><option value="">All devices</option>{["printer","display","scanner","tablet","general"].map(v=><option key={v}>{v}</option>)}</select><button className="primary" disabled={busy||query.trim().length<3}>{busy?"Searching…":"Find supporting evidence"}</button></form>
  <p className="small">Try an example:</p><div className="chips">{examples.map(([label,q,d])=><button type="button" className="chip" key={label} onClick={()=>{setQuery(q);setDevice(d)}}>{label}</button>)}</div>
  {error&&<p role="alert" className="error">{error}</p>}
  {result&&<div className="result" aria-live="polite"><div className={"status "+result.status}>{result.status==="supported"?"Supported":result.status==="escalate"?"Refer to support":"No verified answer"}</div><p>{result.reason}</p>{result.citations.map(c=><article className="citation" key={c.id}><span>{c.id} • {c.title}</span><blockquote>{c.excerpt}</blockquote>{c.score!==null&&<small>Lexical relevance: {c.score}</small>}</article>)}<p className="small">Corpus {result.corpus_version} · {result.latency_ms} ms retrieval</p><fieldset><legend>Was this result helpful?</legend><button type="button" disabled={feedbackBusy} aria-pressed={feedback===true} onClick={()=>rate(true)}>Helpful</button><button type="button" disabled={feedbackBusy} aria-pressed={feedback===false} onClick={()=>rate(false)}>Not helpful</button>{feedback!==null&&<small role="status">Saved</small>}</fieldset></div>}
  </section><aside className="panel" aria-labelledby="metric-title"><h2 id="metric-title">Local evaluation telemetry</h2>{metrics?<><strong className="big">{metrics.total}</strong><p>Search events</p><dl>{Object.entries(metrics.outcomes).map(([k,v])=><React.Fragment key={k}><dt>{k}</dt><dd>{v}</dd></React.Fragment>)}<dt>Helpful feedback</dt><dd>{metrics.helpful_count}/{metrics.feedback_count}</dd><dt>Mean retrieval</dt><dd>{metrics.mean_retrieval_ms===null?"—":metrics.mean_retrieval_ms+" ms"}</dd></dl><p className="small">Corpus version: {metrics.corpus_version}</p></>:<p>Metrics unavailable.</p>}<button onClick={refresh}>Refresh</button><hr/><p><b>Boundaries</b></p><p className="small">Fictional data, deterministic lexical retrieval and fixed safety routing. No LLM, real equipment connection, autonomous repair or production deployment. Do not enter real private information.</p></aside></div>
  <footer>Evidence-first support workflow · FastAPI / React / SQLite</footer>
 </main>
}
createRoot(document.getElementById("root")).render(<App/>);
