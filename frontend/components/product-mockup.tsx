import type { Product } from "@/lib/types";

export function ProductMockup({ kind, text = "Your name", className = "", textColor }: { kind: Product["preview_kind"]; text?: string; className?: string; textColor?: string }) {
  const word = <span className="mock-word" style={textColor ? {color:textColor} : undefined}>{text || "Your name"}</span>;
  return <div className={`mock ${className}`} aria-label={`${kind} preview`}>
    {kind === "mug" && <div className="mock-mug">{word}</div>}
    {kind === "shirt" && <div className="mock-shirt">{word}</div>}
    {kind === "cap" && <div className="mock-cap">{word}</div>}
    {kind === "id-card" && <div className="mock-id"><div style={{width:34,height:34,borderRadius:"50%",background:"#e6efe8"}}/><span style={{fontSize:7,color:"#7a8d80",marginTop:6}}>STUDENT ID</span><span className="mock-word">{text || "Your name"}</span><span style={{height:2,width:51,background:"#e4ebe5",marginTop:7}}/></div>}
    {kind === "magazine" && <div className="mock-mag" style={{background:"linear-gradient(155deg,#426b59,#aec7a5)"}}><span style={{font:"700 9px Manrope"}}>THE JOURNAL</span><span className="mock-word">Ideas in print</span></div>}
    {kind === "flyer" && <div className="mock-flyer" style={{background:"linear-gradient(145deg,#df8555,#f1b37b)"}}><span style={{font:"800 10px Manrope"}}>MAKE IT</span><span className="mock-word">Memorable</span><span style={{fontSize:6,marginTop:8}}>PRINTED FOR YOU</span></div>}
  </div>;
}
