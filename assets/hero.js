/* Hero: scattered reports → cases → reports → one signal. Canvas 2D, pauses offscreen, static under reduced motion. */
(function(){
var cv=document.getElementById("hcanvas"); if(!cv) return;
var cx=cv.getContext("2d"), dpr=Math.min(window.devicePixelRatio||1,2), W=0,H=0, P=[], RM=matchMedia("(prefers-reduced-motion: reduce)").matches;
var lab=document.body.dataset.lang==="ja"?["01 症例","02 報告","03 シグナル"]:["01 CASES","02 REPORTS","03 SIGNALS"];
var X0,L1,L2,L3,yTop,yBot,mob=false, pulses=[], t=0, running=true, last=0;
function size(){ var r=cv.getBoundingClientRect(); W=r.width; H=r.height; cv.width=W*dpr; cv.height=H*dpr; cx.setTransform(dpr,0,0,dpr,0,0);
  mob=W<760; X0=mob?0:W*.44; L1=X0+(W-X0)*.34; L2=X0+(W-X0)*.6; L3=X0+(W-X0)*.84; yTop=H*(mob?.52:.2); yBot=H*(mob?.95:.82);
  var n=Math.round((W-X0)*(yBot-yTop)/(mob?520:330)); P=[]; for(var i=0;i<n;i++) P.push(spawn(true)); [L3-30,L3+((W-L3)*.35)].forEach(function(x0){ var q=spawn(true); q.s=true; q.x=x0; q.y=lanes(5,.25+Math.random()*.5); q.a=1; P.push(q); }); }
function spawn(any){ var x=any?X0+Math.random()*(W-X0):X0-10-Math.random()*40; return {x:x,y:yTop+Math.random()*(yBot-yTop),v:.45+Math.random()*.55,ph:Math.random()*6.28,s:Math.random()<.008,a:0,lane:Math.random(),done:false}; }
function lanes(k,u){ var c=(yTop+yBot)/2, span=(yBot-yTop)*(k===9?.86:.42); var i=Math.round(u*(k-1)); return c-span/2+span*i/(k-1); }
function lerp(a,b,f){return a+(b-a)*f}
function glass(x,label){
  var g=cx.createLinearGradient(x-18,0,x+18,0); g.addColorStop(0,"rgba(247,148,29,0)"); g.addColorStop(.5,"rgba(247,148,29,.10)"); g.addColorStop(1,"rgba(247,148,29,0)");
  cx.fillStyle=g; cx.fillRect(x-18,yTop-24,36,yBot-yTop+48);
  cx.strokeStyle="rgba(233,111,40,.35)"; cx.setLineDash([3,5]); cx.beginPath(); cx.moveTo(x,yTop-24); cx.lineTo(x,yBot+24); cx.stroke(); cx.setLineDash([]);
  cx.font="600 11px 'JetBrains Mono',monospace"; cx.fillStyle="#b9530b"; cx.textAlign="center"; cx.fillText(label,x,yTop-34);
}
function card(x,y,a){
  var w=172,h=54; x=Math.min(x,W-w-14); cx.globalAlpha=a; cx.shadowColor="rgba(22,35,44,.18)"; cx.shadowBlur=18; cx.shadowOffsetY=6;
  cx.fillStyle="#fff"; cx.beginPath(); cx.roundRect?cx.roundRect(x,y,w,h,10):cx.rect(x,y,w,h); cx.fill(); cx.shadowColor="transparent";
  cx.fillStyle="#e96f28"; cx.beginPath(); cx.arc(x+16,y+18,4,0,7); cx.fill();
  cx.textAlign="left"; cx.fillStyle="#16232c"; cx.font="700 12.5px Inter,sans-serif"; cx.fillText(document.body.dataset.lang==="ja"?"シグナルを検出":"Signal detected",x+28,y+22);
  cx.fillStyle="#5f6e77"; cx.font="500 11px 'JetBrains Mono',monospace"; cx.fillText("EBGM 3.1 · 23 cases",x+16,y+41); cx.globalAlpha=1;
}
function frame(now){
  if(!running) return; var dt=Math.min(2,(now-last)/16.7||1); last=now; t+=dt;
  cx.clearRect(0,0,W,H); if(Math.floor(t/170)!==Math.floor((t-dt)/170)){ var sp0=spawn(false); sp0.s=true; sp0.x=L2+4; sp0.y=lanes(5,sp0.lane); sp0.a=1; P.push(sp0); if(P.length>2400) P.shift(); }
  if(!mob){ glass(L1,lab[0]); glass(L2,lab[1]); glass(L3,lab[2]); } else { glass(L1,lab[0]); glass(L2,lab[1]); glass(L3,lab[2]); }
  for(var i=0;i<P.length;i++){ var p=P[i];
    var sp=p.s&&p.x>L3?.25:1; p.x+=p.v*dt*sp*(mob?.8:1); p.a=Math.min(1,p.a+.02*dt);
    var col,r=1.7,al=p.a;
    if(p.x<L1){ p.y+=Math.sin(t*.03+p.ph)*.35*dt; col="184,194,200"; r=1.6; }
    else if(p.x<L2){ var ty=lanes(9,p.lane); p.y=lerp(p.y,ty,.06*dt); col="71,86,95"; r=1.8; }
    else if(p.x<L3){ var ty2=lanes(5,p.lane); p.y=lerp(p.y,ty2,.05*dt); col=p.s?"233,111,40":"22,35,44"; r=p.s?3:2; }
    else { if(p.s){ col="233,111,40"; r=4.2; if(!p.done){ p.done=true; pulses.push({x:p.x,y:p.y,t:0}); } } else { col="22,35,44"; al=p.a*Math.max(0,1-(p.x-L3)/((W-L3)*.6)); r=2; } }
    if(p.x>W+10||(!p.s&&p.x>L3&&al<=0)){ P[i]=spawn(false); continue; }
    cx.fillStyle="rgba("+col+","+al+")"; cx.beginPath(); cx.arc(p.x,p.y,r,0,6.283); cx.fill();
  }
  for(var j=pulses.length-1;j>=0;j--){ var q=pulses[j]; q.t+=dt; var k=q.t/140; if(k>1){pulses.splice(j,1);continue}
    cx.strokeStyle="rgba(233,111,40,"+(1-k)*.6+")"; cx.lineWidth=2; cx.beginPath(); cx.arc(q.x,q.y,6+k*46,0,6.283); cx.stroke();
    if(!mob && j===pulses.length-1) card(q.x+18,q.y-70,Math.min(1,(1-k)*3)); }
  if(!RM) requestAnimationFrame(frame);
}
size(); addEventListener("resize",function(){ size(); if(RM) still(); });
function still(){ for(var i=0;i<700;i++){ last=0; t+=1; P.forEach(function(p){ p.x+=p.v; if(p.x>W) Object.assign(p,spawn(true)); }); } P.forEach(function(p){p.a=1}); running=true; frame(16.7); P.forEach(function(p){ if(p.s&&p.x>L3) card(p.x+18,p.y-70,1); }); }
if(RM){ still(); return; }
if("IntersectionObserver" in window){ new IntersectionObserver(function(e){ var v=e[0].isIntersecting; if(v&&!running){ running=true; last=performance.now(); requestAnimationFrame(frame);} else if(!v) running=false; }).observe(cv); }
document.addEventListener("visibilitychange",function(){ if(document.hidden) running=false; else if(!running){ running=true; last=performance.now(); requestAnimationFrame(frame);} });
requestAnimationFrame(frame);
})();
