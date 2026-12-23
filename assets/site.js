/* RxLogix site prototype · shared behaviour (no dependencies) */
(function(){
"use strict";
var $=function(s,r){return (r||document).querySelector(s)}, $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var B=document.body, LANG=B.dataset.lang||"en", JA=LANG==="ja", PRE=JA?"/ja":"";
var RM=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var store={get:function(k,d){try{var v=localStorage.getItem(k);return v===null?d:JSON.parse(v)}catch(e){return d}},set:function(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}}};
var ss={get:function(k){try{return sessionStorage.getItem(k)}catch(e){return null}},set:function(k,v){try{sessionStorage.setItem(k,v)}catch(e){}}};
var M=JA?{req:"入力してください",email:"有効な勤務先メールアドレスを入力してください",sel:"選択してください",sum:"入力内容を確認してください",found:"件",none:"一致する結果はありません",did:"もしかして:",saving:"保存中…"}:{req:"This field is required",email:"Enter a valid work email, like name@company.com",sel:"Select an option",sum:"Please fix the highlighted fields",found:" results",none:"No matches",did:"Did you mean",saving:"Saving…"};

/* ---------- consent + analytics (DEL-11, UTI-03) ---------- */
var consent=store.get("rx_consent",null);
function track(ev,props){
  if(store.get("rx_consent",null)!=="accept") return;          // optional tracking waits for consent
  var log=store.get("rx_ev",[]); var p=props||{};
  log.push({ev:ev,page:location.pathname,t:new Date().toISOString(),ctx:p.ctx||""});   // never field values
  store.set("rx_ev",log.slice(-50)); window.dataLayer=window.dataLayer||[]; window.dataLayer.push({event:ev,page:location.pathname,ctx:p.ctx||""});
}
window.rxTrack=track;
var cbar=$("#cbar");
function showBar(){ if(cbar) cbar.hidden=false; }
if(consent===null) showBar();
$$("[data-consent]").forEach(function(b){b.addEventListener("click",function(){
  var v=b.dataset.consent; if(v==="withdraw"){v="reject"; store.set("rx_ev",[]);} store.set("rx_consent",v); if(cbar) cbar.hidden=true;
  var pa=$("#pref-an"); if(pa) pa.checked=(v==="accept"); var ok=$("#prefok"); if(ok){ok.hidden=false;ok.textContent=v==="accept"?"Analytics allowed.":"Optional tracking off.";}
})});
$$("[data-cookie-open]").forEach(function(b){b.addEventListener("click",function(){ if($("[data-prefs]")){ $("#pref-an").focus(); } else { location.href=PRE+"/privacy/"; } })});
var pa=$("#pref-an"); if(pa){ pa.checked=store.get("rx_consent",null)==="accept"; $("[data-pref-save]").addEventListener("click",function(){ store.set("rx_consent",pa.checked?"accept":"reject"); if(cbar)cbar.hidden=true; var ok=$("#prefok"); ok.hidden=false; ok.textContent="Saved."; }); }
if(B.dataset.kind==="product") track("product_view",{ctx:B.dataset.path});

/* ---------- UTM capture (DEM-05) ---------- */
(function(){var q=new URLSearchParams(location.search),u={};["utm_source","utm_medium","utm_campaign","utm_term","utm_content","cid"].forEach(function(k){if(q.get(k))u[k]=q.get(k)}); if(Object.keys(u).length) ss.set("rx_utm",JSON.stringify(u)); if(!ss.get("rx_landing")) ss.set("rx_landing",location.pathname);})();

/* ---------- header + menus (NAV-01..03) ---------- */
var hdr=$("#hdr");
function onScroll(){ if(hdr) hdr.classList.toggle("sc",scrollY>8); }
addEventListener("scroll",onScroll,{passive:true}); onScroll();
var openBtn=null;
function closeMenu(focus){ if(!openBtn) return; openBtn.setAttribute("aria-expanded","false"); $("#"+openBtn.getAttribute("aria-controls")).hidden=true; if(focus) openBtn.focus(); openBtn=null; }
$$(".nbtn").forEach(function(b){
  b.addEventListener("click",function(e){ e.stopPropagation(); var was=openBtn===b; closeMenu(false); if(!was){ openBtn=b; b.setAttribute("aria-expanded","true"); $("#"+b.getAttribute("aria-controls")).hidden=false; } });
  b.addEventListener("keydown",function(e){ if(e.key==="ArrowDown"&&openBtn===b){ e.preventDefault(); var a=$("#"+b.getAttribute("aria-controls")+" a"); if(a)a.focus(); } });
});
document.addEventListener("click",function(e){ if(openBtn && !e.target.closest(".mpanel")) closeMenu(false); });
document.addEventListener("keydown",function(e){ if(e.key==="Escape"){ if(openBtn) closeMenu(true); closeBurger(true); closeSearch(); closeBio(); } });
$$(".mpanel").forEach(function(p){ p.addEventListener("focusout",function(e){ if(openBtn && !p.contains(e.relatedTarget) && e.relatedTarget!==openBtn && e.relatedTarget && !e.relatedTarget.closest(".mpanel")) closeMenu(false); }); });
var burger=$(".burger"), mnav=$("#mnav");
function closeBurger(f){ if(!burger||burger.getAttribute("aria-expanded")!=="true") return; burger.setAttribute("aria-expanded","false"); mnav.hidden=true; if(f) burger.focus(); }
if(burger) burger.addEventListener("click",function(){ var o=burger.getAttribute("aria-expanded")==="true"; burger.setAttribute("aria-expanded",String(!o)); mnav.hidden=o; });

/* ---------- demo links carry context (HOM-11, PLA-05) ---------- */
$$("a[data-demo]").forEach(function(a){
  var u=new URL(a.getAttribute("href"),location.origin);
  if(!u.searchParams.get("source")) u.searchParams.set("source",location.pathname);
  var m=location.pathname.match(/\/platform\/(pv-[a-z-]+)\//); if(m && !u.searchParams.get("product")) u.searchParams.set("product",m[1]);
  a.setAttribute("href",u.pathname+u.search);
  a.addEventListener("click",function(){ track("demo_start",{ctx:location.pathname}); });
});

/* ---------- search (UTI-01, USA-08) ---------- */
var IDX=null;
function loadIdx(cb){ if(IDX) return cb(IDX); fetch("/assets/search.json").then(function(r){return r.json()}).then(function(j){IDX=j;cb(j)}).catch(function(){IDX=[];cb([])}); }
function norm(s){ return (s||"").toLowerCase().normalize("NFKD").replace(/[^\w\s.+-]/g," ").replace(/\s+/g," ").trim(); }
function lev(a,b){ var m=a.length,n=b.length; if(!m) return n; if(!n) return m; var d=[],i,j; for(i=0;i<=n;i++)d[i]=i; for(i=1;i<=m;i++){var p=d[0];d[0]=i;for(j=1;j<=n;j++){var t=d[j];d[j]=Math.min(d[j]+1,d[j-1]+1,p+(a[i-1]===b[j-1]?0:1));p=t}} return d[n]; }
function search(q){
  q=norm(q); if(!q) return {res:[],sug:null};
  var best={};
  IDX.forEach(function(it){
    var t=norm(it.t), d=norm(it.d), a=norm(it.a), s=0;
    if(a && a===q) s=100; else if(t===q) s=95; else if(a && (a.indexOf(q)===0||q.indexOf(a)===0) && a.length>2) s=70; else if(t.indexOf(q)>-1) s=60; else if(a && a.indexOf(q)>-1) s=50; else if(d.indexOf(q)>-1) s=25;
    else { var toks=q.split(" ").filter(function(x){return x.length>2}); var hit=toks.filter(function(x){return (t+" "+d+" "+a).indexOf(x)>-1}).length; if(toks.length&&hit) s=10*hit/toks.length; }
    if(it.k==="alias" && s) s+=2;
    if(s>0 && (!best[it.u] || best[it.u].s<s)) best[it.u]={s:s,it:it};
  });
  var res=Object.keys(best).map(function(k){return best[k]}).sort(function(x,y){return y.s-x.s}).map(function(x){return x.it});
  var sug=null;
  if(!res.length || (best[res[0].u].s<60)){
    var bd=9; IDX.forEach(function(it){ [it.t,it.a].forEach(function(c){ c=norm(c); if(!c||c.length<3) return; var dd=lev(q,c); if(dd<bd && dd<=Math.max(2,Math.floor(c.length/4)) && dd>0){bd=dd;sug=it;} }); });
  }
  return {res:res.slice(0,12),sug:sug};
}
function L(u){ return PRE+u; }
var srch=$("#srch"), sq=$("#sq"), sres=$("#sres"), lastFocus=null;
function openSearch(){ lastFocus=document.activeElement; srch.hidden=false; sq.value=""; sres.innerHTML='<p class="hint">'+(JA?"例: PVR, aggregate reporting, webinars":"Try: PVR, PVCM, aggregate reporting, webinars")+'</p>'; sq.focus(); loadIdx(function(){}); }
function closeSearch(){ if(srch && !srch.hidden){ srch.hidden=true; if(lastFocus) lastFocus.focus(); } }
$$("[data-search-open]").forEach(function(b){b.addEventListener("click",openSearch)});
$$("[data-search-close]").forEach(function(b){b.addEventListener("click",closeSearch)});
if(srch){ srch.addEventListener("click",function(e){ if(e.target===srch) closeSearch(); });
  sq.addEventListener("input",function(){ loadIdx(function(){ var r=search(sq.value); var h=""; if(r.sug) h+='<a href="'+L(r.sug.u)+'"><b>'+M.did+' '+r.sug.t+'?</b><span>'+r.sug.d+'</span></a>'; r.res.slice(0,7).forEach(function(it){ h+='<a href="'+L(it.u)+'"><b>'+it.t+'</b><span>'+it.d+'</span></a>'; }); sres.innerHTML=h||('<p class="hint">'+M.none+'. <a href="'+L("/contact/")+'">'+(JA?"お問い合わせ":"Contact us")+'</a></p>'); }); });
  srch.addEventListener("keydown",function(e){ if(e.key==="ArrowDown"){ var a=$$("#sres a"); if(a.length){ e.preventDefault(); var i=a.indexOf(document.activeElement); (a[i+1]||a[0]).focus(); } } if(e.key==="ArrowUp"){ var b=$$("#sres a"),j=b.indexOf(document.activeElement); if(j>0){e.preventDefault();b[j-1].focus();} else if(j===0){e.preventDefault();sq.focus();} } });
}
document.addEventListener("keydown",function(e){ if(e.key==="/" && !/input|textarea|select/i.test(document.activeElement.tagName) && srch){ e.preventDefault(); openSearch(); } });
var bs=$("[data-bigsearch]");
if(bs){ var qv=new URLSearchParams(location.search).get("q")||""; $("#bq").value=qv;
  var run=function(q){ loadIdx(function(){ var r=search(q), ol=$("#results"), dy=$("#didyou"), em=$("#sempty"); ol.innerHTML=r.res.map(function(it){return '<li><a href="'+L(it.u)+'">'+it.t+'</a><p>'+it.d+'</p><small>'+location.host+L(it.u)+'</small></li>'}).join("");
    dy.hidden=!r.sug; if(r.sug){ dy.innerHTML=M.did+' <button type="button">'+r.sug.t+'</button>?'; $("button",dy).onclick=function(){ location.href=L(r.sug.u); }; }
    em.hidden=!!r.res.length || !q || !!r.sug; }); };
  if(qv) run(qv);
  bs.addEventListener("submit",function(e){ e.preventDefault(); var q=$("#bq").value; history.replaceState(null,"","?q="+encodeURIComponent(q)); run(q); });
}

/* ---------- generic toggle filters ---------- */
function pressGroup(root,attr,cb){ if(!root) return; var bs=$$("button["+attr+"]",root); bs.forEach(function(b){ b.addEventListener("click",function(){ bs.forEach(function(x){x.setAttribute("aria-pressed",String(x===b))}); cb(b.getAttribute(attr)); }); }); }
// module explorer (PLA-01)
var ex=$("[data-explorer]");
if(ex){ var apply=function(f){ var n=0; $$("#mlist li").forEach(function(li){ var on=f==="all"||li.dataset.g===f; li.hidden=!on; if(on)n++; }); $("#ecount").textContent=n+(JA?" モジュール":" modules"); };
  pressGroup(ex,"data-f",apply); var h=location.hash.replace("#",""); var b0=$('[data-f="'+h+'"]',ex); if(b0) b0.click(); else apply("all"); }
// architecture (PLA-02)
var aw=$("[data-archwrap]");
if(aw){ pressGroup(aw.previousElementSibling,"data-arch",function(g){ aw.classList.toggle("sel",g!=="all"); $$(".agrp",aw).forEach(function(x){x.classList.toggle("on",x.dataset.g===g)}); }); }
// solutions filter (SOL-01)
var sf=$("[data-solfilter]");
if(sf){ var sa=function(){ var v=sf.value,n=0; $$("#dlist li").forEach(function(li){ var on=!v||li.dataset.p.split(" ").indexOf(v)>-1; li.hidden=!on; if(on)n++; }); $("#scount").textContent=n+(JA?" 領域":" domains"); }; sf.addEventListener("change",sa); $("[data-solreset]").addEventListener("click",function(){ sf.value=""; sa(); }); sa(); }
// agents (PVO-02)
var ag=$("[data-agents]");
if(ag){ pressGroup(ag,"data-wf",function(w){ $$("#alist li").forEach(function(li){ li.hidden=!(w==="all"||li.dataset.wf===w); }); });
  $$(".agent").forEach(function(b){ b.addEventListener("click",function(){ var o=b.getAttribute("aria-expanded")==="true"; b.setAttribute("aria-expanded",String(!o)); $("#"+b.getAttribute("aria-controls")).hidden=o; }); }); }
// locations (COM-03)
pressGroup($("[data-locs]"),"data-reg",function(r){ $$("#llist li").forEach(function(li){ li.hidden=!(r==="all"||li.dataset.reg===r); }); });
// releases (VAL-07)
var rf=$("[data-relfilter]"); if(rf) rf.addEventListener("change",function(){ $$("#rlist li").forEach(function(li){ li.hidden=!!rf.value && li.dataset.p!==rf.value; }); });
// QA
var qf=$("[data-qafilter]"); if(qf) qf.addEventListener("change",function(){ $$("#qrows tr").forEach(function(tr){ tr.hidden=!!qf.value && tr.dataset.area!==qf.value; }); });
var evl=$("#evlog"); if(evl){ var lg=store.get("rx_ev",[]); evl.textContent=lg.length?lg.map(function(x){return x.t+"  "+x.ev+"  "+x.page+(x.ctx?"  ("+x.ctx+")":"")}).join("\n"):"No events yet (accept analytics, then browse a product, play the film or submit the demo form)."; }
// careers (COM-04)
var jb=$("[data-jobs]");
if(jb){ var ja=function(){ var l=$("[name=loc]",jb).value,t=$("[name=team]",jb).value,n=0; $$("#jlist li").forEach(function(li){ var on=(!l||li.dataset.loc===l)&&(!t||li.dataset.team===t); li.hidden=!on; if(on)n++; }); $("#jcount").textContent=n+" open roles"; $("#jempty").hidden=n>0; };
  $$("select",jb).forEach(function(s){s.addEventListener("change",ja)}); $("[data-jreset]").addEventListener("click",function(){ $$("select",jb).forEach(function(s){s.value=""}); ja(); }); ja(); }

/* ---------- Interact filters with URL state + scroll restore (RES-01, USA-09) ---------- */
var inf=$("[data-ifilter]");
if(inf){
  var fields=["q","type","product","domain"];
  var readURL=function(){ var p=new URLSearchParams(location.search); fields.forEach(function(f){ inf.elements[f].value=p.get(f)||""; }); };
  var applyI=function(push){ var v={}; fields.forEach(function(f){v[f]=inf.elements[f].value.trim()}); var n=0;
    $$("#ilist li").forEach(function(li){ var tx=li.textContent.toLowerCase(); var on=(!v.type||li.dataset.type===v.type)&&(!v.product||li.dataset.p===v.product)&&(!v.domain||li.dataset.d===v.domain)&&(!v.q||tx.indexOf(v.q.toLowerCase())>-1); li.hidden=!on; if(on)n++; });
    $("#icount").textContent=JA?(n+" 件"):(n+(n===1?" result":" results")); $("#iempty").hidden=n>0;
    var p=new URLSearchParams(); fields.forEach(function(f){ if(v[f]) p.set(f,v[f]); }); var url=location.pathname+(p.toString()?"?"+p:"");
    if(push) history.replaceState({s:scrollY},"",url); };
  readURL(); applyI(false);
  inf.addEventListener("input",function(){applyI(true)}); inf.addEventListener("change",function(){applyI(true)});
  inf.addEventListener("reset",function(){ setTimeout(function(){applyI(true)},0); });
  $("[data-ireset]").addEventListener("click",function(){ inf.reset(); });
  inf.addEventListener("submit",function(e){e.preventDefault()});
  $$("#ilist a").forEach(function(a){ a.addEventListener("click",function(){ ss.set("rx_iscroll",JSON.stringify({u:location.pathname+location.search,y:scrollY,h:a.getAttribute("href")})); }); });
  var sv=ss.get("rx_iscroll"); if(sv){ try{ sv=JSON.parse(sv); if(sv.u===location.pathname+location.search){ requestAnimationFrame(function(){ scrollTo(0,sv.y); var a=$('#ilist a[href="'+sv.h+'"]'); if(a) a.focus({preventScroll:true}); }); } }catch(e){} }
}

/* ---------- stepper ---------- */
$$("[data-stepper]").forEach(function(st){
  var tabs=$$("[role=tab]",st), panels=$$("[role=tabpanel]",st), i=0;
  var go=function(n,f){ i=(n+tabs.length)%tabs.length; tabs.forEach(function(t,k){ t.setAttribute("aria-selected",String(k===i)); t.tabIndex=k===i?0:-1; panels[k].hidden=k!==i; }); if(f) tabs[i].focus(); $("[data-next]",st).textContent=i===tabs.length-1?(JA?"最初から":"Start again"):(JA?"次へ":"Next step"); };
  tabs.forEach(function(t,k){ t.addEventListener("click",function(){go(k)}); t.addEventListener("keydown",function(e){ if(e.key==="ArrowDown"||e.key==="ArrowRight"){e.preventDefault();go(i+1,true)} if(e.key==="ArrowUp"||e.key==="ArrowLeft"){e.preventDefault();go(i-1,true)} }); });
  $("[data-next]",st).addEventListener("click",function(){go(i+1)}); $("[data-prev]",st).addEventListener("click",function(){go(i-1)});
});

/* ---------- calculators (VAL-04, VAL-05) ---------- */
function num(v){ v=String(v).replace(/[, $]/g,""); if(v==="") return NaN; return Number(v); }
function money(n){ return (n<0?"−$":"$")+Math.abs(Math.round(n)).toLocaleString("en-US"); }
var tco=$("[data-tco]");
if(tco){ var calc=function(){ var e=$("#tcoerr"), o=$("#tcoout"), yrs=+tco.querySelector("[name=yrs]:checked").value, v={}; var bad=[];
  ["b1","ba","s1","sa"].forEach(function(k){ var x=num(tco.elements[k].value); v[k]=x; var inv=isNaN(x)||x<0; tco.elements[k].setAttribute("aria-invalid",String(inv)); if(inv) bad.push(k); });
  if(bad.length){ e.textContent="Enter zero or a positive amount in every field."; o.innerHTML=""; return; } e.textContent="";
  var rows="",cb=v.b1,cs=v.s1; for(var y=1;y<=yrs;y++){ cb+=v.ba; cs+=v.sa; rows+="<tr><td>Year "+y+"</td><td>"+money(v.ba+(y===1?v.b1:0))+"</td><td>"+money(v.sa+(y===1?v.s1:0))+"</td><td>"+money(cb)+"</td><td>"+money(cs)+"</td></tr>"; }
  var diff=cb-cs; o.innerHTML="<table><thead><tr><th>Period</th><th>Build (annual)</th><th>Buy (annual)</th><th>Build (cumulative)</th><th>Buy (cumulative)</th></tr></thead><tbody>"+rows+"</tbody></table><p style='margin:14px 0 0;font-weight:700'>"+(diff===0?"No difference over "+yrs+" years.":"Difference over "+yrs+" years: "+money(Math.abs(diff))+" "+(diff>0?"lower to buy":"lower to build")+".")+"</p>"; };
  tco.addEventListener("input",calc); tco.addEventListener("submit",function(e){e.preventDefault()}); calc(); }
var roi=$("[data-roi]");
if(roi){ var rc=function(){ var b=num(roi.elements.ben.value),c=num(roi.elements.cost.value),e=$("#roierr"),o=$("#roiout");
  if(isNaN(b)||isNaN(c)||b<0||c<0){ e.textContent="Enter zero or a positive amount."; o.textContent=""; return; } e.textContent="";
  o.textContent= c===0 ? "ROI unavailable (cost is zero)" : "ROI "+(Math.round((b-c)/c*1000)/10)+"%"; };
  roi.addEventListener("input",rc); roi.addEventListener("submit",function(e){e.preventDefault()}); rc(); }

/* ---------- forms ---------- */
var EM=/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
function validate(form){
  var first=null, errs=[];
  $$("[required]",form).forEach(function(el){
    var v=el.value.trim(), msg="";
    if(!v) msg=el.tagName==="SELECT"?M.sel:M.req; else if(el.type==="email"&&!EM.test(v)) msg=M.email;
    el.setAttribute("aria-invalid",msg?"true":"false");
    var eid=el.getAttribute("aria-describedby"), ep=eid?document.getElementById(eid):null; if(ep) ep.textContent=msg;
    if(msg){ errs.push(msg); if(!first) first=el; }
  });
  return {ok:!first,first:first,errs:errs};
}
function simpleForm(sel,okText){ $$(sel).forEach(function(f){ f.addEventListener("submit",function(e){ e.preventDefault(); var r=validate(f), er=$(".err",f), ok=$(".ok",f); if(!r.ok){ if(er) er.textContent=M.sum; r.first.focus(); return; } if(er) er.textContent=""; if(ok){ ok.hidden=false; if(okText) ok.textContent=okText(f); } $$("input,select,button",f).forEach(function(x){x.disabled=true}); }); }); }
simpleForm("[data-trustreq]"); simpleForm("[data-register]");
simpleForm("[data-partner]",function(f){ return "Thanks. Your inquiry reached the partner team (ref PTN-"+Date.now().toString(36).toUpperCase().slice(-6)+"). This did not create a demo request."; });
$$("[data-book]").forEach(function(b){ b.addEventListener("click",function(){ b.disabled=true; b.nextElementSibling.hidden=false; }); });

/* ---------- demo form (DEM-01..05, USA-10) ---------- */
var df=$("[data-demoform]");
if(df){
  var qp=new URLSearchParams(location.search);
  if(qp.get("product")) df.elements.product.value=qp.get("product");
  if(qp.get("domain")) df.elements.domain.value=qp.get("domain");
  var src=qp.get("source")||document.referrer.replace(location.origin,"")||"direct";
  var busy=false, sim=qp.get("simulate")==="outage", fails=0;
  track("demo_start",{ctx:src});
  $$("input,select",df).forEach(function(el){ el.addEventListener("blur",function(){ if(el.getAttribute("aria-invalid")==="true") validate(df); }); });
  function hashStr(s){ var h=0; for(var i=0;i<s.length;i++){h=(h<<5)-h+s.charCodeAt(i);h|=0} return (h>>>0).toString(36); }
  function save(){
    var f=df.elements, now=new Date();
    var data={first:f.first.value.trim(),last:f.last.value.trim(),email:f.email.value.trim().toLowerCase(),org:f.org.value.trim(),country:f.country.value,product:f.product.value,domain:f.domain.value};
    var key=hashStr(JSON.stringify(data));
    var reqs=store.get("rx_reqs",{});
    if(reqs[key]) return reqs[key];                                   // duplicate: same request, same reference
    if(sim && fails<1){ fails++; throw new Error("storage"); }        // simulated storage failure
    var ref="RX-"+now.toISOString().slice(2,10).replace(/-/g,"")+"-"+key.slice(0,5).toUpperCase();
    var utm={}; try{utm=JSON.parse(ss.get("rx_utm")||"{}")}catch(e){}
    var rec={ref:ref,received:now.toISOString(),lang:LANG,pname:(f.product.selectedIndex>0?f.product.options[f.product.selectedIndex].text:""),payload:{
      Reference__c:ref, FirstName:data.first, LastName:data.last, Email:data.email, Company:data.org, Country:data.country,
      Product_Interest__c:data.product||"", Domain__c:data.domain||"", Source_Page__c:src, Landing_Page__c:ss.get("rx_landing")||"",
      Campaign_Id__c:utm.cid||"", UTM_Source__c:utm.utm_source||"", UTM_Medium__c:utm.utm_medium||"", UTM_Campaign__c:utm.utm_campaign||"", UTM_Term__c:utm.utm_term||"", UTM_Content__c:utm.utm_content||"",
      Marketing_Consent__c:!!f.consent.checked, Consent_Timestamp__c:now.toISOString(), Lead_Language__c:LANG, Routing_Hint__c:(data.country==="Japan"||LANG==="ja")?"Japan team":(data.country==="India"?"India territory":(data.country==="United States"?"US territory":"Fallback queue"))}};
    reqs[key]=rec; if(!store.set("rx_reqs",reqs)) throw new Error("storage");
    store.set("rx_last",key); return rec;
  }
  function submit(){
    if(busy) return; var r=validate(df), sum=$("#errsum");
    if(!r.ok){ sum.hidden=false; sum.textContent=M.sum+" ("+r.errs.length+")"; r.first.focus(); return; }
    sum.hidden=true; busy=true; var btn=$("#dsub"), lbl=btn.textContent; btn.disabled=true; btn.textContent=M.saving; $("#dfail").hidden=true;
    setTimeout(function(){
      try{ var rec=save(); track("demo_submit",{ctx:rec.payload.Product_Interest__c||"none"}); location.replace(PRE+"/confirmation/?ref="+encodeURIComponent(rec.ref)); }
      catch(e){ busy=false; btn.disabled=false; btn.textContent=lbl; var fl=$("#dfail"); fl.hidden=false; $("button",fl).focus(); }
    },450);
  }
  df.addEventListener("submit",function(e){ e.preventDefault(); submit(); });
  $("[data-retry]").addEventListener("click",submit);
}
var cf=$("[data-confirm]");
if(cf){ var ref=new URLSearchParams(location.search).get("ref"), reqs=store.get("rx_reqs",{}), rec=null;
  Object.keys(reqs).forEach(function(k){ if(reqs[k].ref===ref) rec=reqs[k]; });
  if(rec){ $("#cref").textContent=rec.ref; $("#cprod").textContent=rec.pname||"—"; $("#ctime").textContent=new Date(rec.received).toLocaleString(JA?"ja-JP":"en-GB",{dateStyle:"medium",timeStyle:"short"}); $("#cpayload").textContent=JSON.stringify(rec.payload,null,2); var sp=rec.payload.Source_Page__c; if(sp && sp.charAt(0)==="/") $("#cback").href=sp; }
  else { $("#cnone").hidden=false; }
}

/* ---------- leadership bios (COM-02) ---------- */
var bio=$("#bio"), bioFrom=null;
function closeBio(){ if(bio && !bio.hidden){ bio.hidden=true; if(bioFrom) bioFrom.focus(); } }
$$("[data-bio]").forEach(function(b){ b.addEventListener("click",function(){ bioFrom=b; $("#biobody").innerHTML=document.getElementById(b.dataset.bio).innerHTML; var h=$("#biobody h2"); if(h) h.id="bioh"; bio.hidden=false; $("[data-bio-close]",bio).focus(); }); });
if(bio){ $("[data-bio-close]",bio).addEventListener("click",closeBio); bio.addEventListener("click",function(e){ if(e.target===bio) closeBio(); }); }

/* ---------- media placeholders (RES-03, RES-05) ---------- */
$$("[data-vplay]").forEach(function(b){ b.addEventListener("click",function(){ var n=b.closest(".vplayer").querySelector(".vnote"); n.hidden=false; b.disabled=true; }); });
$$("[data-aplayer]").forEach(function(p){ var b=$("[data-aplay]",p); b.addEventListener("click",function(){ $("[data-anote]",p.parentNode).hidden=false; b.setAttribute("aria-label","Audio unavailable"); }); });

/* ---------- reveal ---------- */
if(!RM && "IntersectionObserver" in window){
  var io=new IntersectionObserver(function(es){ es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add("in"); io.unobserve(e.target); } }); },{rootMargin:"0px 0px -8% 0px"});
  $$(".sec .shead,.cores>*,.domains>li,.aiex>div,.metrics>li,.trust>*,.news>*,.uses>*,.whys>*").forEach(function(el,i){ el.classList.add("rv"); el.style.transitionDelay=(i%4)*70+"ms"; io.observe(el); });
}
})();
