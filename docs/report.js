"use strict";
const el=id=>document.getElementById(id);
const labels={all:"All checks",fail:"Fix file",review:"Inspect file",crop:"Check crop",pass:"On canvas"};
const placements=["facebook-feed","facebook-stories","facebook-reels","instagram-feed","instagram-stories","instagram-reels"];
const friendly=s=>s.split("-").map(x=>x[0].toUpperCase()+x.slice(1)).join(" ");
let rows=[],filter="all",version=0;
function parse(r){
  if(!r || typeof r.file!=="string" || !r.file.trim() || r.file.length>512 || !placements.includes(r.placement) || !["PASS","FAIL","REVIEW"].includes(r.check))throw Error();
  const canvas=r.placement.endsWith("-feed")?"1440x1800":"1440x2560";
  const known=[r.width,r.height].every(v=>Number.isInteger(v)&&v>0);
  if(canvas!==r.recommended_canvas || (r.check==="PASS"&&(!known||r.matches_canvas!==([r.width,r.height].join("x")===canvas))))throw Error();
  const kind=r.check==="PASS"?(r.matches_canvas?"pass":"crop"):r.check.toLowerCase();
  const note=kind==="fail"?r.technical_issues:kind==="review"?r.file_note:"";
  if(["fail","review"].includes(kind)&&(!note||typeof note!=="string"||note.length>500))throw Error();
  const suggestion=kind==="pass"?"Preview the final layout in Meta.":kind==="crop"?"Passes file checks. Preview the crop or export at "+canvas.replace("x"," × ")+".":kind==="review"?note+". Check the original export.":note+". Re-export at "+canvas.replace("x"," × ")+".";
  return {file:r.file,size:known?r.width+" × "+r.height:"Size unavailable",placement:r.placement,kind,suggestion};
}
function add(tag,parent,text){
  const node=document.createElement(tag);node.textContent=text;parent.appendChild(node);return node;
}
function draw(){
  const p=el("placement").value;
  const scope=rows.filter(r=>p==="all"||r.placement===p);
  const matches=scope.filter(r=>filter==="all"||r.kind===filter);
  for(const btn of el("filters").children){
    btn.setAttribute("aria-pressed",String(btn.value===filter));
    btn.querySelector("span").textContent=btn.value==="all"?scope.length:scope.filter(x=>x.kind===btn.value).length;
  }
  el("results").replaceChildren();
  for(const row of matches){
    const tr=add("tr",el("results"),"");
    add("span",add("td",tr,row.file),row.size);
    add("td",tr,friendly(row.placement));
    add("em",add("td",tr,""),labels[row.kind]).className=row.kind;
    add("td",tr,row.suggestion);
  }
  el("count").textContent="Showing "+matches.length+" of "+rows.length+" file and placement checks";
  el("empty").hidden=matches.length>0;
}
function loadReport(data,source){
  if(!Array.isArray(data)||!data.length||data.length>2000)throw Error();
  const next=data.map(parse);
  rows=next;filter="all";
  el("placement").replaceChildren(new Option("All placements","all"),...[...new Set(rows.map(x=>x.placement))].map(x=>new Option(friendly(x),x)));
  el("error").textContent="";el("mode").textContent=source;
  draw();
}
function sample(){
 version++;
 loadReport([
 {file:"feed.jpg",width:1080,height:1350,placement:"instagram-feed",recommended_canvas:"1440x1800",check:"PASS",matches_canvas:false},
 {file:"story.jpg",width:1440,height:2560,placement:"instagram-feed",recommended_canvas:"1440x1800",check:"FAIL",technical_issues:"Ratio outside 4:5 to 191:100"},
 {file:"story.jpg",width:1440,height:2560,placement:"facebook-stories",recommended_canvas:"1440x2560",check:"PASS",matches_canvas:true},
 {file:"banner.png",placement:"facebook-stories",recommended_canvas:"1440x2560",check:"REVIEW",file_note:"Could not decode the image"}],"Sample report");
}
for(const [key,name] of Object.entries(labels)){
 const b=add("button",el("filters"),name);b.value=key;add("span",b,"");
 b.onclick=()=>{filter=key;draw()};
}
el("placement").onchange=draw;
el("reset").onclick=sample;
el("print").onclick=()=>window.print();
el("file").onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 const current=++version;e.target.value="";
 try{
  if(file.size>5000000)throw Error();
  const text=await file.text();if(current!==version)return;
  loadReport(JSON.parse(text),"Your report");
 }catch{if(current===version)el("error").textContent="Couldn’t read this report. The previous view is still shown. Use Creative Check JSON up to 5 MB and 2,000 rows."}
};
sample();
