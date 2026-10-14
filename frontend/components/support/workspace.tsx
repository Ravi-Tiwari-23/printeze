"use client";

import Link from "next/link";
import {FormEvent, useCallback, useEffect, useRef, useState} from "react";
import {ApiError, authRequest, clearCsrf} from "@/lib/auth-api";
import {NotificationCenter} from "@/components/notification-center";
import {GuestTickets} from "@/components/support/guest-tickets";
import { API_BASE_URL } from "@/lib/api-config";

type Conversation={id:string;subject:string;status:string;assigned_to:string|null;ticket:boolean;category:string;priority:string;updated_at:string};
type Message={id:string;body:string;mine:boolean;internal:boolean;read:boolean;created_at:string;attachment_url:string|null};
type Detail=Conversation&{messages:Message[];typing:boolean;online:boolean;viewer_id:string};
type Profile={id:string;email:string;role:string;working_hours?:string};
type Reply={id:string;title:string;body:string};
type Agent={id:string;email:string;online:boolean;working_hours:string};
const tabs=["Unassigned","My Chats","Active Chats","Waiting","Resolved","Tickets","Guest Tickets","Saved Replies","Agent Profile"];
const managers=["SUPER_ADMIN","ADMIN","SUPPORT_MANAGER"];
const api=API_BASE_URL;
const customerStatus=(status:string)=>status==="WAITING"?"Waiting for customer":status==="RESOLVED"||status==="CLOSED"?"Resolved":status==="QUEUED"?"Waiting for support":"Open";

