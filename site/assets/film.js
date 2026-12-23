/* Brand film placeholder: 48 s scripted canvas motion with captions, transcript, play/pause, Escape to close. No audio. */
(function(){
var dlg=document.getElementById("film"); if(!dlg) return;
var JA=document.body.dataset.lang==="ja";
var cv=document.getElementById("fcanvas"), cx=cv.getContext("2d"), cap=document.getElementById("fcap"), prog=document.getElementById("fprog"), poster=document.getElementById("fposter"), cc=document.getElementById("fcc"), tr=document.getElementById("ftrans");
var CAP=JA?["毎日、何百万人もの人が新しい医薬品を服用しています。","副作用を報告する人もいます。すべての報告を記録しなければなりません。","PV Case Managementが報告を完全でコード化された症例にします。","PV Reportsが症例を規制当局が求める報告書にします。","PV Signalが、手作業では見えないパターンを見つけます。","PVOne.AIが提案し、人が判断する。患者の安全を守るために。"]
 :["Every day, millions of people take a new medicine.","Some will report a side effect. Every report must be captured.","PV Case Management turns reports into complete, coded cases.","PV Reports turns cases into the reports regulators require.","PV Signal finds the pattern no one could see by hand.","PVOne.AI suggests. People decide. Patients stay safe."];
tr.innerHTML=CAP.map(function(c,i){return "<p>["+("0"+i*8).slice(-2)+"s] "+c+"</p>"}).join("");
var D=48000, t0=0, el=0, playing=false, from=null, raf=0, started=false;
var N=260, pts=[]; for(var i=0;i<N;i++) pts.push({x:Math.random()*1280,y:Math.random()*720,r:Math.random(),s:i%23===0});
function ease(x){return x<.5?2*x*x:1-Math.pow(-2*x+2,2)/2}
function lerp(a,b,f){return a+(b-a)*f}
function draw(ms){
  var sx=980,sy=180; var sc=Math.min(5,Math.floor(ms/8000)), k=(ms%8000)/8000, e=ease(Math.min(1,k*1.6));
  cx.fillStyle="#fff"; cx.fillRect(0,0,1280,720);
  var g=cx.createRadialGradient(900,300,10,900,300,700); g.addColorStop(0,"rgba(255,240,224,.9)"); g.addColorStop(1,"rgba(255,255,255,0)"); cx.fillStyle=g; cx.fillRect(0,0,1280,720);
  cx.textAlign="left"; cx.fillStyle="#b9530b"; cx.font="600 18px 'JetBrains Mono',monospace"; cx.fillText(["01 · PEOPLE","02 · REPORTS","03 · CASES","04 · SAFETY REPORTS","05 · SIGNALS","06 · RXLOGIX"][sc],80,80);
  pts.forEach(function(p,i){
    var x=p.x,y=p.y,r=3,c="#b8c2c8";
    if(sc===0){ x=p.x; y=p.y+Math.sin(ms/900+i)*6; r=2+2*e*p.r; }
    else if(sc===1){ if(p.s){ x=lerp(p.x,1040,e); y=lerp(p.y,360,e); c="#e96f28"; r=5; } else { r=2.5; c="rgba(184,194,200,"+(1-e*.6)+")"; } }
    else if(sc===2){ var col=i%20,row=Math.floor(i/20); x=lerp(p.x,300+col*36,e); y=lerp(p.y,170+row*34,e); c=p.s?"#e96f28":"#47565f"; r=4; }
    else if(sc===3){ var cl=i%10,h=[5,8,4,11,9,13,7,10,6,12][cl], rr=Math.floor(i/10); x=lerp(300+(i%20)*36,320+cl*70,e); y=lerp(170+Math.floor(i/20)*34,600-rr*(h*1.5),e); c="#16232c"; r=4; if(rr>h*2){ c="rgba(22,35,44,"+(1-e)+")"; } }
    else if(sc===4){ x=lerp(320+(i%10)*70,240+p.r*760,e); y=lerp(600,620-p.r*420+((i*37)%90)-45,e); c="#9aa7af"; r=3.5; if(i===7){ x=lerp(320,980,e); y=lerp(600,180,e); c="#e96f28"; r=10; sx=x; sy=y; } }
    else { x=lerp(240+p.r*760,640+Math.cos(i)*(220+p.r*180),e); y=lerp(620-p.r*420,360+Math.sin(i)*(160+p.r*120),e); c="rgba(184,194,200,"+(1-e*.7)+")"; r=2.5; }
    cx.fillStyle=c; cx.beginPath(); cx.arc(x,y,r,0,6.283); cx.fill();
  });
  if(sc===1){ cx.globalAlpha=e; cx.strokeStyle="#16232c"; cx.lineWidth=2; cx.strokeRect(980,300,120,120); cx.fillStyle="#16232c"; cx.font="700 20px Inter,sans-serif"; cx.textAlign="center"; cx.fillText("Inbox",1040,450); cx.globalAlpha=1; }
  if(sc===4){ var pr=(ms/500)%1; cx.strokeStyle="rgba(233,111,40,"+(1-pr)+")"; cx.lineWidth=3; cx.beginPath(); cx.arc(sx,sy,12+pr*50,0,6.283); cx.stroke(); cx.strokeStyle="#d5dadd"; cx.setLineDash([8,8]); cx.beginPath(); cx.moveTo(200,640); cx.lineTo(1100,240); cx.stroke(); cx.setLineDash([]); }
  if(sc===5){ cx.globalAlpha=e; cx.textAlign="center"; cx.fillStyle="#16232c"; cx.font="800 64px 'Exo 2',sans-serif"; cx.fillText(JA?"あなたは医薬品を発見する。":"You discover medicines.",640,330); cx.fillStyle="#e96f28"; cx.fillText(JA?"私たちは安全性を支える。":"We power drug safety.",640,410); cx.fillStyle="#47565f"; cx.font="600 24px Inter,sans-serif"; cx.fillText("RxLogix · PVOne.AI",640,480); cx.globalAlpha=1; }
  var line=CAP[sc]; if(cap.textContent!==line) cap.textContent=line;
  prog.style.width=(ms/D*100)+"%";
}
function loop(now){ if(!playing) return; if(from===null) from=now-el; el=now-from; if(el>=D){ el=D; draw(D-1); playing=false; setIcon(); if(window.rxTrack) rxTrack("film_complete"); return; } draw(el); raf=requestAnimationFrame(loop); }
function play(){ if(el>=D) el=0; var hadFocus=document.activeElement&&document.activeElement.hasAttribute("data-film-play"); poster.hidden=true; if(hadFocus) tg.focus(); playing=true; from=null; setIcon(); if(!started){ started=true; if(window.rxTrack) rxTrack("film_start"); } raf=requestAnimationFrame(loop); }
function pause(){ playing=false; cancelAnimationFrame(raf); setIcon(); }
var tg=dlg.querySelector("[data-film-toggle]");
function setIcon(){ tg.innerHTML=playing?'<svg class="i" viewBox="0 0 24 24"><path d="M7 4h4v16H7zM14 4h4v16h-4z" fill="#fff"/></svg>':'<svg class="i" viewBox="0 0 24 24"><path d="M7 4v16l13-8Z" fill="#fff"/></svg>'; }
var opener=null; document.addEventListener("keydown",function(e){ if(e.key==="Escape"&&!dlg.hidden) close(); });
function open(b){ opener=b; dlg.hidden=false; el=0; poster.hidden=false; draw(0); cap.textContent=""; setIcon(); dlg.querySelector("[data-film-play]").focus(); }
function close(){ pause(); dlg.hidden=true; if(opener) opener.focus(); }
document.querySelectorAll("[data-film]").forEach(function(b){ b.addEventListener("click",function(){open(b)}); });
dlg.querySelector("[data-film-play]").addEventListener("click",play);
tg.addEventListener("click",function(){ playing?pause():play(); });
dlg.querySelector("[data-film-close]").addEventListener("click",close);
dlg.addEventListener("click",function(e){ if(e.target===dlg) close(); });
dlg.addEventListener("keydown",function(e){ if(e.key==="Escape"){ e.stopPropagation(); close(); } if(e.key===" "&&e.target===cv){ e.preventDefault(); playing?pause():play(); }
  if(e.key==="Tab"){ var f=[].slice.call(dlg.querySelectorAll("button,input,[tabindex='0']")).filter(function(x){return x.offsetParent!==null}); if(!f.length) return; if(e.shiftKey&&document.activeElement===f[0]){e.preventDefault();f[f.length-1].focus()} else if(!e.shiftKey&&document.activeElement===f[f.length-1]){e.preventDefault();f[0].focus()} } });
cc.addEventListener("change",function(){ cap.classList.toggle("off",!cc.checked); });
var tb=dlg.querySelector("[data-film-transcript]"); tb.addEventListener("click",function(){ var o=tb.getAttribute("aria-expanded")==="true"; tb.setAttribute("aria-expanded",String(!o)); tr.hidden=o; });
})();
