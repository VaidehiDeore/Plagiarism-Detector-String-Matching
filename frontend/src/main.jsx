import React, {useMemo, useState} from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';
const API='http://127.0.0.1:8000/api/analyze';
function Icon({children}){return <span className="icon">{children}</span>}
function Stat({label,value,sub}){return <div className="stat"><p>{label}</p><h2>{value}</h2><span>{sub}</span></div>}
function FileBox({title,file,setFile}){return <label className="filebox"><b>{title}</b><span>{file?file.name:'Choose TXT / PDF / DOCX'}</span><input type="file" accept=".txt,.pdf,.docx" onChange={e=>setFile(e.target.files?.[0]||null)}/></label>}
function Bar({name,value}){return <div className="barrow"><span>{name}</span><div><i style={{width:`${Math.min(100,value)}%`}}></i></div><b>{Math.round(value)}%</b></div>}
function Donut({score}){return <div className="donut" style={{background:`conic-gradient(#8b5cf6 ${score*3.6}deg, #1e293b 0deg)`}}><div>{score}%</div></div>}
function highlight(text, terms){
  if(!text) return 'Upload a file or paste text to preview it here.';
  const safe=(terms||[]).filter(t=>t.length>6).slice(0,20).sort((a,b)=>b.length-a.length);
  if(!safe.length) return text;
  const esc=safe.map(t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|');
  try{const rx=new RegExp(`(${esc})`,'gi');return text.split(rx).map((p,i)=>safe.some(t=>t.toLowerCase()===p.toLowerCase())?<mark key={i}>{p}</mark>:p)}catch{return text}
}
function App(){
 const [originalText,setOriginalText]=useState(''); const [submittedText,setSubmittedText]=useState('');
 const [originalFile,setOriginalFile]=useState(null); const [submittedFile,setSubmittedFile]=useState(null);
 const [result,setResult]=useState(null); const [loading,setLoading]=useState(false); const [error,setError]=useState('');
 async function analyze(){setLoading(true);setError('');setResult(null);const form=new FormData();form.append('original_text',originalText);form.append('submitted_text',submittedText);if(originalFile)form.append('original_file',originalFile);if(submittedFile)form.append('submitted_file',submittedFile);try{const r=await fetch(API,{method:'POST',body:form});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Analysis failed');setResult(d)}catch(e){setError(e.message)}finally{setLoading(false)}}
 const scores=useMemo(()=>result?Object.entries(result.scores).map(([k,v])=>({name:k.replace('_',' '),value:v})):[],[result]);
 return <main>
  <section className="hero"><div className="pill">DSA Project • KMP • Rabin-Karp • Winnowing</div><h1>Plagiarism Detector</h1><p>A premium dark dashboard that detects copied, near-duplicate and lightly modified text using classic string matching and similarity algorithms. No static result data — upload files or paste your own text.</p></section>
  <section className="inputgrid">
    <div className="panel"><h3><Icon>📄</Icon>Original Document</h3><FileBox title="Upload Original File" file={originalFile} setFile={setOriginalFile}/><textarea value={originalText} onChange={e=>setOriginalText(e.target.value)} placeholder="Or paste original/source text here..."/></div>
    <div className="panel"><h3><Icon>🔍</Icon>Submitted Document</h3><FileBox title="Upload Submitted File" file={submittedFile} setFile={setSubmittedFile}/><textarea value={submittedText} onChange={e=>setSubmittedText(e.target.value)} placeholder="Or paste submitted text here..."/></div>
  </section>
  <div className="actions"><button onClick={analyze} disabled={loading}>{loading?'Analyzing...':'Analyze Plagiarism'}</button><span>Backend must run on port 8000</span></div>
  {error && <div className="error">⚠ {error}</div>}
  {result && <>
    <section className="stats"><Stat label="Overall Similarity" value={`${result.overall_similarity}%`} sub="Blended DSA score"/><Stat label="Risk Level" value={result.risk_level} sub="Low / Medium / High"/><Stat label="Matched Phrases" value={result.matched_phrases.length} sub="Evidence snippets"/><Stat label="RK Windows" value={result.counts.rabin_karp_windows} sub="Rolling hash matches"/></section>
    <section className="twocol"><div className="panel center"><h3>Similarity Gauge</h3><Donut score={result.overall_similarity}/><p className="muted">{result.summary}</p></div><div className="panel"><h3>Algorithm Score Breakdown</h3>{scores.map(s=><Bar key={s.name} {...s}/>)}</div></section>
    <section className="panel"><h3>Matched Content Evidence</h3>{result.matched_phrases.length?result.matched_phrases.map((p,i)=><div className="phrase" key={i}>{i+1}. {p}</div>):<p className="muted">No major matched phrase found.</p>}</section>
    <section className="twocol"><div className="panel preview"><h3>Original Preview</h3><p>{highlight(originalText,result.highlight_terms)}</p></div><div className="panel preview"><h3>Submitted Preview</h3><p>{highlight(submittedText,result.highlight_terms)}</p></div></section>
    <section className="panel"><h3>Generated Reports</h3><p className="muted">JSON, CSV, TXT and PDF reports are saved inside <b>backend/outputs</b> and <b>backend/reports</b>.</p></section>
  </>}
 </main>
}
createRoot(document.getElementById('root')).render(<App/>);