export function SupportWorkspace({staff=false}:{staff?:boolean}){
  const [items,setItems]=useState<Conversation[]>([]),[selected,setSelected]=useState(""),[detail,setDetail]=useState<Detail|null>(null);
  const [online,setOnline]=useState<boolean|null>(null),[error,setError]=useState(""),[body,setBody]=useState(""),[internal,setInternal]=useState(false);
  const [profile,setProfile]=useState<Profile|null>(null),[tab,setTab]=useState("Unassigned"),[available,setAvailable]=useState(false),[busy,setBusy]=useState(false);
  const [customerReady,setCustomerReady]=useState(false);
  const [replies,setReplies]=useState<Reply[]>([]),[agents,setAgents]=useState<Agent[]>([]),[reports,setReports]=useState<Array<{agent_id:string|null;status:string;count:number}>>([]);
  const [attachment,setAttachment]=useState<string|null>(null);
  const draft=useRef(""),nonce=useRef(""),typingAt=useRef(0);
  const isManager=!!profile&&managers.includes(profile.role);

  const refresh=useCallback(async(signal?:AbortSignal)=>{
    if(staff){const availability=await authRequest<{online:boolean}>("/support/availability",{signal});if(signal?.aborted)return;setOnline(availability.online);}
    const rows=await authRequest<Conversation[]>("/support/conversations",{signal});if(signal?.aborted)return;setItems(rows);if(!staff)setCustomerReady(true);
    if(selected){
      const next=await authRequest<Detail>(`/support/conversations/${selected}`,{signal});if(signal?.aborted)return;setDetail(next);
      await authRequest(`/support/conversations/${selected}/activity`,{method:"POST",signal,body:JSON.stringify({typing:!!draft.current})});
    }
  },[selected,staff]);

  useEffect(()=>{
    let active=true;
    const cid=new URLSearchParams(window.location.search).get("conversation");if(cid)setSelected(cid);
    if(staff)authRequest<Profile>("/admin/auth/me").then(value=>{if(active)setProfile(value);}).catch(()=>{if(active)setError("Sign in with your invited support account.");});
    return ()=>{active=false;};
  },[staff]);

  useEffect(()=>{
    let stopped=false,timer:ReturnType<typeof setTimeout>;const controller=new AbortController();
    async function poll(){let unauthenticated=false;try{await refresh(controller.signal);if(!stopped)setError("");}catch(reason){if(!stopped){setDetail(null);unauthenticated=!staff&&reason instanceof ApiError&&reason.status===401;setError(unauthenticated?"Sign in to view your private support requests.":"We couldn't load support requests right now.");}}finally{if(!stopped&&!unauthenticated)timer=setTimeout(poll,staff?3000:15000);}}
    void poll();return ()=>{stopped=true;controller.abort();clearTimeout(timer);};
  },[refresh,staff]);

  useEffect(()=>{
    if(!staff||!profile)return;
    const heartbeat=()=>authRequest<Profile>("/support/presence",{method:"POST",body:JSON.stringify({available})}).then(value=>setProfile(value)).catch(()=>setError("Staff presence could not be updated."));
    void heartbeat();const timer=setInterval(heartbeat,20000);return ()=>clearInterval(timer);
  },[staff,profile?.id,available]); // eslint-disable-line react-hooks/exhaustive-deps

  async function run(action:()=>Promise<unknown>){setBusy(true);setError("");try{await action();await refresh();}catch(reason){setError((reason as Error).message);}finally{setBusy(false);}}
  async function chooseTab(value:string){setTab(value);setSelected("");setDetail(null);try{if(value==="Saved Replies")setReplies(await authRequest("/support/replies"));if(value==="Team queues")setAgents(await authRequest("/support/team"));if(value==="Performance")setReports(await authRequest("/support/reports"));}catch(reason){setError((reason as Error).message);}}
  function select(row:Conversation){setSelected(row.id);setDetail(null);setBody("");draft.current="";nonce.current="";setAttachment(null);}
  async function open(event:FormEvent<HTMLFormElement>){event.preventDefault();const form=event.currentTarget;await run(async()=>{const data=Object.fromEntries(new FormData(form));const result=await authRequest<Conversation>("/support/conversations",{method:"POST",body:JSON.stringify(data)});setSelected(result.id);form.reset();});}
  async function send(event:FormEvent){event.preventDefault();if(!nonce.current)nonce.current=crypto.randomUUID();await run(async()=>{await authRequest(`/support/conversations/${selected}/messages`,{method:"POST",body:JSON.stringify({body,internal:staff&&internal,nonce:nonce.current,attachment_id:attachment})});setBody("");draft.current="";nonce.current="";setAttachment(null);});}
  async function update(values:Record<string,unknown>){await run(()=>authRequest(`/support/conversations/${selected}`,{method:"PATCH",body:JSON.stringify(values)}));}
  async function download(url:string){try{const response=await fetch(new URL(url,new URL(api).origin),{credentials:"include"});if(!response.ok)throw new Error("Attachment unavailable");const blob=URL.createObjectURL(await response.blob()),link=document.createElement("a");link.href=blob;link.download="support-attachment";link.click();setTimeout(()=>URL.revokeObjectURL(blob),1000);}catch(reason){setError((reason as Error).message);}}
  const filtered=items.filter(row=>!staff||tab==="Tickets"&&row.ticket||tab==="Unassigned"&&!row.assigned_to&&!['RESOLVED','CLOSED'].includes(row.status)||tab==="My Chats"&&row.assigned_to===profile?.id||tab==="Active Chats"&&["ASSIGNED","ACTIVE"].includes(row.status)||tab==="Waiting"&&row.status==="WAITING"||tab==="Resolved"&&["RESOLVED","CLOSED"].includes(row.status)||tab==="Escalations"&&row.status==="ESCALATED"||tab==="Team queues");

  return <main className="wrap section support-page"><header className="section-heading"><div><span className="kicker">Printezy.shop</span><h1>{staff?"Support workspace":"My Support Requests"}</h1>{staff?<p role="status">{online===null?"Checking availability…":online?"Support staff are online. Join the queue for assistance.":"Currently offline. Requests will be saved as tickets."}</p>:<p>Your private conversations with Printezy support.</p>}</div><Link href={staff?"/support/login":"/help"}>{staff?"Staff sign-in":"Help Center"}</Link></header>
    {error&&<div role="alert" className="account-message">{error} {staff?<button type="button" onClick={()=>void refresh().catch(()=>setError("We couldn't load support requests right now."))}>Try again</button>:<><Link href="/account/login">Sign in</Link> <button type="button" onClick={()=>void refresh().then(()=>setError("")).catch(()=>setError("We couldn't load support requests right now."))}>Try again</button></>}</div>}
    {staff?<><div className="support-toolbar"><label><input type="checkbox" checked={available} onChange={e=>setAvailable(e.target.checked)}/>Available for chats</label><NotificationCenter/><button className="btn btn-secondary" onClick={()=>void run(async()=>{await authRequest("/support/presence",{method:"POST",body:JSON.stringify({available:false})});await authRequest("/admin/auth/logout",{method:"POST"});clearCsrf();window.location.assign("/support/login");})}>Sign out</button></div><nav className="support-tabs" aria-label="Support queues">{[...tabs,...(isManager?["Team queues","Escalations","Performance"]:[])].map(value=><button className={tab===value?"active":""} key={value} onClick={()=>void chooseTab(value)}>{value}</button>)}</nav></>:<><p>Browse answers in the <Link href="/help">Help Center</Link> before opening a new request.</p>{customerReady&&<details className="account-panel"><summary>Start a new private request</summary><form className="auth-form" onSubmit={open}><label>Subject<input name="subject" className="field" minLength={3} maxLength={160} required/></label><label className="full">Describe the problem<textarea name="body" className="field" maxLength={4000} required/></label><button className="btn btn-primary" disabled={busy}>Send request</button></form></details>}</>}
    {staff&&tab==="Guest Tickets"?<GuestTickets manager={isManager}/>:null}
    {staff&&tab==="Agent Profile"?<section className="account-panel"><h2>Agent Profile</h2><p>{profile?.email}</p><p>{profile?.role}</p><p>Working hours: {profile?.working_hours??"Not configured"}</p><p>Availability is based on your active session and the switch above. Closing this page expires presence within one minute.</p></section>:null}
    {staff&&tab==="Saved Replies"?<section className="account-panel"><form className="auth-form" onSubmit={event=>{event.preventDefault();const form=event.currentTarget;void run(async()=>{await authRequest("/support/replies",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(form)))});setReplies(await authRequest("/support/replies"));form.reset();});}}><label>Title<input className="field" name="title" maxLength={100} required/></label><label>Reply<textarea className="field" name="body" maxLength={4000} required/></label><button className="btn btn-primary">Save reply</button></form>{replies.map(reply=><article key={reply.id}><h3>{reply.title}</h3><p>{reply.body}</p><button onClick={()=>void run(async()=>{await authRequest(`/support/replies/${reply.id}`,{method:"DELETE"});setReplies(await authRequest("/support/replies"));})}>Delete reply</button></article>)}</section>:null}
    {isManager&&tab==="Team queues"?<section className="staff-grid">{agents.map(agent=><article className="account-panel" key={agent.id}><h3>{agent.email}</h3><p>{agent.online?"Online":"Offline"}</p><p>{agent.working_hours}</p><form onSubmit={event=>{event.preventDefault();const form=event.currentTarget;void run(()=>authRequest(`/support/team/${agent.id}/hours`,{method:"PUT",body:JSON.stringify(Object.fromEntries(new FormData(form)))}).then(()=>chooseTab("Team queues")));}}><label>Working hours (include timezone)<input className="field" name="working_hours" defaultValue={agent.working_hours} minLength={3} maxLength={500}/></label><button className="btn btn-secondary">Save hours</button></form></article>)}</section>:null}
    {isManager&&tab==="Performance"?<section className="account-panel"><h2>Conversation totals by agent and current status</h2>{reports.length?reports.map((report,i)=><p key={i}>{report.agent_id??"Unassigned"} · {report.status}: {report.count}</p>):<p>No support activity yet.</p>}</section>:null}
    {(staff?!["Saved Replies","Agent Profile","Performance","Guest Tickets"].includes(tab):customerReady)?<div className="support-layout"><aside className="support-list" aria-label="Conversations"><h2>{staff?tab:"Your conversations"}</h2>{filtered.length===0?<p>No conversations in this queue.</p>:filtered.map(row=><article key={row.id}><button className={selected===row.id?"active":""} onClick={()=>select(row)}><strong>{row.subject}</strong><small>{staff?row.status:customerStatus(row.status)}{staff?` · ${row.priority}`:""}{row.ticket?" · Ticket":""}</small></button>{staff&&!row.assigned_to&&!['RESOLVED','CLOSED'].includes(row.status)?<button className="btn btn-secondary" disabled={busy} onClick={()=>void run(async()=>{await authRequest(`/support/conversations/${row.id}/claim`,{method:"POST"});select(row);})}>Accept chat</button>:null}</article>)}</aside>
    <section className="support-chat" aria-label="Conversation history">{!detail?<p>Select a conversation{staff?" or accept an unassigned chat":""}.</p>:<><header><h2>{detail.subject}</h2><small>{staff?`${detail.status} · ${detail.online?"Online":"Offline"}`:customerStatus(detail.status)}</small></header>
      {staff?<details><summary>Ticket controls</summary><div className="support-toolbar"><label>Status<select className="field" value={detail.status} onChange={e=>void update({status:e.target.value})}>{["ASSIGNED","ACTIVE","WAITING","ESCALATED","RESOLVED","CLOSED",...(isManager?["QUEUED"]:[])].map(value=><option key={value}>{value}</option>)}</select></label><label>Category<select className="field" value={detail.category} onChange={e=>void update({category:e.target.value})}>{["GENERAL","ORDER","PAYMENT","DESIGN","DELIVERY"].map(value=><option key={value}>{value}</option>)}</select></label><label>Priority<select className="field" value={detail.priority} onChange={e=>void update({priority:e.target.value})}>{["LOW","NORMAL","HIGH","URGENT"].map(value=><option key={value}>{value}</option>)}</select></label><button className="btn btn-secondary" onClick={()=>void update({ticket:true})}>Create ticket</button>{isManager?<label>Assign to agent<select className="field" value={detail.assigned_to??""} onFocus={()=>void authRequest<Agent[]>("/support/team").then(setAgents).catch(e=>setError(e.message))} onChange={e=>void update({assigned_to:e.target.value||null,status:e.target.value?"ASSIGNED":"QUEUED"})}><option value="">Unassigned</option>{agents.map(agent=><option key={agent.id} value={agent.id}>{agent.email}</option>)}</select></label>:null}</div></details>:null}
      <div className="support-messages" role="log" aria-live="polite" aria-label="Messages">{detail.messages.map(message=><article key={message.id} className={`${message.mine?"mine":"theirs"} ${message.internal?"internal":""}`}><small>{message.internal?"Internal note · ":""}{message.mine?"You":"Participant"}</small><p>{message.body}</p>{message.attachment_url?<button onClick={()=>void download(message.attachment_url!)}>Download attachment</button>:null}<small><time dateTime={message.created_at}>{new Date(message.created_at).toLocaleString()}</time>{message.mine?message.read?" · Read":" · Sent":""}</small></article>)}</div><p role="status">{detail.typing?"Participant is typing…":""}</p>
      {!["RESOLVED","CLOSED"].includes(detail.status)?<form className="support-composer" onSubmit={send}>{staff?<div className="support-toolbar"><label><input type="checkbox" checked={internal} onChange={e=>setInternal(e.target.checked)}/>Internal note</label><select className="field" aria-label="Insert saved reply" defaultValue="" onFocus={()=>void authRequest<Reply[]>("/support/replies").then(setReplies).catch(e=>setError(e.message))} onChange={e=>{setBody(e.target.value);draft.current=e.target.value;nonce.current="";}}><option value="">Insert saved reply</option>{replies.map(reply=><option value={reply.body} key={reply.id}>{reply.title}</option>)}</select></div>:null}<label>Message<textarea className="field" required maxLength={4000} value={body} onChange={e=>{setBody(e.target.value);draft.current=e.target.value;nonce.current="";if(Date.now()-typingAt.current>2000){typingAt.current=Date.now();void authRequest(`/support/conversations/${selected}/activity`,{method:"POST",body:JSON.stringify({typing:!!e.target.value})}).catch(()=>{});}}}/></label><label>Attach PNG, JPG or PDF (20 MB max)<input type="file" accept="image/png,image/jpeg,application/pdf" disabled={busy} onChange={event=>{const file=event.target.files?.[0];if(file)void run(async()=>{const form=new FormData();form.append("file",file);const result=await authRequest<{id:string}>(`/support/conversations/${selected}/attachments`,{method:"POST",body:form});setAttachment(result.id);});}}/></label>{attachment?<p>Attachment ready. Send your message to share it.</p>:null}<button className="btn btn-primary" disabled={busy}>Send message</button></form>:<p>This conversation is resolved or closed. A support manager can reopen it; you can also start a new request.</p>}
    </>}</section></div>:null}
  </main>;
}
