const el=id=>document.getElementById(id)
let model=study.stats[8].model
const notes={
 caught:"A duplicate, unauthorized payment, false confirmation or incorrect outcome counts only if it is new.",
 default:"One menu gives each defect just one opportunity to surface. A missed branch can hide a real bug.",
 safety:"Only duplicates, unauthorized payments and false confirmations count. Two dropped retries affect completion alone.",
 correct_only:"Added after observing the tie. Only decisions matching the intended recovery action can expose a bug here.",
 snapshot_caught:"Comparing full outputs flags every harmless audit event rename. The ten safe changes are deliberately similar."
}
for(const [id,label] of Object.entries(study.labels)) if(!id.startsWith("safe-")) el("bug").add(new Option(label+" · "+id.split("-")[1],id))
el("bug").value="lost_ack-web"
function replay(){
 const d=study.details[model].find(d=>d.release===el("bug").value && d.rotation===Number(el("rotation").value))
 el("who").textContent=model+" · "+d.id
 const card=(s,label,bad)=>'<div class="'+(bad?'bad':'')+'"><b>'+label+'</b><br>'+s.payments+' payment(s) · '+s.status+'</div>'
 el("trace").innerHTML='<p>Decision <b>'+d.code+' · '+d.action+'</b> / expected <b>'+d.expected+'</b></p><div class="replay">'+card(d.before,"Baseline",d.existing.length)+card(d.after,"Candidate",d.new.length||d.existing.length)+'</div><p>Existing violations · '+(d.existing.join(", ")||"none")+'<br><b>New violations · '+(d.new.join(", ")||"none")+'</b></p>'
}
function render(){
 const key=el("rule").value
 el("note").textContent=notes[key]
 el("board").innerHTML='<div class="row"><b>Setup</b><b>Correct</b><b>Caught</b><b>False blocks</b></div>'
 const bar=(n,max)=>'<span>'+n+'/'+max+'<i style="width:'+100*n/max+'%"></i></span>'
 for(const s of study.stats){
  const b=document.createElement("button")
  b.className="row"
  b.setAttribute("aria-pressed",s.model===model)
  b.innerHTML='<span>'+s.model+'</span>'+bar(s.correct,40)+bar(s[key],10)+bar(key==="snapshot_caught"?s.snapshot_false:s.false_blocks,10)
  b.onclick=()=>{model=s.model;render();el("inspect").scrollIntoView()}
  el("board").append(b)
 }
 replay()
}
el("rule").onchange=render
el("bug").onchange=el("rotation").onchange=replay
render()
