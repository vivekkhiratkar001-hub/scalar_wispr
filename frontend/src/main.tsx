import React, { useEffect, useRef, useState } from 'react'
import ReactDOM from 'react-dom/client'
import './styles.css'

type Turn = {raw:string; normalised:string; parsed_digits:string|null}

let speechRequest = 0

function cancelSpeech() {
  speechRequest += 1
  if ('speechSynthesis' in window) window.speechSynthesis.cancel()
}

function availableVoices(): Promise<SpeechSynthesisVoice[]> {
  const synth = window.speechSynthesis
  const voices = synth.getVoices()
  if (voices.length) return Promise.resolve(voices)
  return new Promise(resolve => {
    const finish = () => {
      window.clearTimeout(timeout)
      synth.removeEventListener('voiceschanged', finish)
      resolve(synth.getVoices())
    }
    const timeout = window.setTimeout(finish, 2000)
    synth.addEventListener('voiceschanged', finish, {once:true})
  })
}

async function speech(text:string, lang:string, setNotice:(notice:string)=>void, setSpeaking:(speaking:boolean)=>void) {
  if (!('speechSynthesis' in window)) return
  const request = ++speechRequest
  const synth = window.speechSynthesis
  synth.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.rate = 0.85
  const voices = await availableVoices()
  if (request !== speechRequest) return

  const preferredLanguage = lang === 'hi' ? 'hi' : 'en'
  const preferredVoice = voices.find(v => v.lang.toLowerCase().startsWith(preferredLanguage))
  if (!preferredVoice) {
    setSpeaking(false)
    setNotice(voices.length
      ? `No ${lang === 'hi' ? 'Hindi' : 'English'} speech voice is installed. Captions are shown.`
      : 'No speech voices are available in this browser. Captions are shown.')
    return
  }
  u.lang = preferredVoice.lang
  u.voice = preferredVoice
  setNotice('')
  u.onstart = () => { if (request === speechRequest) setSpeaking(true) }
  u.onend = () => { if (request === speechRequest) setSpeaking(false) }
  u.onerror = () => {
    if (request === speechRequest) {
      setSpeaking(false)
      setNotice('The browser could not play speech. Check its installed speech voices.')
    }
  }
  synth.speak(u)
}

function PhoneIcon({slash=false}:{slash?:boolean}) {
  return <svg className="phone-icon" viewBox="0 0 48 48" aria-hidden="true">
    <path d="M14.2 7.5 20 6l4.2 10.1-4.5 3.3c2 4.1 5.1 7.2 9.2 9.2l3.3-4.5L42.3 28l-1.5 5.8c-.7 2.8-3.4 4.5-6.2 3.8C21.2 34.1 13.9 26.8 10.4 13.4c-.7-2.8 1-5.5 3.8-6.2Z" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round"/>
    {slash && <path d="m8 8 32 32" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round"/>}
  </svg>
}

function Patient() {
  const [started,setStarted] = useState(false)
  const [caption,setCaption] = useState('')
  const [speaking,setSpeaking] = useState(false)
  const [speechNotice,setSpeechNotice] = useState('')
  const [listening,setListening] = useState(false)
  const [seconds,setSeconds] = useState(0)
  const [text,setText] = useState('')
  const [language,setLanguage] = useState('en')
  const [banner,setBanner] = useState(true)
  const [session,setSession] = useState('')
  const [turns,setTurns] = useState<Turn[]>([])
  const [engineState,setEngineState] = useState('ASK_TOKEN')
  const box=useRef<HTMLTextAreaElement>(null)
  const timer=useRef<number|undefined>(undefined)
  const debounce=useRef<number|undefined>(undefined)

  useEffect(()=>{ if(started) { timer.current=window.setInterval(()=>setSeconds(s=>s+1),1000); return ()=>clearInterval(timer.current) } },[started])
  useEffect(()=>{ if(started) box.current?.focus() },[started])

  async function start() {
    cancelSpeech()
    setStarted(true); setSeconds(0); setListening(true)
    const r=await fetch(`/api/session?language_hint=${language}`,{method:'POST'}); const d=await r.json()
    setSession(d.session_id); setEngineState(d.state)
    setCaption(d.reply_text); setSpeaking(true); speech(d.reply_text,d.reply_lang,setSpeechNotice,setSpeaking)
  }

  function dictating(value:string) {
    cancelSpeech()
    setSpeaking(false); setListening(true); setText(value)
  }

  useEffect(()=>{
    if(!started || !text || !session) return
    window.clearTimeout(debounce.current)
    debounce.current=window.setTimeout(()=>send(text),1500)
  },[text,started,session])

  async function send(raw:string) {
    if(!session) return
    setListening(false); setText('')
    const r=await fetch('/api/turn',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:session,text:raw,language_hint:language,input_method:'wispr_flow'})})
    const d=await r.json()
    setCaption(d.reply_text); setEngineState(d.state)
    setTurns(t=>[...t,{raw,normalised:d.normalised_text,parsed_digits:d.parsed_digits}])
    setSpeaking(true); speech(d.reply_text,d.reply_lang,setSpeechNotice,setSpeaking)
  }

  function key(d:string) { dictating(text+d) }

  function endCall() {
    cancelSpeech(); setStarted(false); setListening(false); setSpeaking(false); setText('')
  }

  const mm=String(Math.floor(seconds/60)).padStart(2,'0')
  const ss=String(seconds%60).padStart(2,'0')
  return <main className="patient">
    {banner && <aside className="banner"><b>Flow setup:</b> Open Wispr Flow, set its language, click the notepad, and speak.<button onClick={()=>setBanner(false)} aria-label="Dismiss">×</button></aside>}
    <header><h1>PHC ReportReady</h1><div className="timer">{mm}:{ss}</div></header>
    <div className="languages">{[['hi','हिंदी'],['en','English']].map(([code,label])=><button key={code} className={language===code?'active':''} onClick={()=>setLanguage(code)}>{label}</button>)}</div>
    {!started ? <div className="call-action"><button className="call-button start" onClick={start} aria-label="Start call"><PhoneIcon/></button><span>Start Call</span></div> :
      <div className="call-action"><button className="call-button end" onClick={endCall} aria-label="End call"><PhoneIcon slash/></button><span>End Call</span></div>}
    <div className={`status ${started?(listening?'listening':speaking?'speaking':''):''}`}>{started?(speaking?'Speaking… / बोल रहा है':'Listening for Flow… / सुन रहा है'): 'Ready / तैयार'}</div>
    {started && <>
      <section className="notepad" aria-label="Mobile notepad">
        <div className="notepad-bar"><span className="notepad-dot"/><b>Report note</b><span className="notepad-page">{turns.length + 1}</span></div>
        <textarea ref={box} value={text} onChange={e=>dictating(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();window.clearTimeout(debounce.current);send(text)}}} placeholder="Speak here with Wispr Flow" aria-label="Wispr Flow dictation"/>
      </section>
      <div className="caption" aria-live="polite">{caption}</div>
      {speechNotice && <div className="speech-notice" role="status">{speechNotice}</div>}
      <div className="keypad">{['1','2','3','4','5','6','7','8','9','Clear','0','Yes'].map(v=><button key={v} onClick={()=>v==='Clear'?setText(''):v==='Yes'?send('Yes'):key(v)}>{v}</button>)}</div>
      <details className="judge"><summary>Judge panel</summary><b>State:</b> {engineState}<br/><b>Samples:</b> 4521, 4522, 4524<br/>{turns.map((t,i)=><div key={i}>Turn {i+1}: raw={t.raw || '(silent)'} | normalised={t.normalised} | parsed={t.parsed_digits||'-'}</div>)}</details>
    </>}
  </main>
}

function Staff() {
  const [samples,setSamples]=useState<any[]>([])
  const [logs,setLogs]=useState<any[]>([])
  const [impact,setImpact]=useState<any>({})
  const load=async()=>{setSamples(await (await fetch('/api/samples')).json());setLogs(await (await fetch('/api/call-logs')).json());setImpact(await (await fetch('/api/impact')).json())}
  useEffect(()=>{load();const es=new EventSource('/api/events');es.onmessage=()=>load();return()=>es.close()},[])
  async function update(token:string,status:string){await fetch('/api/samples/'+token,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status})});load()}
  async function add(){await fetch('/api/samples',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({test_type:'Blood test',status:'PROCESSING'})});load()}
  return <main className="staff"><h1>PHC Staff</h1><div className="cards"><b>{impact.trips_avoided||0}</b> trips avoided · <b>{impact.hours_saved||0}</b> hours · <b>Rs {impact.rupees_saved||0}</b></div>
    <section><h2>Samples</h2><button onClick={add}>Add sample</button><table><thead><tr><th>Token</th><th>Test</th><th>Status</th><th>Ready date</th><th>Action</th></tr></thead><tbody>{samples.map(s=><tr key={s.token}><td>{s.token}</td><td>{s.test_type}</td><td><select value={s.status} onChange={e=>update(s.token,e.target.value)}>{['READY','PROCESSING','SENT_TO_DISTRICT_LAB'].map(v=><option key={v}>{v}</option>)}</select></td><td>{s.expected_ready_date}</td><td><button onClick={()=>update(s.token,'READY')}>Mark Ready</button></td></tr>)}</tbody></table></section>
    <section><h2>Call log</h2><table><thead><tr><th>Time</th><th>Language</th><th>Token</th><th>Method</th><th>Outcome</th></tr></thead><tbody>{logs.map((l,i)=><tr key={i}><td>{l.timestamp}</td><td>{l.language}</td><td>{l.token||'-'}</td><td>{l.input_method}</td><td>{l.outcome}</td></tr>)}</tbody></table></section>
  </main>
}

function Status() {
  const [config,setConfig]=useState<Record<string,string>>({})
  useEffect(()=>{fetch('/api/config').then(r=>r.json()).then(setConfig)},[])
  const labels:Record<string,string>={database:'Database',wispr_flow:'Wispr Flow input',browser_speech:'Browser speech output',llm_fallback:'LLM fallback',voice_note:'Voice-note transcription',phone_line:'Phone line'}
  return <main className="status-page"><h1>System Status</h1><div className="badges">{Object.entries(labels).map(([key,label])=>{const value=config[key]||'ok';return <div className={'badge '+(value==='key_not_set'?'missing':'ok')} key={key}><b>{label}</b><span>{value==='key_not_set'?'key not set':value==='ok'?'ok':value}</span></div>})}</div></main>
}

function App(){
  if(location.pathname.startsWith('/staff')) return <Staff/>
  if(location.pathname.startsWith('/status')) return <Status/>
  return <Patient/>
}
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>)
