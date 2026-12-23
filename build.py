# -*- coding: utf-8 -*-
"""Static site generator for the RxLogix website prototype.
python3 build.py  ->  ./site (deploy as a static Vercel project)"""
import os, json, html, shutil, re
from data import *

OUT = "site"
SITE = "https://rxlogix-platform.vercel.app"
LOGO = "https://rxlogix.com/wp-content/themes/rxlogix-theme/assets/images/home/color-logo.png"
LOGO_W = "https://rxlogix.com/wp-content/uploads/2025/11/logo-footer-1.png"
VER = "7"
E = html.escape
MOD = {m["slug"]: m for m in MODULES}
DOM = {d["slug"]: d for d in DOMAINS}
PAGES = []          # (lang, path, title, desc, kind) for sitemap / search
SEARCH = []

def esc(s): return E(str(s), quote=True)

# ------------------------------------------------------------------ i18n
UI = {
 "en": dict(platform="Platform", solutions="Solutions", pvone="PVOne.AI", interact="Interact", company="Company",
   demo="Request a Demo", search="Search", lang="日本語", home="Home", menu="Menu", close="Close",
   explore="Explore the Platform", film="Watch Film", skip="Skip to content", learn="Learn more",
   footer_contact="Contact", careers="Careers", trust="Trust Center", privacy="Privacy", cookies="Cookie choices",
   safety="Report a side effect", rights="All case and patient data shown is synthetic.",
   ja_note=None),
 "ja": dict(platform="プラットフォーム", solutions="ソリューション", pvone="PVOne.AI", interact="インタラクト", company="会社情報",
   demo="デモを依頼", search="検索", lang="English", home="ホーム", menu="メニュー", close="閉じる",
   explore="プラットフォームを見る", film="フィルムを見る", skip="本文へ移動", learn="詳しく見る",
   footer_contact="お問い合わせ", careers="採用情報", trust="トラストセンター", privacy="プライバシー", cookies="Cookie設定",
   safety="副作用を報告する", rights="表示されている症例・患者データはすべて架空のものです。",
   ja_note="このページの本文は英語で表示しています。日本語版はネイティブレビュー後に公開されます。"),
}

def U(L, k): return UI[L][k]
def T(L, en, ja=None): return ja if (L == "ja" and ja) else en
def P(L, path):  # localise internal path
    return ("/ja" + path) if L == "ja" else path

# ------------------------------------------------------------------ icons
IC = {
 "pill": '<path d="M10.5 20.5 3.5 13.5a5 5 0 0 1 7-7l7 7a5 5 0 0 1-7 7Z"/><path d="m8.5 8.5 7 7"/>',
 "paw": '<circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.05Q6.52 17.48 4.46 16.84A3.5 3.5 0 0 1 5.5 10Z"/>',
 "device": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M7 20h10M12 16v4M7 10h2l1.5-3 2 6 1.5-3H17"/>',
 "drop": '<path d="M12 2.7 6.3 8.4a8 8 0 1 0 11.4 0Z"/><path d="M9 14a3 3 0 0 0 3 3"/>',
 "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5Z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
 "flask": '<path d="M9 3h6M10 3v6L4.5 18.5A2 2 0 0 0 6.2 21.5h11.6a2 2 0 0 0 1.7-3L14 9V3"/><path d="M7 15h10"/>',
 "chat": '<path d="M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.4A8 8 0 1 1 21 12Z"/><path d="M8 11h8M8 14h5"/>',
 "dose": '<path d="m18 2 4 4M7.5 20.5 19 9l-4-4L3.5 16.5 2 22Z"/><path d="m15 5 4 4M9 11l2 2M11 9l2 2"/>',
 "search": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
 "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
 "play": '<path d="M7 4v16l13-8Z"/>',
 "pause": '<path d="M7 4h4v16H7zM14 4h4v16h-4z"/>',
 "check": '<path d="m5 12 5 5L20 7"/>',
 "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>',
 "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
 "shield": '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z"/><path d="m9 12 2 2 4-4"/>',
 "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
 "x": '<path d="M6 6l12 12M18 6 6 18"/>',
 "chev": '<path d="m6 9 6 6 6-6"/>',
 "doc": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
 "cal": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
 "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
 "news": '<path d="M4 5h13v14H6a2 2 0 0 1-2-2Z"/><path d="M17 9h3v8a2 2 0 0 1-2 2M8 9h5M8 13h5"/>',
 "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3"/>',
 "bulb": '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z"/>',
 "star": '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9Z"/>',
}
def icon(n, cls="i"): return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{IC[n]}</svg>'
TYPE_ICON = {"case-study":"star","webinar":"video","event":"cal","podcast":"mic","insight":"bulb","publication":"doc","news":"news"}

# ------------------------------------------------------------------ chrome
def nav_panel(L, key):
    if key == "platform":
        cols = ""
        for gk, gname, task, jtask, gdesc, jdesc in GROUPS:
            items = "".join(f'<li><a href="{P(L,"/platform/"+m["slug"]+"/")}"><b>{m["name"]}</b><span>{esc(T(L,m["task"],m["ja_task"]))}</span></a></li>' for m in MODULES if m["group"] == gk)
            cols += f'<div class="mcol"><p class="mtask">{esc(T(L,task,jtask))}</p><ul>{items}</ul></div>'
        why = [("/why-rxlogix/","Why RxLogix","RxLogixが選ばれる理由"),("/build-vs-buy/","Build vs. Buy","自社開発と導入の比較"),("/ownership-costs/","Ownership costs","総保有コスト"),("/roi/","ROI","ROI"),("/regulatory-adoption/","Regulatory adoption","規制当局での採用"),("/innovation/","Innovation","イノベーション"),("/trust/","Trust Center","トラストセンター")]
        whyl = "".join(f'<li><a href="{P(L,p)}">{esc(T(L,a,b))}</a></li>' for p,a,b in why)
        return f'''<div class="mintro"><p>{esc(T(L,"14 connected modules on one safety data foundation, grouped by the job you need done.","一つの安全性データ基盤上の14の連携モジュール。目的別に整理しています。"))}</p>
<a class="mall" href="{P(L,"/platform/")}">{esc(T(L,"All 14 modules","全14モジュール"))} {icon("arrow")}</a><a class="mall" href="{P(L,"/platform/architecture/")}">{esc(T(L,"Platform architecture","アーキテクチャ"))} {icon("arrow")}</a></div>
<div class="mgrid">{cols}<div class="mcol why"><p class="mtask">{esc(T(L,"Why RxLogix","選ばれる理由"))}</p><ul class="plain">{whyl}</ul></div></div>'''
    if key == "solutions":
        items = "".join(f'<li><a href="{P(L,"/solutions/"+d["slug"]+"/")}">{icon(d["icon"])}<b>{esc(T(L,d["name"],d["ja"]))}</b></a></li>' for d in DOMAINS)
        return f'<div class="mintro"><p>{esc(T(L,"Eight safety and medical domains. Pick yours to see where to start.","8つの安全性・医療領域。あなたの領域から始めましょう。"))}</p><a class="mall" href="{P(L,"/solutions/")}">{esc(T(L,"All solutions","すべてのソリューション"))} {icon("arrow")}</a></div><ul class="dgrid">{items}</ul>'
    if key == "pvone":
        li = [("/pvone-ai/","PVOne.AI overview","How one intelligence layer supports cases, reporting and signals.","PVOne.AIの概要","一つのインテリジェンス層が症例・報告・シグナルを支える仕組み。"),
              ("/pvone-ai/agents/","AI agents","Approved agents by workflow, with their review points.","AIエージェント","ワークフロー別の承認済みエージェントとレビューポイント。"),
              ("/pvone-ai/governance/","AI governance","Trace a suggestion from input to recorded decision.","AIガバナンス","入力から記録された判断までの提案を追跡。")]
        items = "".join(f'<li><a href="{P(L,p)}"><b>{esc(T(L,a,c))}</b><span>{esc(T(L,b,d))}</span></a></li>' for p,a,b,c,d in li)
        return f'<div class="mintro"><p>{esc(T(L,"The intelligence layer across all three products. AI suggests; people decide.","3製品すべてにまたがるインテリジェンス層。AIが提案し、人が判断します。"))}</p></div><ul class="rows">{items}</ul>'
    if key == "interact":
        items = "".join(f'<li><a href="{P(L,TYPE_META[t][1])}">{icon(TYPE_ICON[t])}<b>{esc(T(L,TYPE_META[t][0],TYPE_META[t][2]))}</b></a></li>' for t in ["webinar","case-study","event","podcast","insight","publication","news"])
        return f'<div class="mintro"><p>{esc(T(L,"Webinars, case studies, events and podcasts. Find content by format first.","ウェビナー、事例、イベント、ポッドキャスト。まず形式から探せます。"))}</p><a class="mall" href="{P(L,"/interact/")}">{esc(T(L,"Search all content","すべてのコンテンツを検索"))} {icon("arrow")}</a></div><ul class="dgrid">{items}</ul>'
    if key == "company":
        li = [("/company/","About RxLogix","RxLogixについて"),("/leadership/","Leadership","経営陣"),("/locations/","Locations","拠点"),("/careers/","Careers","採用情報"),("/partners/","Partners","パートナー"),("/contact/","Contact","お問い合わせ")]
        items = "".join(f'<li><a href="{P(L,p)}"><b>{esc(T(L,a,b))}</b></a></li>' for p,a,b in li)
        return f'<div class="mintro"><p>{esc(T(L,"Who we are, where we work, and how to reach the right team.","私たちについて、拠点、適切な窓口への連絡方法。"))}</p></div><ul class="rows two">{items}</ul>'

def header(L, path):
    other = path[3:] if path.startswith("/ja/") else path
    alt = other if L == "ja" else "/ja" + other
    if path in ("/ja/",):
        alt = "/"
    menus = ""
    for key in ["platform","solutions","pvone","interact","company"]:
        menus += f'''<li class="nitem"><button class="nbtn" aria-expanded="false" aria-controls="m-{key}" data-menu="{key}">{U(L,key)}{icon("chev","chev")}</button>
<div class="mpanel" id="m-{key}" hidden><div class="wrap">{nav_panel(L,key)}</div></div></li>'''
    # mobile: products grouped by task visible immediately
    mob = ""
    for gk, gname, task, jtask, *_ in GROUPS:
        links = "".join(f'<a href="{P(L,"/platform/"+m["slug"]+"/")}">{m["name"]}</a>' for m in MODULES if m["group"] == gk)
        mob += f'<div class="mgroup"><p>{esc(T(L,task,jtask))}</p>{links}</div>'
    mob_more = "".join(f'<a href="{P(L,p)}">{esc(t)}</a>' for p,t in [("/platform/",T(L,"All modules","全モジュール")),("/solutions/",U(L,"solutions")),("/pvone-ai/","PVOne.AI"),("/interact/",U(L,"interact")),("/webinars/",T(L,"Webinars","ウェビナー")),("/case-studies/",T(L,"Case studies","事例")),("/company/",U(L,"company")),("/contact/",U(L,"footer_contact"))])
    return f'''<a class="skip" href="#main">{U(L,"skip")}</a>
<header class="hdr" id="hdr"><div class="wrap hrow">
<a class="logo" href="{P(L,"/")}" aria-label="RxLogix {U(L,'home')}"><img src="{LOGO}" width="98" height="43" alt="RxLogix"></a>
<nav class="nav" aria-label="Main"><ul class="nlist">{menus}</ul></nav>
<div class="hact">
<button class="ibtn" data-search-open aria-label="{U(L,'search')}">{icon("search")}</button>
<a class="lang" href="{alt}" hreflang="{'en' if L=='ja' else 'ja'}" lang="{'en' if L=='ja' else 'ja'}">{U(L,"lang")}</a>
<a class="btn cta" data-demo href="{P(L,"/request-a-demo/")}">{U(L,"demo")}</a>
<button class="ibtn burger" aria-expanded="false" aria-controls="mnav" aria-label="{U(L,'menu')}">{icon("menu")}</button>
</div></div>
<div class="mnav" id="mnav" hidden><div class="wrap"><p class="mhead">{esc(T(L,"Products by task","目的別の製品"))}</p><div class="mgroups">{mob}</div><div class="mmore">{mob_more}</div></div></div>
</header>'''

def footer(L):
    cols = [
     (U(L,"platform"), [(P(L,"/platform/"),T(L,"All modules","全モジュール")),(P(L,"/platform/architecture/"),T(L,"Architecture","アーキテクチャ")),(P(L,"/why-rxlogix/"),T(L,"Why RxLogix","選ばれる理由")),(P(L,"/build-vs-buy/"),T(L,"Build vs. Buy","自社開発と導入")),(P(L,"/roi/"),"ROI")]),
     (U(L,"solutions"), [(P(L,"/solutions/"+d["slug"]+"/"),T(L,d["name"],d["ja"])) for d in DOMAINS[:5]]+[(P(L,"/solutions/"),T(L,"All solutions","すべて"))]),
     (U(L,"interact"), [(P(L,"/webinars/"),T(L,"Webinars","ウェビナー")),(P(L,"/case-studies/"),T(L,"Case studies","事例")),(P(L,"/events/"),T(L,"Events","イベント")),(P(L,"/podcasts/"),T(L,"Podcasts","ポッドキャスト")),(P(L,"/news/"),T(L,"News","ニュース"))]),
     (U(L,"company"), [(P(L,"/company/"),T(L,"About","会社概要")),(P(L,"/leadership/"),T(L,"Leadership","経営陣")),(P(L,"/careers/"),U(L,"careers")),(P(L,"/partners/"),T(L,"Partners","パートナー")),(P(L,"/contact/"),U(L,"footer_contact"))]),
    ]
    c = "".join(f'<div><p class="fh">{esc(h)}</p><ul>' + "".join(f'<li><a href="{a}">{esc(t)}</a></li>' for a,t in links) + '</ul></div>' for h,links in cols)
    return f'''<footer class="ftr"><div class="wrap">
<div class="fgrid"><div class="fbrand"><img src="{LOGO_W}" width="110" height="49" alt="RxLogix" loading="lazy"><p>{esc(T(L,"AI-powered pharmacovigilance for life sciences companies and regulators.","ライフサイエンス企業と規制当局のためのAIファーマコビジランス。"))}</p>
<a class="btn cta" data-demo href="{P(L,"/request-a-demo/")}">{U(L,"demo")}</a></div>{c}</div>
<div class="flegal"><a href="{P(L,"/contact/")}">{U(L,"footer_contact")}</a><a href="{P(L,"/careers/")}">{U(L,"careers")}</a><a href="{P(L,"/trust/")}">{U(L,"trust")}</a><a href="{P(L,"/privacy/")}">{U(L,"privacy")}</a><button type="button" data-cookie-open>{U(L,"cookies")}</button><a class="safe" href="{P(L,"/safety-reporting/")}">{icon("shield")} {U(L,"safety")}</a></div>
<p class="fsmall">© 2026 RxLogix Corporation · {esc(U(L,"rights"))}</p></div></footer>'''

def crumbs(L, trail):
    if not trail: return ""
    items = [f'<li><a href="{P(L,"/")}">{U(L,"home")}</a></li>']
    for i,(href,label) in enumerate(trail):
        if i == len(trail)-1: items.append(f'<li><span aria-current="page">{esc(label)}</span></li>')
        else: items.append(f'<li><a href="{P(L,href)}">{esc(label)}</a></li>')
    ld = {"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":SITE+P(L,"/")}]+[{"@type":"ListItem","position":i+2,"name":lab,"item":SITE+P(L,h)} for i,(h,lab) in enumerate(trail)]}
    return f'<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav><script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script>'

def page(L, path, title, desc, body, trail=None, kind="page", jsonld=None, noindex=False, translated=False, scripts=""):
    full = f"{path}" if L == "en" else f"/ja{path}"
    if path == "/" and L == "ja": full = "/ja/"
    en_path = path; ja_path = "/ja" + path
    note = ""
    if L == "ja" and not translated:
        note = f'<div class="janote wrap" role="note">{esc(U(L,"ja_note"))}</div>'
    ld = jsonld or {"@context":"https://schema.org","@type":"WebPage","name":title,"description":desc,"url":SITE+full,"inLanguage":L,
         "publisher":{"@type":"Organization","name":"RxLogix Corporation","url":"https://rxlogix.com"}}
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    doc = f'''<!doctype html><html lang="{L}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | RxLogix</title><meta name="description" content="{esc(desc)}">{robots}
<link rel="canonical" href="{SITE+full}"><link rel="alternate" hreflang="en" href="{SITE+en_path}"><link rel="alternate" hreflang="ja" href="{SITE+ja_path}"><link rel="alternate" hreflang="x-default" href="{SITE+en_path}">
<meta property="og:title" content="{esc(title)} | RxLogix"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{SITE+full}"><meta property="og:image" content="{SITE}/assets/og.jpg">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><meta name="theme-color" content="#ffffff">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="/assets/fonts.css"><link rel="stylesheet" href="/assets/site.css?v={VER}">
<script type="application/ld+json">{json.dumps(ld,ensure_ascii=False)}</script>
</head><body data-lang="{L}" data-path="{path}" data-kind="{kind}">
<div class="cbar" id="cbar" role="region" aria-label="Cookie choices" hidden><div class="wrap"><p>{esc(T(L,"We use optional analytics cookies only with your consent. Essential cookies keep the site working.","任意の分析Cookieは同意がある場合のみ使用します。必須Cookieはサイトの動作に必要です。"))} <a href="{P(L,"/privacy/")}">{U(L,"privacy")}</a></p><div><button class="btn ghost sm" data-consent="reject">{esc(T(L,"Reject optional","任意を拒否"))}</button><button class="btn dark sm" data-consent="accept">{esc(T(L,"Accept analytics","分析を許可"))}</button></div></div></div>
{header(L, full)}
{crumbs(L, trail)}{note}
<main id="main" tabindex="-1">{body}</main>
{footer(L)}
<div class="srch" id="srch" role="dialog" aria-modal="true" aria-label="{U(L,'search')}" hidden><div class="srch-box"><form action="{P(L,"/site-search/")}" role="search"><label class="vh" for="sq">{U(L,'search')}</label>{icon("search")}<input id="sq" name="q" autocomplete="off" placeholder="{esc(T(L,'Search products, domains, webinars… try “PVR”','製品、領域、ウェビナーを検索… 例「PVR」'))}"><button type="button" class="ibtn" data-search-close aria-label="{U(L,'close')}">{icon("x")}</button></form><div class="srch-res" id="sres" aria-live="polite"></div></div></div>
<script src="/assets/site.js?v={VER}" defer></script>{scripts}
</body></html>'''
    fp = os.path.join(OUT, full.strip("/"), "index.html") if full != "/" else os.path.join(OUT, "index.html")
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(doc)
    if not noindex: PAGES.append((L, full))
    if L == "en" and not noindex:
        SEARCH.append(dict(t=title, d=desc, u=path, k=kind))

def sec(inner, cls="", id_=None, head=None, intro=None, more=None):
    h = ""
    if head:
        h = f'<div class="shead"><h2>{head}</h2>' + (f'<p>{intro}</p>' if intro else "") + (more or "") + '</div>'
    i = f' id="{id_}"' if id_ else ""
    return f'<section class="sec {cls}"{i}><div class="wrap">{h}{inner}</div></section>'

def btn(href, label, cls="cta", attrs=""): return f'<a class="btn {cls}" href="{href}" {attrs}>{label}</a>'
def arrowlink(href, label): return f'<a class="alink" href="{href}">{esc(label)} {icon("arrow")}</a>'

def pagehero(L, eyebrow, h1, lead, actions="", aside="", cls=""):
    return f'''<section class="phero {cls}"><div class="wrap phgrid"><div><p class="eyebrow">{eyebrow}</p><h1>{h1}</h1><p class="lead">{lead}</p><div class="acts">{actions}</div></div>{f'<div class="phaside">{aside}</div>' if aside else ''}</div></section>'''

def demo_href(L, product=None, domain=None, source=None):
    q = []
    if product: q.append("product=" + product)
    if domain: q.append("domain=" + domain)
    return P(L, "/request-a-demo/") + ("?" + "&".join(q) if q else "")

# ------------------------------------------------------------------ product visuals (synthetic UI)
def ui_card(m, big=False):
    g = m["group"]
    if g == "case":
        rows = [("CM-26-0193","Headache","Follow-up","o"),("CM-26-0194","Rash","In review","g"),("CM-26-0195","Anaphylaxis","Priority 1","r"),("CM-26-0196","Nausea","Coded","g")]
        body = "".join(f'<div class="ur"><span class="mono">{a}</span><span>{b}</span><span class="chip {c}">{s}</span></div>' for a,b,s,c in rows)
        head = "Case inbox"
    elif g == "reports":
        body = '<div class="ubars">' + "".join(f'<i style="--h:{h}%"></i>' for h in [42,58,35,71,64,88,52,76]) + '</div><div class="ur"><span>PBRER · Synthavir</span><span class="chip g">Validated</span></div><div class="ur"><span>Ad hoc · hepatic ≥65</span><span class="mono">17 cases</span></div>'
        head = "Reports"
    elif g == "signal":
        body = '<svg class="uscatter" viewBox="0 0 220 90" aria-hidden="true">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" class="{c}"/>' for x,y,r,c in [(20,70,3,""),(40,60,3,""),(55,72,3,""),(70,50,3,""),(90,66,3,""),(110,40,3,""),(125,58,3,""),(140,62,3,""),(160,30,3,""),(178,18,6,"hot"),(195,52,3,""),(205,70,3,"")]) + '<path d="M0 80 L220 20" class="thr"/></svg><div class="ur"><span>Hepatic enzyme ↑</span><span class="mono">EBGM 3.1</span><span class="chip o">New</span></div>'
        head = "Signal review"
    else:
        body = '<div class="uhub"><span>Safety DB</span><span>Clinical</span><span>RWD</span><b>PV DataHub</b></div>'
        head = "DataHub"
    return f'<figure class="ui {"big" if big else ""}" role="img" aria-label="{esc(m["name"])} screen with synthetic data"><div class="ubar"><i></i><i></i><i></i><span>{head}</span></div><div class="ubody">{body}</div></figure>'

# ------------------------------------------------------------------ example renderers
def render_example(m, L):
    k = m["kind"]; ex = m["example"]
    if k == "chart":
        return '''<div class="exchart"><figure><svg viewBox="0 0 420 220" role="img" aria-labelledby="chT chD"><title id="chT">Hepatic event reporting rate by age group</title><desc id="chD">Reporting rate per 10,000 patients on Synthavir, January to October 2026: under 40 is 2.1, 40 to 64 is 3.4, 65 and over is 6.8.</desc>
<line x1="60" y1="20" x2="60" y2="180" class="ax"/><line x1="60" y1="180" x2="400" y2="180" class="ax"/>
<rect x="90" y="140" width="70" height="40" class="b"/><rect x="195" y="115" width="70" height="65" class="b"/><rect x="300" y="50" width="70" height="130" class="b hot"/>
<text x="125" y="132" class="v">2.1</text><text x="230" y="107" class="v">3.4</text><text x="335" y="42" class="v">6.8</text>
<text x="125" y="200" class="l">&lt;40</text><text x="230" y="200" class="l">40–64</text><text x="335" y="200" class="l">65+</text>
<text x="20" y="100" class="l" transform="rotate(-90 20 100)">per 10,000</text></svg></figure>
<div class="extext"><p class="kicker">Text summary</p><p><b>Population:</b> patients on Synthavir (synthetic). <b>Period:</b> Jan–Oct 2026.</p><p><b>Result:</b> hepatic event reporting rate rises with age, from 2.1 per 10,000 patients under 40 to 6.8 in patients aged 65 and over.</p><p class="muted">Same population, period and result as the chart. Reporting rates are not incidence.</p></div></div>'''
    if k == "diagram":
        return '''<figure class="exdiag"><svg viewBox="0 0 640 260" role="img" aria-labelledby="dgT dgD"><title id="dgT">PV DataHub data flow</title><desc id="dgD">Two sources, the safety database and a clinical trial database, flow into PV DataHub, the shared data foundation, which feeds PV Reports and PV Signal.</desc>
<g class="nd"><rect x="10" y="40" width="150" height="54" rx="10"/><text x="85" y="72">Safety database</text></g>
<g class="nd"><rect x="10" y="166" width="150" height="54" rx="10"/><text x="85" y="198">Clinical trial data</text></g>
<g class="nd hub"><rect x="245" y="95" width="150" height="70" rx="12"/><text x="320" y="126">PV DataHub</text><text x="320" y="146" class="sm">shared foundation</text></g>
<g class="nd out"><rect x="480" y="40" width="150" height="54" rx="10"/><text x="555" y="72">PV Reports</text></g>
<g class="nd out"><rect x="480" y="166" width="150" height="54" rx="10"/><text x="555" y="198">PV Signal</text></g>
<path class="fl" d="M160 67 C 205 67, 205 115, 245 118"/><path class="fl" d="M160 193 C 205 193, 205 145, 245 142"/><path class="fl o" d="M395 118 C 440 115, 440 67, 480 67"/><path class="fl o" d="M395 142 C 440 145, 440 193, 480 193"/></svg>
<figcaption>Two sources traced through PV DataHub to PV Reports and PV Signal. DataHub is shared by every product.</figcaption></figure>'''
    if k == "compare":
        cards = ""
        for s in ex:
            f = "".join(f'<li>{esc(x)}</li>' for x in s["fields"])
            cards += f'<div class="excard"><p class="chip {"r" if "1" in s["label"] or s["label"]=="Periodic" else "g"}">{esc(s["label"])}</p><h3>{esc(s["title"])}</h3><ul class="kv">{f}</ul><p class="exnote">{esc(s["note"])}</p></div>'
        return f'<div class="excompare">{cards}</div>'
    # steps / form
    tabs = ""; panels = ""
    for i, s in enumerate(ex):
        sel = "true" if i == 0 else "false"
        tabs += f'<button role="tab" id="t{i}" aria-controls="s{i}" aria-selected="{sel}" tabindex="{0 if i==0 else -1}"><span class="n">{i+1}</span>{esc(s["label"])}</button>'
        f = "".join(f'<li>{esc(x)}</li>' for x in s["fields"])
        panels += f'<div role="tabpanel" id="s{i}" aria-labelledby="t{i}" {"hidden" if i else ""}><h3>{esc(s["title"])}</h3><ul class="kv">{f}</ul>{f"<p class=exnote>{esc(s["note"])}</p>" if s["note"] else ""}</div>'
    return f'<div class="stepper" data-stepper><div role="tablist" aria-label="Example steps">{tabs}</div><div class="spanels">{panels}<div class="snav"><button class="btn ghost sm" data-prev>Previous</button><button class="btn dark sm" data-next>Next step</button></div></div></div>'

# ================================================================== PAGES
def home(L):
    t = lambda a,b=None: T(L,a,b)
    eq = [("3",t("Core Products","コア製品"),P(L,"/platform/#core")),("14",t("Connected Modules","連携モジュール"),P(L,"/platform/")),("8",t("Domains","領域"),P(L,"/solutions/")),("1",t("Intelligence Layer","インテリジェンス層"),P(L,"/pvone-ai/"))]
    eqh = ""
    for i,(n,lab,href) in enumerate(eq):
        eqh += f'<li><a href="{href}"><b>{n}</b><span>{esc(lab)}</span></a></li>' + ('<li class="x" aria-hidden="true">×</li>' if i < 3 else "")
    cores = [MOD["pv-case-management"], MOD["pv-reports"], MOD["pv-signal"]]
    coreh = "".join(f'''<a class="core" href="{P(L,"/platform/"+m["slug"]+"/")}"><p class="task">{esc(t(m["task"],m["ja_task"]))}</p><h3>{m["name"]}</h3>{ui_card(m)}<p>{esc(t(m["benefit"],m["ja_benefit"]))}</p><span class="alink">{esc(t("Open","開く"))} {m["name"]} {icon("arrow")}</span></a>''' for m in cores)
    domh = "".join(f'<li><a href="{P(L,"/solutions/"+d["slug"]+"/")}">{icon(d["icon"])}<span>{esc(t(d["name"],d["ja"]))}</span></a></li>' for d in DOMAINS)
    claims = [c for c in CLAIMS if c["state"] == "approved"][:4]
    valh = "".join(f'<li><b>{esc(c["text"])}</b><span>{esc(c["unit"])}</span><small>{esc(c["scope"])}</small><a href="{P(L,"/why-rxlogix/#"+c["id"])}">{esc(t("Evidence","根拠"))}</a></li>' for c in claims)
    news = sorted([c for c in CONTENT if c[0] in ("news","webinar","insight")], key=lambda c: c[3], reverse=True)[:3]
    newsh = "".join(f'<a class="ncard" href="{P(L,TYPE_META[c[0]][1]+c[1]+"/")}"><p class="chip">{icon(TYPE_ICON[c[0]])}{esc(t(TYPE_META[c[0]][0],TYPE_META[c[0]][2]))}</p><h3>{esc(c[2])}</h3><p>{esc(c[6])}</p><p class="muted">{fmtdate(c[3])}{" · "+t("Upcoming","開催予定") if c[7].get("state")=="upcoming" else ""}</p></a>' for c in news)
    body = f'''
<section class="hero"><canvas class="hcanvas" id="hcanvas" aria-hidden="true"></canvas><div class="wrap hgrid">
<div class="hcopy"><p class="eyebrow">{esc(t("Pharmacovigilance platform · PVOne.AI","ファーマコビジランス・プラットフォーム · PVOne.AI"))}</p>
<h1>{t("You discover medicines.","あなたは医薬品を発見する。")}<br><em>{t("We power drug safety.","私たちは医薬品の安全性を支える。")}</em></h1>
<p class="lead">{esc(t("One AI-powered platform for adverse event cases, safety reports and signal detection. Used by global pharma and regulators, including the EMA.","有害事象症例、安全性報告、シグナル検出のための一つのAIプラットフォーム。EMAを含む規制当局とグローバル製薬企業が利用。"))}</p>
<div class="acts">{btn(P(L,"/platform/"),U(L,"explore"))}<button class="btn ghost play" data-film>{icon("play")} {U(L,"film")}</button></div></div>
<div class="hlegend" aria-hidden="true"><span><i class="d1"></i>{esc(t("Reports in","受付報告"))}</span><span><i class="d2"></i>{esc(t("Cases · Reports · Signals","症例 · 報告 · シグナル"))}</span><span><i class="d3"></i>{esc(t("Signal found","シグナル検出"))}</span></div>
</div></section>
<section class="equation" aria-label="{esc(t("The platform in four numbers","4つの数字で見るプラットフォーム"))}"><div class="wrap"><ul>{eqh}</ul></div></section>
{sec(f'<div class="cores" id="core">{coreh}</div>', head=esc(t("Start with the job you need done","やりたいことから始める")), intro=esc(t("Three core products. Each opens in one click.","3つのコア製品。ワンクリックで開きます。")), more=arrowlink(P(L,"/platform/"),t("Explore the Platform","プラットフォームを見る")))}
{sec(f'<ul class="domains">{domh}</ul>', cls="tint", head=esc(t("Built for eight safety domains","8つの安全性領域に対応")), intro=esc(t("From human medicines to cosmetics. Pick your domain to see where to start.","ヒト医薬品から化粧品まで。あなたの領域から始め方を確認。")), more=arrowlink(P(L,"/solutions/"),t("All solutions","すべてのソリューション")))}
{sec(ai_example(L), head=esc(t("AI suggests. Your reviewer decides.","AIが提案し、レビュアーが判断する。")), intro=esc(t("PVOne.AI works inside every product. Each suggestion is marked, scored and approved by a person.","PVOne.AIはすべての製品の中で動作。提案は明示・スコア化され、人が承認します。")), more=arrowlink(P(L,"/pvone-ai/#example"),t("See this example on PVOne.AI","PVOne.AIでこの例を見る")))}
{sec(f'<ul class="metrics">{valh}</ul>', cls="dark", head=esc(t("Measured in production","本番環境で実証")), intro=esc(t("Approved figures only. Each links to its scope and source.","承認済みの数値のみ。それぞれ範囲と出典にリンク。")))}
{sec(trust_strip(L), head=esc(t("Trusted where safety is regulated","安全性が規制される現場で信頼")), intro=esc(t("Regulators and life sciences companies run safety on RxLogix.","規制当局とライフサイエンス企業がRxLogixで安全性業務を運用。")))}
{sec(story_teaser(L), cls="tint")}
{sec(f'<div class="news">{newsh}</div>', head=esc(t("What’s new","新着情報")), more=arrowlink(P(L,"/interact/"),t("Everything in Interact","インタラクトのすべて")))}
{closing(L, "home")}
'''
    film = film_modal(L)
    page(L, "/", t("Drug safety platform","医薬品安全性プラットフォーム"), t("RxLogix powers pharmacovigilance: case management, safety reporting and signal detection on one AI platform, PVOne.AI.","RxLogixはファーマコビジランスを支えます。症例管理、安全性報告、シグナル検出を一つのAIプラットフォームで。"), body+film, kind="home",
         jsonld={"@context":"https://schema.org","@type":"Organization","name":"RxLogix Corporation","url":"https://rxlogix.com","logo":LOGO,"foundingDate":"2010","description":"Pharmacovigilance technology company"},
         translated=True, scripts='<script src="/assets/hero.js?v='+VER+'" defer></script>')

def fmtdate(d):
    import datetime
    if not re.match(r"\d{4}-\d\d-\d\d$", d): return d
    return datetime.date.fromisoformat(d).strftime("%-d %b %Y")

def ai_example(L, anchor=False):
    t = lambda a,b=None: T(L,a,b)
    return f'''<div class="aiex" {'id="example"' if anchor else ''}>
<div class="aisrc"><p class="kicker">{esc(t("Input · synthetic email","入力 · 架空のメール"))}</p><blockquote>“{esc(t("Started Synthavir on Monday. By Wednesday I had a really bad headache that would not go away.","月曜にSynthavirを飲み始めました。水曜にはひどい頭痛が続いていました。"))}”</blockquote></div>
<div class="aisug"><p class="tag ai">{icon("spark")} {esc(t("AI suggestion","AIの提案"))}</p><ul class="kv"><li>{esc(t("Event term","事象名"))}: <b>Headache</b> (MedDRA LLT)</li><li>{esc(t("Onset","発現"))}: <b>{esc(t("Wednesday, date unknown","水曜日、日付不明"))}</b></li><li>{esc(t("Confidence","確信度"))}: <b>0.94</b></li><li>{esc(t("Gap","不足"))}: <b>{esc(t("onset date","発現日"))}</b> → {esc(t("follow-up drafted","追加質問を作成"))}</li></ul><p class="muted">{esc(t("Model: PVOne.AI intake v4.2","モデル: PVOne.AI intake v4.2"))}</p></div>
<div class="aidec"><p class="tag hu">{icon("user")} {esc(t("Reviewer decision","レビュアーの判断"))}</p><ul class="kv"><li>{esc(t("Event term","事象名"))}: <b>{esc(t("Accepted","承認"))}</b></li><li>{esc(t("Severity","重症度"))}: <b>{esc(t("Edited: severe","修正: 重度"))}</b></li><li>{esc(t("Follow-up","追加質問"))}: <b>{esc(t("Approved and sent","承認・送信"))}</b></li></ul><p class="muted">{esc(t("Recorded by case processor · audit trail kept","症例担当者が記録 · 監査証跡を保持"))}</p></div></div>'''

def trust_strip(L):
    t = lambda a,b=None: T(L,a,b)
    return f'''<div class="trust"><a class="treg" href="{P(L,"/regulatory-adoption/")}"><p class="kicker">{esc(t("Regulator reference","規制当局での採用"))}</p><h3>European Medicines Agency</h3><p>{esc(t("Live on PV Signal and PV Reports since December 2025, on a database of 35M+ safety reports.","2025年12月よりPV SignalとPV Reportsを本番運用。3,500万件超の安全性報告データベース。"))}</p></a>
<a class="treg" href="{P(L,"/regulatory-adoption/")}"><p class="kicker">{esc(t("Regulator reference","規制当局での採用"))}</p><h3>U.S. Food and Drug Administration</h3><p>{esc(t("PV Signal and PV Reports named as FDA data-analytics and signal-management tools.","PV SignalとPV ReportsがFDAのデータ分析・シグナル管理ツールとして採用。"))}</p></a>
<div class="tseg"><p class="kicker">{esc(t("Customers","顧客"))}</p><p class="big">105+</p><p>{esc(t("clients across top-20 pharma, biotech, CROs, vaccines and device makers.","上位20社の製薬、バイオテック、CRO、ワクチン、医療機器メーカー。"))}</p><a href="{P(L,"/trust/")}">{esc(t("Certifications in the Trust Center","認証はトラストセンターへ"))} {icon("arrow")}</a></div></div>
<p class="fine">{esc(t("References use public announcements and do not imply endorsement.","参照は公開情報に基づき、推奨を意味するものではありません。"))}</p>'''

def story_teaser(L):
    t = lambda a,b=None: T(L,a,b)
    return f'''<div class="story"><div><p class="eyebrow">{esc(t("Success story","導入事例"))}</p><h2>{esc(t("EMA runs Europe’s safety surveillance on PV Signal and PV Reports","EMAは欧州の安全性監視をPV SignalとPV Reportsで運用"))}</h2><p class="lead">{esc(t("Signal detection, analytics and validation for the European regulatory network, live since December 2025.","欧州規制ネットワークのシグナル検出・分析・評価。2025年12月から本番稼働。"))}</p>{arrowlink(P(L,"/case-studies/ema-safety-surveillance/"),t("Read the full story","事例を読む"))}</div>
<div class="sfig"><p class="big">35M+</p><p>{esc(t("safety reports in the EMA database","EMAデータベースの安全性報告数"))}</p><p class="muted">{esc(t("Source: RxLogix announcement, 17 Dec 2025","出典: RxLogix発表 2025年12月17日"))}</p></div></div>'''

def closing(L, source):
    t = lambda a,b=None: T(L,a,b)
    return f'''<section class="closing"><div class="wrap"><h2>{esc(t("See your workflow on RxLogix","あなたのワークフローをRxLogixで"))}</h2><p>{esc(t("A 30-minute demo, tailored to your products and domain.","製品と領域に合わせた30分のデモ。"))}</p>{btn(P(L,"/request-a-demo/"),U(L,"demo"),"cta lg",'data-demo')}</div></section>'''

def film_modal(L):
    t = lambda a,b=None: T(L,a,b)
    return f'''<div class="film" id="film" role="dialog" aria-modal="true" aria-labelledby="filmT" hidden><div class="fbox">
<div class="fhead"><h2 id="filmT">{esc(t("RxLogix · From report to decision","RxLogix · 報告から判断まで"))}</h2><button class="ibtn" data-film-close aria-label="{U(L,'close')}">{icon("x")}</button></div>
<div class="fstage"><canvas id="fcanvas" width="1280" height="720" aria-label="{esc(t("Film","フィルム"))}"></canvas><div class="fposter" id="fposter"><button class="fplay" data-film-play aria-label="{esc(t("Play film","再生"))}">{icon("play")}</button><p>{esc(t("48 s · no sound · captions on","48秒 · 音声なし · 字幕あり"))}</p></div><p class="fcap" id="fcap" aria-live="polite"></p></div>
<div class="fctl"><button class="ibtn" data-film-toggle aria-label="{esc(t("Play or pause","再生/一時停止"))}">{icon("pause")}</button><div class="fprog"><i id="fprog"></i></div><label class="fcc"><input type="checkbox" id="fcc" checked> CC</label><button class="btn ghost sm" data-film-transcript aria-expanded="false" aria-controls="ftrans">{esc(t("Transcript","トランスクリプト"))}</button></div>
<div class="ftrans" id="ftrans" hidden></div>
<p class="fine">{esc(t("Motion cut built in-browser for this prototype. The approved brand film drops in as MP4 + WebVTT with the same controls.","このプロトタイプ用のブラウザ内モーション。承認済みのブランドフィルムはMP4 + WebVTTで同じ操作に差し替えます。"))}</p></div></div>
<script src="/assets/film.js?v={VER}" defer></script>'''

# ------------------------------------------------------------------ platform
def platform(L):
    t = lambda a,b=None: T(L,a,b)
    counts = {g[0]: sum(1 for m in MODULES if m["group"]==g[0]) for g in GROUPS}
    filt = f'<button aria-pressed="true" data-f="all">{esc(t("All","すべて"))} <span>14</span></button>' + "".join(f'<button aria-pressed="false" data-f="{g[0]}">{esc(g[1] if g[0]!="data" else t("Shared data","共通データ"))} <span>{counts[g[0]]}</span></button>' for g in GROUPS)
    cards = "".join(f'''<li data-g="{m["group"]}"><a class="mcard" href="{P(L,"/platform/"+m["slug"]+"/")}"><p class="task">{esc(t(m["task"],m["ja_task"]))}</p><h3>{m["name"]}{' <span class="chip o">'+esc(t("Core","コア"))+'</span>' if m.get("core") else ''}</h3><p>{esc(t(m["benefit"],m["ja_benefit"]))}</p></a></li>''' for m in MODULES)
    cores = "".join(f'<a class="core sm" href="{P(L,"/platform/"+m["slug"]+"/")}"><p class="task">{esc(t(m["task"],m["ja_task"]))}</p><h3>{m["name"]}</h3>{ui_card(m)}</a>' for m in [MOD["pv-case-management"],MOD["pv-reports"],MOD["pv-signal"]])
    body = pagehero(L, esc(t("Platform","プラットフォーム")), esc(t("14 modules. One source of truth.","14モジュール。一つの信頼できる情報源。")), esc(t("Three core products, ten connected modules and PV DataHub, with PVOne.AI working across all of them.","3つのコア製品、10の連携モジュール、PV DataHub。そのすべてでPVOne.AIが動作。")), btn(P(L,"/platform/architecture/"),t("See the architecture","アーキテクチャを見る"),"ghost")+btn(P(L,"/request-a-demo/"),U(L,"demo"),"cta",'data-demo'))
    body += sec(f'<div class="cores">{cores}</div>', id_="core", head=esc(t("Core products","コア製品")))
    body += sec(f'<div class="filters" role="group" aria-label="{esc(t("Filter modules","モジュールを絞り込む"))}" data-explorer>{filt}</div><p class="count" aria-live="polite" id="ecount"></p><ul class="mcards" id="mlist">{cards}</ul>', cls="tint", head=esc(t("Module explorer","モジュール一覧")), intro=esc(t("Filter by the job to be done. All shows the full list.","目的で絞り込み。「すべて」で全件表示。")))
    body += closing(L, "platform")
    page(L, "/platform/", t("Platform: 14 pharmacovigilance modules","プラットフォーム: 14のPVモジュール"), t("Explore all 14 RxLogix modules across case management, reporting, signal and shared data.","症例管理、報告、シグナル、共通データにわたる全14モジュール。"), body, [("/platform/",U(L,"platform"))], kind="platform", translated=True)

def architecture(L):
    t = lambda a,b=None: T(L,a,b)
    cols = ""; x0 = [30, 250, 470]
    svg = '<svg viewBox="0 0 700 430" class="arch" role="img" aria-labelledby="arT arD"><title id="arT">RxLogix platform architecture</title><desc id="arD">PV DataHub is the shared data foundation under three product groups. PVOne.AI spans all three groups. Select a product to see its connected modules.</desc>'
    svg += '<g class="ailayer"><rect x="20" y="16" width="660" height="46" rx="12"/><text x="350" y="45">PVOne.AI · intelligence layer across all groups (not a module)</text></g>'
    for i,(gk,gname,*_) in enumerate(GROUPS[:3]):
        mods = [m for m in MODULES if m["group"]==gk]
        x = x0[i]
        svg += f'<g class="agrp" data-g="{gk}"><rect x="{x}" y="80" width="200" height="270" rx="14" class="gbox"/><a href="{P(L,"/platform/"+mods[0]["slug"]+"/")}" class="gcore" data-sel="{gk}" tabindex="0"><rect x="{x+12}" y="94" width="176" height="44" rx="10"/><text x="{x+100}" y="121">{gname}</text></a>'
        for j,m in enumerate(mods[1:]):
            y = 150 + j*46
            svg += f'<a href="{P(L,"/platform/"+m["slug"]+"/")}" class="amod"><rect x="{x+22}" y="{y}" width="156" height="36" rx="8"/><text x="{x+100}" y="{y+23}">{m["name"]}</text></a>'
        svg += '</g>'
    svg += f'<a href="{P(L,"/platform/pv-datahub/")}" class="dhub"><rect x="20" y="368" width="660" height="48" rx="12"/><text x="350" y="398">PV DataHub · shared safety data foundation</text></a></svg>'
    alt = "".join(f'<li><b>{g[1]}</b>: ' + ", ".join(f'<a href="{P(L,"/platform/"+m["slug"]+"/")}">{m["name"]}</a>' for m in MODULES if m["group"]==g[0]) + '</li>' for g in GROUPS)
    sel = "".join(f'<button aria-pressed="false" data-arch="{g[0]}">{g[1]}</button>' for g in GROUPS[:3])
    body = pagehero(L, esc(t("Platform architecture","アーキテクチャ")), esc(t("One foundation. Three products. One intelligence layer.","一つの基盤、3つの製品、一つのインテリジェンス層。")), esc(t("Select a product to reveal its connected modules. PV DataHub sits under everything.","製品を選ぶと連携モジュールが表示されます。PV DataHubがすべてを支えます。")))
    body += sec(f'<div class="filters" role="group" aria-label="Select a product">{sel}<button aria-pressed="true" data-arch="all">{esc(t("Show all","すべて表示"))}</button></div><div class="archwrap" data-archwrap>{svg}</div><details class="textalt"><summary>{esc(t("Text alternative: all links","テキスト版: すべてのリンク"))}</summary><ul>{alt}<li><b>PVOne.AI</b>: <a href="{P(L,"/pvone-ai/")}">{esc(t("intelligence layer, not counted as a module","インテリジェンス層（モジュールには含まない）"))}</a></li></ul></details>')
    page(L, "/platform/architecture/", t("Platform architecture","プラットフォームアーキテクチャ"), t("How PV DataHub, three product groups and PVOne.AI fit together.","PV DataHub、3つの製品群、PVOne.AIの関係。"), body, [("/platform/",U(L,"platform")),("/platform/architecture/",t("Architecture","アーキテクチャ"))], translated=True)

def module_page(L, m):
    t = lambda a,b=None: T(L,a,b)
    gname = [g for g in GROUPS if g[0]==m["group"]][0]
    caps = "".join(f'<li>{icon("check")}{esc(c)}</li>' for c in m["caps"])
    rel = [x for x in MODULES if x["group"]==m["group"] and x["slug"]!=m["slug"]][:3]
    if m["slug"] != "pv-datahub": rel.append(MOD["pv-datahub"])
    relh = "".join(f'<a class="mcard" href="{P(L,"/platform/"+r["slug"]+"/")}"><p class="task">{esc(t(r["task"],r["ja_task"]))}</p><h3>{r["name"]}</h3><p>{esc(t(r["benefit"],r["ja_benefit"]))}</p></a>' for r in rel)
    doms = [d for d in DOMAINS if d["prod"]==m["slug"] or m["slug"] in d["also"]]
    domh = "".join(f'<a href="{P(L,"/solutions/"+d["slug"]+"/")}">{icon(d["icon"])}{esc(t(d["name"],d["ja"]))}</a>' for d in doms)
    actions = btn(demo_href(L, m["slug"]), U(L,"demo"), "cta", 'data-demo') + btn("#example", t("See the example","例を見る"), "ghost")
    hero = f'''<section class="mhero"><div class="wrap phgrid"><div><p class="eyebrow">{esc(gname[1] if gname[0]!="data" else t("Shared data","共通データ"))} · {esc(t(m["task"],m["ja_task"]))}</p><h1>{m["name"]}</h1><p class="lead">{esc(t(m["benefit"],m["ja_benefit"]))}</p><div class="acts">{actions}</div></div><div class="phaside">{ui_card(m, True)}<p class="float f1">{icon("spark")} PVOne.AI suggestion · 0.94</p><p class="float f2">{icon("check")} {esc(t("Reviewed by a person","担当者がレビュー済み"))}</p></div></div></section>'''
    body = hero
    body += sec(f'<div class="two"><div><p class="kicker">{esc(t("The problem","課題"))}</p><p class="say">{esc(m["problem"])}</p></div><div><p class="kicker">{esc(t("What it does","できること"))}</p><ul class="ticks">{caps}</ul></div></div>')
    body += sec(render_example(m, L), cls="tint", id_="example", head=esc(m["example_title"]), intro=esc(t("Synthetic data. Step through the workflow.","架空データ。ワークフローを順に確認できます。")))
    body += sec(f'''<div class="two"><div class="aiuse"><p class="tag ai">{icon("spark")} PVOne.AI</p><p>{esc(m["ai"])}</p>{arrowlink(P(L,"/pvone-ai/governance/"),t("How AI decisions are governed","AIの判断の管理方法"))}</div><div class="valuebox"><p class="kicker">{esc(t("Business value","ビジネス価値"))}</p><p class="say">{esc(m["value"])}</p>{arrowlink(P(L,"/why-rxlogix/"),t("Evidence and claims","根拠と主張"))}</div></div>''')
    body += sec(f'''<div class="acc">
<details><summary>{esc(t("Integrations","連携"))}</summary><p>E2B(R2)/(R3), REST APIs, SFTP and AS2. Connects to MedDRA and WHODrug dictionaries, safety databases and PV DataHub.</p></details>
<details><summary>{esc(t("Validation and compliance","バリデーションとコンプライアンス"))}</summary><p>Delivered as validated SaaS with a validation package for GxP use, 21 CFR Part 11 audit trails and role-based access. Details in the <a href="{P(L,"/trust/")}">Trust Center</a>.</p></details>
<details><summary>{esc(t("Deployment and availability","導入と提供地域"))}</summary><p>Cloud hosted, multi-region. Implementation in 4–6 weeks for emerging companies and 3–5 months for mid-size pharma (company-stated ranges). Regional availability confirmed by Product.</p></details>
<details><summary>{esc(t("Product overview media","製品概要メディア"))}</summary><p>Screens on this page use synthetic data only. A 60–90 second captioned overview with transcript can be added per module.</p></details></div>''', head=esc(t("Technical details","技術詳細")))
    if domh: body += sec(f'<div class="chips">{domh}</div>', head=esc(t("Used in these domains","利用領域")))
    body += sec(f'<div class="mcards rel">{relh}</div>', cls="tint", head=esc(t("Related products","関連製品")), more=arrowlink(P(L,"/platform/"),t("Back to Platform","プラットフォームに戻る")))
    body += f'''<section class="closing"><div class="wrap"><h2>{esc(t("See","デモ:"))} {m["name"]} {esc(t("with your data","をあなたのデータで"))}</h2><p>{esc(t("The demo form opens with this module selected.","このモジュールが選択された状態でデモフォームが開きます。"))}</p>{btn(demo_href(L,m["slug"]),U(L,"demo"),"cta lg",'data-demo')}</div></section>'''
    ld = {"@context":"https://schema.org","@type":"SoftwareApplication","name":m["name"],"applicationCategory":"BusinessApplication","operatingSystem":"Web","description":m["benefit"],"publisher":{"@type":"Organization","name":"RxLogix Corporation"}}
    page(L, f"/platform/{m['slug']}/", f"{m['name']}: {t(m['task'],m['ja_task'])}", t(m["benefit"],m["ja_benefit"]), body, [("/platform/",U(L,"platform")),(f"/platform/{m['slug']}/",m["name"])], kind="product", jsonld=ld, translated=False)
    for a in m["abbr"]: SEARCH.append(dict(t=m["name"], d=t(m["benefit"]), u=f"/platform/{m['slug']}/", k="alias", a=a))

# ------------------------------------------------------------------ solutions
def solutions(L):
    t = lambda a,b=None: T(L,a,b)
    opts = f'<option value="">{esc(t("All products","すべての製品"))}</option>' + "".join(f'<option value="{m["slug"]}">{m["name"]}</option>' for m in MODULES)
    items = "".join(f'''<li data-p="{" ".join([d["prod"]]+d["also"])}"><a class="dcard" href="{P(L,"/solutions/"+d["slug"]+"/")}">{icon(d["icon"])}<h3>{esc(t(d["name"],d["ja"]))}</h3><p>{esc(d["desc"])}</p><span class="muted">{esc(t("Start with","おすすめ:"))} {MOD[d["prod"]]["name"]}</span></a></li>''' for d in DOMAINS)
    body = pagehero(L, esc(U(L,"solutions")), esc(t("Eight domains. One platform.","8つの領域、一つのプラットフォーム。")), esc(t("Find your domain and the product we recommend starting with.","あなたの領域と、最初に推奨する製品を確認。")))
    body += sec(f'''<div class="ftools"><label for="pf">{esc(t("Filter by product","製品で絞り込む"))}</label><select id="pf" data-solfilter>{opts}</select><button class="btn ghost sm" data-solreset>{esc(t("Reset","リセット"))}</button><p class="count" id="scount" aria-live="polite"></p></div><ul class="dcards" id="dlist">{items}</ul>''')
    body += closing(L, "solutions")
    page(L, "/solutions/", t("Solutions by safety domain","安全性領域別ソリューション"), t("Pharmacovigilance solutions for human health, animal health, devices, cosmetics, complaints, medical affairs, inquiries and medication errors.","ヒト医薬品、動物用医薬品、医療機器、化粧品などのPVソリューション。"), body, [("/solutions/",U(L,"solutions"))], kind="solutions", translated=True)

def domain_page(L, d):
    t = lambda a,b=None: T(L,a,b)
    pm = MOD[d["prod"]]
    exh = "".join(f'<li>{esc(x)}</li>' for x in d["ex"])
    prods = "".join(f'<a class="mcard" href="{P(L,"/platform/"+s+"/")}"><p class="task">{esc(t(MOD[s]["task"],MOD[s]["ja_task"]))}</p><h3>{MOD[s]["name"]}</h3><p>{esc(t(MOD[s]["benefit"],MOD[s]["ja_benefit"]))}</p></a>' for s in [d["prod"]]+d["also"])
    body = pagehero(L, esc(t("Solutions","ソリューション")), esc(t(d["name"],d["ja"])), esc(d["desc"]), btn(demo_href(L, d["prod"], d["slug"]), U(L,"demo"), "cta", 'data-demo') + btn(P(L,"/solutions/"), t("All domains","すべての領域"), "ghost"))
    body += sec(f'''<div class="rec"><p class="kicker">{esc(t("Recommended starting point","おすすめの出発点"))}</p><h2>{esc(d["task"])}: <a href="{P(L,"/platform/"+pm["slug"]+"/")}">{pm["name"]}</a></h2><p class="say">{esc(d["why"])}</p></div>''')
    body += sec(f'''<div class="excard wide"><p class="chip g">{esc(t("Reviewed example · synthetic","レビュー済みの例 · 架空"))}</p><ul class="kv">{exh}</ul><p class="exnote">{esc(t("Verify the product link with Product before publication.","公開前に製品リンクをProductチームが確認します。"))}</p></div>''', cls="tint", head=esc(t("How a team handles it","チームの対応")))
    body += sec(f'<div class="mcards rel">{prods}</div>', head=esc(t("Relevant products","関連製品")))
    body += sec(f'''<div class="two"><div><p class="kicker">{esc(t("Available now","提供中"))}</p><p>{esc(t("Global availability. Regional hosting and language options confirmed by Product.","グローバルに提供。地域ホスティングと言語はProductチームが確認。"))}</p></div><div><p class="kicker">{esc(t("Future features","今後の機能"))} <span class="chip">{esc(t("Planned","予定"))}</span></p><p>{esc(t("Domain-specific AI agents are on the roadmap and labeled when released.","領域別AIエージェントはロードマップ上にあり、リリース時に表示されます。"))}</p></div></div>''')
    body += f'<section class="closing"><div class="wrap"><h2>{esc(t("Talk to a","")+" "+t(d["name"],d["ja"])+" "+t("specialist","の専門家に相談"))}</h2>{btn(demo_href(L,d["prod"],d["slug"]),U(L,"demo"),"cta lg",'data-demo')}</div></section>'
    page(L, f"/solutions/{d['slug']}/", t(d["name"],d["ja"]) + t(" pharmacovigilance"," ファーマコビジランス"), d["desc"] + " " + d["why"], body, [("/solutions/",U(L,"solutions")),(f"/solutions/{d['slug']}/",t(d["name"],d["ja"]))], kind="domain", translated=False)

# ------------------------------------------------------------------ PVOne.AI
def pvone(L):
    t = lambda a,b=None: T(L,a,b)
    uses = [("pv-case-management","Cases","A patient email","Draft case with coded event and a follow-up question","Case processor"),
            ("pv-reports","Reporting","PBRER summary tabulations","Draft narrative for section 6 with sources","Safety writer"),
            ("pv-signal","Signal review","120 monthly disproportionality alerts","Ranked alerts with evidence packs","Signal physician")]
    uh = "".join(f'<a class="usecard" href="{P(L,"/platform/"+s+"/")}"><p class="kicker">{w}</p><h3>{MOD[s]["name"]}</h3><dl><dt>Input</dt><dd>{i}</dd><dt>Output</dt><dd>{o}</dd><dt>Decides</dt><dd>{p}</dd></dl><span class="alink">Open use case {icon("arrow")}</span></a>' for s,w,i,o,p in uses)
    body = pagehero(L, "PVOne.AI", esc(t("One intelligence layer. People stay in charge.","一つのインテリジェンス層。判断は人が行う。")), esc(t("The fourth-generation platform adds agentic AI across cases, reporting and signals. Every suggestion has an owner who decides.","第4世代プラットフォームは症例・報告・シグナルにエージェントAIを追加。すべての提案には判断する担当者がいます。")), btn(P(L,"/pvone-ai/agents/"),t("Browse AI agents","AIエージェント一覧"),"ghost")+btn(P(L,"/pvone-ai/governance/"),t("AI governance","AIガバナンス"),"ghost"), cls="ai")
    body += sec(f'<div class="uses">{uh}</div>', head=esc(t("Same intelligence, three jobs","同じ知能、3つの仕事")))
    body += sec(ai_example(L, anchor=True), cls="tint", head=esc(t("Suggestion vs decision","提案と判断")), intro=esc(t("The example from the homepage, in full.","ホームページの例の詳細。")))
    body += sec('<ul class="ticks cols"><li>'+icon("check")+'Explainable: every suggestion shows its source and confidence</li><li>'+icon("check")+'Governed: model versions are recorded with each decision</li><li>'+icon("check")+'Validated: AI features ship inside the validation package</li><li>'+icon("check")+'Human-in-the-loop: reviewers accept, edit or reject</li></ul>', head="Explainable. Governed. Defensible.")
    body += closing(L,"pvone")
    page(L, "/pvone-ai/", t("PVOne.AI: agentic AI for drug safety","PVOne.AI: 医薬品安全性のためのエージェントAI"), t("PVOne.AI brings governed, explainable agentic AI to case management, safety reporting and signal review.","PVOne.AIは症例管理、安全性報告、シグナルレビューに管理された説明可能なエージェントAIを提供。"), body, [("/pvone-ai/","PVOne.AI")], kind="pvone", translated=False)

def agents(L):
    t = lambda a,b=None: T(L,a,b)
    wf = ["Cases","Reports","Signals"]
    fb = '<button aria-pressed="true" data-wf="all">All</button>' + "".join(f'<button aria-pressed="false" data-wf="{w}">{w}</button>' for w in wf)
    cards = ""
    for i,a in enumerate(AGENTS):
        st = {"Released":"g","Pilot":"o","Planned":""}[a["status"]]
        cards += f'''<li data-wf="{a["wf"]}"><button class="agent" aria-expanded="false" aria-controls="ag{i}"><span class="chip {st}">{a["status"]}</span><b>{a["n"]}</b><span>{a["purpose"]}</span><small>{a["wf"]} · {MOD[a["mod"]]["name"]}</small></button>
<div class="adetail" id="ag{i}" hidden><dl><dt>Trigger</dt><dd>{a["trigger"]}</dd><dt>Output</dt><dd>{a["output"]}</dd><dt>Sample task</dt><dd>{a["task"]}</dd><dt>Required review</dt><dd>{a["review"]}</dd><dt>Related module</dt><dd><a href="{P(L,"/platform/"+a["mod"]+"/")}">{MOD[a["mod"]]["name"]}</a></dd></dl></div></li>'''
    body = pagehero(L, "PVOne.AI", esc(t("AI agents","AIエージェント")), esc(t("Approved agents by workflow. Select one to see its sample task and review point.","ワークフロー別の承認済みエージェント。選択するとサンプルとレビューポイントを表示。")))
    body += sec(f'<div class="filters" role="group" aria-label="Workflow" data-agents>{fb}</div><ul class="agents" id="alist">{cards}</ul><p class="fine">Pilot and Planned agents are not generally released. Agent list subject to AI lead approval.</p>')
    page(L, "/pvone-ai/agents/", t("PVOne.AI agents","PVOne.AIエージェント"), t("Directory of PVOne.AI agents with purpose, trigger, output and human review point.","PVOne.AIエージェントの目的、トリガー、出力、レビューポイント。"), body, [("/pvone-ai/","PVOne.AI"),("/pvone-ai/agents/",t("Agents","エージェント"))])

def governance(L):
    t = lambda a,b=None: T(L,a,b)
    rows = [("Input","Synthetic email: “bad headache since Wednesday”","source doc DOC-8812"),("Suggested field","Event: Headache (LLT 10019211)","Intake Agent"),("Confidence","0.94","model PVOne.AI intake v4.2"),("Severity suggested","Moderate · 0.61","below 0.80 threshold, flagged"),("Reviewer edit","Severity changed to Severe","Case processor J. Ito (synthetic) · 14 Nov 2026 10:22 UTC"),("Final outcome","Event Headache, severe, accepted","recorded in audit trail AT-55102")]
    tr = "".join(f'<li><span class="n">{i+1}</span><div><b>{a}</b><p>{b}</p><small>{c}</small></div></li>' for i,(a,b,c) in enumerate(rows))
    body = pagehero(L, "PVOne.AI", esc(t("AI governance","AIガバナンス")), esc(t("Trace any AI suggestion from input to recorded decision: model version, confidence, reviewer edit and outcome.","AIの提案を入力から記録された判断まで追跡：モデル、確信度、レビュアーの修正、結果。")))
    body += sec(f'<ol class="trace">{tr}</ol>', head="Decision history · synthetic", more=btn(demo_href(L,"pv-case-management"),U(L,"demo"),"cta",'data-demo'))
    body += sec('<div class="two"><div><p class="kicker">What is logged</p><ul class="ticks"><li>'+icon("check")+'Input reference and extracted text</li><li>'+icon("check")+'Model and prompt version</li><li>'+icon("check")+'Confidence and threshold</li><li>'+icon("check")+'Reviewer, edit and timestamp</li></ul></div><div><p class="kicker">Who decides</p><p class="say">AI never closes a case, submits a report or validates a signal on its own. A named role does.</p></div></div>', cls="tint")
    page(L, "/pvone-ai/governance/", t("AI governance and decision history","AIガバナンスと判断履歴"), t("How PVOne.AI suggestions are logged, reviewed and recorded for inspection.","PVOne.AIの提案がどのように記録・レビュー・保存されるか。"), body, [("/pvone-ai/","PVOne.AI"),("/pvone-ai/governance/",t("Governance","ガバナンス"))])

# ------------------------------------------------------------------ value
def why(L):
    t = lambda a,b=None: T(L,a,b)
    ch = "".join(f'<li id="{c["id"]}"><b>{esc(c["text"])}</b> <span>{esc(c["unit"])}</span><small>{esc(c["scope"])} · {esc(c["source"])} · {c["id"]}</small></li>' for c in CLAIMS if c["state"]=="approved")
    groups = [("Platform breadth","14 connected modules on PV DataHub, from intake to signal.","/platform/","Explore the platform"),
              ("Regulatory adoption","EMA and FDA run signal detection and analytics on RxLogix.","/regulatory-adoption/","See regulator references"),
              ("Innovation","PVOne.AI, the fourth generation, adds agentic AI with human review.","/innovation/","Release history"),
              ("Business results","Customer-reported reductions in manual work, cost and reporting time.","/case-studies/","Read case studies")]
    gh = "".join(f'<a class="why" href="{P(L,h)}"><p class="kicker">Platform</p><h3>{a}</h3><p>{b}</p><span class="alink">{c} {icon("arrow")}</span></a>' for a,b,h,c in groups)
    body = pagehero(L, esc(t("Why RxLogix","選ばれる理由")), esc(t("Breadth, adoption, innovation, results.","広さ、採用実績、革新、成果。")), esc(t("Every claim on this page opens its evidence.","このページのすべての主張に根拠があります。")), btn(P(L,"/build-vs-buy/"),"Build vs. Buy","ghost")+btn(P(L,"/roi/"),"ROI","ghost")+btn(P(L,"/trust/"),U(L,"trust"),"ghost"))
    body += sec(f'<div class="whys">{gh}</div>')
    body += sec(f'<ul class="claims">{ch}</ul><p class="fine">Claims publish from the claims register only when approved and current. One claim (“9 of top 10 pharma”) is held because rxlogix.com also states “8 of the top 10”.</p>', cls="tint", head="Claims and evidence")
    page(L, "/why-rxlogix/", t("Why RxLogix","RxLogixが選ばれる理由"), t("Platform breadth, regulatory adoption, innovation and business results, with evidence.","根拠付きの広さ、採用、革新、成果。"), body, [("/why-rxlogix/",t("Why RxLogix","選ばれる理由"))])

def build_vs_buy(L):
    t = lambda a,b=None: T(L,a,b)
    cats = [("Staffing","Hire and keep engineers who understand PV, E2B and MedDRA.","Product, implementation and support teams included."),
            ("Maintenance","Every regulation change is your backlog.","Regulatory updates ship in releases."),
            ("Validation","Write and rerun your own validation for every change.","Validation package with each release; you verify."),
            ("Duplicate work","Separate tools for cases, reports and signals duplicate data.","One data foundation across all modules."),
            ("AI operating costs","Model hosting, monitoring and revalidation are yours.","PVOne.AI is operated, versioned and governed for you.")]
    rows = "".join(f'<tr><th scope="row">{a}</th><td><details><summary>Build</summary><p>{b}</p></details></td><td><details><summary>Buy RxLogix</summary><p>{c}</p></details></td></tr>' for a,b,c in cats)
    body = pagehero(L, "Value", "Build vs. Buy", "The same five cost categories, side by side. Expand any cell.", btn(P(L,"/ownership-costs/"),"Ownership costs","ghost")+btn(P(L,"/podcasts/building-vs-buying-pv/"),"Listen: build vs buy","ghost"))
    body += sec(f'<div class="tablewrap"><table class="cmp"><thead><tr><th scope="col">Category</th><th scope="col">Build in-house</th><th scope="col">Buy RxLogix</th></tr></thead><tbody>{rows}</tbody></table></div>')
    page(L, "/build-vs-buy/", "Build vs. Buy a safety platform", "Compare staffing, maintenance, validation, duplicate work and AI costs of building vs buying.", body, [("/why-rxlogix/","Why RxLogix"),("/build-vs-buy/","Build vs. Buy")])

def ownership(L):
    body = pagehero(L, "Value", "Ownership costs", "One-time and recurring costs for both options, with the assumptions shown.")
    body += sec('''<div class="tablewrap"><table class="cmp"><caption>Illustrative example · USD · 5 years · mid-size pharma, 25k cases/year · synthetic figures</caption><thead><tr><th scope="col">Cost</th><th scope="col">Type</th><th scope="col">Build</th><th scope="col">Buy</th></tr></thead><tbody>
<tr><th scope="row">Staffing</th><td>Recurring</td><td>$1,400,000/yr</td><td>$350,000/yr</td></tr>
<tr><th scope="row">Infrastructure</th><td>Recurring</td><td>$220,000/yr</td><td>Included</td></tr>
<tr><th scope="row">Integration</th><td>One-time</td><td>$600,000</td><td>$180,000</td></tr>
<tr><th scope="row">Validation</th><td>One-time + per release</td><td>$400,000 + $120,000/yr</td><td>$90,000 + $30,000/yr</td></tr>
<tr><th scope="row">Upgrades</th><td>Recurring</td><td>$250,000/yr</td><td>Included</td></tr>
<tr><th scope="row">Subscription fees</th><td>Recurring</td><td>—</td><td>$600,000/yr</td></tr></tbody></table></div>''', head="Cost breakdown")
    body += sec('''<form class="calc" data-tco novalidate><fieldset><legend>Period</legend><label><input type="radio" name="yrs" value="3"> 3 years</label><label><input type="radio" name="yrs" value="5" checked> 5 years</label></fieldset>
<div class="cgrid"><div><p class="kicker">Build</p><label>One-time (USD)<input name="b1" inputmode="decimal" value="1000000"></label><label>Annual (USD)<input name="ba" inputmode="decimal" value="1990000"></label></div>
<div><p class="kicker">Buy</p><label>One-time (USD)<input name="s1" inputmode="decimal" value="270000"></label><label>Annual (USD)<input name="sa" inputmode="decimal" value="980000"></label></div></div>
<p class="err" role="alert" id="tcoerr"></p><div class="cout" aria-live="polite" id="tcoout"></div></form>''', cls="tint", head="Calculator", intro="Change inputs or the period. Totals recalculate. Negative amounts are rejected.")
    page(L, "/ownership-costs/", "Total cost of ownership: build vs buy", "Compare one-time and recurring costs of building or subscribing to a safety platform over 3 or 5 years.", body, [("/why-rxlogix/","Why RxLogix"),("/ownership-costs/","Ownership costs")])

def roi(L):
    body = pagehero(L, "Value", "Return on investment", "ROI = (benefit − cost) ÷ cost, over a stated period and baseline.")
    body += sec('''<form class="calc" data-roi novalidate><div class="cgrid"><label>Annual benefit (USD)<input name="ben" inputmode="decimal" value="150"></label><label>Annual cost (USD)<input name="cost" inputmode="decimal" value="100"></label></div><p class="err" role="alert" id="roierr"></p><div class="cout big" aria-live="polite" id="roiout"></div></form>''', head="Try it", intro="Benefit 150 and cost 100 give 50%. Zero cost shows unavailable.")
    body += sec(f'''<div class="two"><div><p class="kicker">Documented example</p><h3>Top-20 pharma case processing</h3><ul class="kv"><li>Baseline: pre-go-live case processing time</li><li>Benefit: 60% shorter processing time (customer-reported)</li><li>Cost: subscription and implementation</li><li>Period: 12 months after go-live</li></ul>{arrowlink(P(L,"/case-studies/top20-case-processing/"),"Read the case study")}</div><div><p class="kicker">Evidence rule</p><p class="say">Published ROI examples link to approved evidence in the claims register.</p></div></div>''', cls="tint")
    page(L, "/roi/", "ROI of a pharmacovigilance platform", "How to calculate ROI with baseline, benefit, cost and period, with an example.", body, [("/why-rxlogix/","Why RxLogix"),("/roi/","ROI")])

def regulatory(L):
    refs = [("European Medicines Agency","PV Signal, PV Reports, PV Analytics","Signal and Safety Analytics platform for the European Medicines Regulatory Network","Agreement 7 Dec 2023 · go-live 17 Dec 2025","RxLogix press releases; EMA EudraVigilance annual report 2025"),
            ("U.S. Food and Drug Administration","PV Signal, PV Reports","Data analytics and signal management, implemented with Booz Allen Hamilton","Agreement Nov 2018 · operational 4+ years","RxLogix company page; FDA presentation Feb 2020")]
    rh = "".join(f'<article class="regcard"><h3>{a}</h3><dl><dt>Products</dt><dd>{b}</dd><dt>Scope</dt><dd>{c}</dd><dt>Dates</dt><dd>{d}</dd><dt>Source</dt><dd>{e}</dd></dl></article>' for a,b,c,d,e in refs)
    body = pagehero(L, "Value", "Regulatory adoption", "Regulators use RxLogix for signal detection and safety analytics. Wording follows public announcements.")
    body += sec(f'<div class="regs">{rh}</div><p class="fine">References describe deployments and do not imply endorsement. Names and logos are suppressed when permission is missing.</p>')
    page(L, "/regulatory-adoption/", "Regulatory adoption: EMA and FDA", "Regulator use of RxLogix PV Signal and PV Reports, with scope and dates.", body, [("/why-rxlogix/","Why RxLogix"),("/regulatory-adoption/","Regulatory adoption")])

def innovation(L):
    opts = '<option value="">All products</option>' + "".join(f'<option value="{m["slug"]}">{m["name"]}</option>' for m in MODULES)
    rel = sorted(RELEASES, key=lambda r: r[0], reverse=True)
    rh = "".join(f'<li data-p="{p}" class="{s.lower()}"><span class="mono">{fmtdate(d)}</span><b>{n}</b><a href="{P(L,"/platform/"+p+"/")}">{MOD[p]["name"]}</a>{"<span class=chip>Planned</span>" if s=="Planned" else "<span class=\"chip g\">Released</span>"}</li>' for d,p,n,s in rel if s=="Released")
    ph = "".join(f'<li data-p="{p}"><span class="mono">{d}</span><b>{n}</b><a href="{P(L,"/platform/"+p+"/")}">{MOD[p]["name"]}</a><span class="chip">Planned</span></li>' for d,p,n,s in RELEASES if s=="Planned")
    body = pagehero(L, "Value", "Innovation", "Approved product updates, newest first. Planned features are listed separately.")
    body += sec(f'<div class="ftools"><label for="rf">Filter by product</label><select id="rf" data-relfilter>{opts}</select></div><ol class="releases" id="rlist">{rh}</ol>', head="Release history")
    body += sec(f'<ol class="releases planned">{ph}</ol>', cls="tint", head="Planned")
    page(L, "/innovation/", "Innovation and release history", "RxLogix product releases by date and module, with planned features labeled.", body, [("/why-rxlogix/","Why RxLogix"),("/innovation/","Innovation")])

def trust(L):
    items = [("Hosting","Cloud hosted on AWS with environments per customer, monitored 24×7 by Cloud Operations."),("Integrations","E2B, APIs, SFTP and AS2 to authorities, partners and internal systems."),("Migration","Structured data migration from legacy safety databases, including Argus-based systems, with reconciliation reports."),("Validation","GxP validation package per release; customers verify in their own environment."),("Security review","Questionnaires, penetration test summaries and policies shared under NDA after review.")]
    ih = "".join(f'<details><summary>{a}</summary><p>{b}</p></details>' for a,b in items)
    body = pagehero(L, U(L,"trust"), "Security and validation", "How we host, integrate, migrate, validate and secure your safety data.")
    body += sec(f'<div class="acc">{ih}</div>')
    body += sec('''<div class="two"><div><p class="kicker">Certifications</p><p>Only current certifications are shown, each with scope and dates, from the claims register. None are published in this preview.</p></div><div><p class="kicker">Restricted documents</p><form class="mini" data-trustreq novalidate><label>Work email<input type="email" name="email" autocomplete="email" required></label><label>Document<select name="doc"><option>Security package</option><option>Validation summary</option><option>Quality policy</option></select></label><button class="btn dark sm">Request review</button><p class="ok" role="status" hidden>Request received. Documents are shared after review, never by public link.</p><p class="err" role="alert"></p></form></div></div>''', cls="tint")
    page(L, "/trust/", "Trust Center: security and validation", "Hosting, integrations, migration, validation and security review at RxLogix.", body, [("/why-rxlogix/","Why RxLogix"),("/trust/",U(L,"trust"))])

# ------------------------------------------------------------------ interact
def citem(c, L):
    ty, slug, title, date, prod, dom, summ, ex = c
    st = ex.get("state","")
    act = {"webinar": ("Register" if st=="upcoming" else "Watch"), "event": ("Book" if st=="upcoming" else "Recap"), "podcast":"Listen","publication":"Open","case-study":"Read","insight":"Read","news":"Read"}[ty]
    return f'''<li data-type="{ty}" data-p="{prod}" data-d="{dom}" data-date="{date}"><a class="ccard" href="{P(L,TYPE_META[ty][1]+slug+"/")}"><p class="chip">{icon(TYPE_ICON[ty])}{TYPE_META[ty][0]}{" · Upcoming" if st=="upcoming" else ""}</p><h3>{esc(title)}</h3><p>{esc(summ)}</p><p class="meta"><span>{fmtdate(date)}</span><span>{MOD[prod]["name"]}</span><b>{act} {icon("arrow")}</b></p></a></li>'''

def interact(L):
    t = lambda a,b=None: T(L,a,b)
    tiles = "".join(f'<a class="ttile" href="{P(L,TYPE_META[ty][1])}">{icon(TYPE_ICON[ty])}<b>{esc(t(TYPE_META[ty][0],TYPE_META[ty][2]))}</b><span>{sum(1 for c in CONTENT if c[0]==ty)}</span></a>' for ty in ["webinar","case-study","event","podcast","insight","publication","news"])
    fo = '<option value="">All formats</option>' + "".join(f'<option value="{k}">{v[0]}</option>' for k,v in TYPE_META.items())
    po = '<option value="">All products</option>' + "".join(f'<option value="{m["slug"]}">{m["name"]}</option>' for m in MODULES)
    do = '<option value="">All domains</option>' + "".join(f'<option value="{d["slug"]}">{d["name"]}</option>' for d in DOMAINS)
    items = "".join(citem(c, L) for c in sorted(CONTENT, key=lambda c:c[3], reverse=True))
    body = pagehero(L, esc(U(L,"interact")), esc(t("Learn from the people who run drug safety","医薬品安全性の現場から学ぶ")), esc(t("Start with a format, or search and filter everything.","形式から探すか、すべてを検索・絞り込み。")))
    body += sec(f'<div class="tiles">{tiles}</div>', head=esc(t("Browse by format","形式で探す")))
    body += sec(f'''<form class="ifilters" data-ifilter role="search"><label>Keyword<input name="q" type="search" placeholder="e.g. signal detection"></label><label>Format<select name="type">{fo}</select></label><label>Product<select name="product">{po}</select></label><label>Domain<select name="domain">{do}</select></label><button type="reset" class="btn ghost sm">Clear all</button></form><p class="count" id="icount" aria-live="polite"></p><ul class="ccards" id="ilist">{items}</ul><div class="empty" id="iempty" hidden><p>No matches.</p><button class="btn dark sm" data-ireset>Reset filters</button></div>''', cls="tint", head=esc(t("All content","すべてのコンテンツ")))
    page(L, "/interact/", t("Interact: webinars, case studies, events and podcasts","インタラクト"), t("Search and filter RxLogix case studies, webinars, podcasts, events, publications, insights and news.","事例、ウェビナー、イベントなどを検索。"), body, [("/interact/",U(L,"interact"))], kind="interact")

def type_index(L, ty):
    name, path, ja = TYPE_META[ty]
    lst = [c for c in CONTENT if c[0]==ty]
    body = pagehero(L, esc(U(L,"interact")), esc(T(L,name,ja)), esc({"case-study":"Challenge, solution, module and measured outcome.","webinar":"Register for upcoming sessions or watch recordings with captions.","event":"Where to meet RxLogix next, and what happened before.","podcast":"Conversations on drug safety, with transcripts.","insight":"Articles on regulation, AI and safety operations.","publication":"Documents with file type and size.","news":"Company and product announcements."}[ty]))
    if ty in ("webinar","event"):
        up = sorted([c for c in lst if c[7].get("state")=="upcoming"], key=lambda c:c[3])
        past = sorted([c for c in lst if c[7].get("state")!="upcoming"], key=lambda c:c[3], reverse=True)
        body += sec(f'<ul class="ccards">{"".join(citem(c,L) for c in up)}</ul>', head="Upcoming")
        body += sec(f'<ul class="ccards">{"".join(citem(c,L) for c in past)}</ul>', cls="tint", head="Recordings" if ty=="webinar" else "Past events")
    else:
        lst = sorted(lst, key=lambda c:c[3], reverse=True)
        body += sec(f'<ul class="ccards">{"".join(citem(c,L) for c in lst)}</ul>')
    page(L, path, name, f"RxLogix {name.lower()}.", body, [("/interact/",U(L,"interact")),(path,T(L,name,ja))])

def content_detail(L, c):
    ty, slug, title, date, prod, dom, summ, ex = c
    name, path, ja = TYPE_META[ty]
    st = ex.get("state","")
    if ty == "case-study":
        inner = f'''<div class="cs"><div><p class="kicker">Challenge</p><p>{ex["challenge"]}</p><p class="kicker">Solution</p><p>{ex["solution"]}</p><p class="kicker">Measured outcome</p><p class="say">{ex["outcome"]}</p></div><aside class="side"><dl><dt>Module</dt><dd><a href="{P(L,"/platform/"+prod+"/")}">{MOD[prod]["name"]}</a></dd><dt>Scope</dt><dd>{ex["scope"]}</dd><dt>Period</dt><dd>{ex["period"]}</dd><dt>Source</dt><dd>{ex["source"]}</dd></dl>{btn(demo_href(L,prod),U(L,"demo"),"cta",'data-demo')}</aside></div>'''
    elif ty == "webinar":
        if st == "upcoming":
            inner = f'''<div class="cs"><div><p class="say">{summ}</p><form class="mini" data-register novalidate><label>Name<input name="name" autocomplete="name" required></label><label>Work email<input type="email" name="email" autocomplete="email" required></label><button class="btn cta">Register</button><p class="ok" role="status" hidden>You are registered. A calendar invite with the joining link will follow.</p><p class="err" role="alert"></p></form></div><aside class="side"><dl><dt>Date</dt><dd>{fmtdate(date)}, 11:00 {ex["tz"]}</dd><dt>Speaker</dt><dd>{ex["speaker"]}</dd><dt>Length</dt><dd>{ex["length"]}</dd><dt>Product</dt><dd>{MOD[prod]["name"]}</dd></dl></aside></div>'''
        else:
            inner = f'''<div class="cs"><div><div class="vplayer" role="region" aria-label="Recording"><div class="vposter"><button class="fplay" data-vplay aria-label="Play recording">{icon("play")}</button><p>{ex["length"]} · captions available</p></div><p class="vnote" hidden>Recording file connects from the video host. The transcript below stays available.</p></div><details open><summary>Transcript</summary><p>[00:00] Welcome. Today we look at {title.lower()}. [02:10] Why scale changes signal detection. [14:30] Reducing false positives with ranking and evidence packs. [31:00] What sponsors can borrow. [45:20] Questions.</p></details></div><aside class="side"><dl><dt>Recorded</dt><dd>{fmtdate(date)} ({ex["tz"]})</dd><dt>Speaker</dt><dd>{ex["speaker"]}</dd><dt>Product</dt><dd><a href="{P(L,"/platform/"+prod+"/")}">{MOD[prod]["name"]}</a></dd></dl><p class="muted">Registration closed.</p></aside></div>'''
    elif ty == "event":
        inner = f'''<div class="cs"><div><p class="say">{summ}</p>{'<button class="btn cta" data-book>Book a meeting</button><p class="ok" role="status" hidden>Thanks. The team will confirm a meeting slot.</p>' if st=="upcoming" else '<p class="muted">This event has ended. Booking is closed.</p>'}</div><aside class="side"><dl><dt>Date</dt><dd>{fmtdate(date)} ({ex["tz"]})</dd><dt>Venue</dt><dd>{ex["venue"]}</dd><dt>Meeting link</dt><dd>Shared on booking</dd></dl></aside></div>'''
    elif ty == "podcast":
        inner = f'''<div class="cs"><div><div class="aplayer" data-aplayer><button class="ibtn" data-aplay aria-label="Play">{icon("play")}</button><input type="range" min="0" max="100" value="0" aria-label="Seek" data-aseek><span class="mono" data-atime>0:00 / {ex["length"]}</span></div><p class="vnote" data-anote hidden>Audio is unavailable in this preview. The transcript is below.</p><details open><summary>Transcript</summary><p>Host: Welcome to the RxLogix podcast. Today: {title.lower()}. Guest: Thanks for having me. The short answer is data quality and reviewer time…</p></details></div><aside class="side"><dl><dt>Guest</dt><dd>{ex["guest"]}</dd><dt>Topic</dt><dd>{MOD[prod]["name"]}</dd><dt>Duration</dt><dd>{ex["length"]}</dd><dt>Published</dt><dd>{fmtdate(date)}</dd></dl></aside></div>'''
    elif ty == "insight":
        rel = [x for x in CONTENT if x[0]=="insight" and x[1]!=slug][:2]
        relh = "".join(f'<li><a href="{P(L,"/insights/"+r[1]+"/")}">{r[2]}</a></li>' for r in rel)
        inner = f'''<div class="cs"><article class="prose"><p class="say">{summ}</p><p>Regulators expect safety systems to show who decided what, when, and on what evidence. This article sets out the practical steps safety teams can take now, and where a platform helps.</p><h2>What changes</h2><p>Responsibilities, timelines and documentation expectations shift. SOPs, role definitions and vendor agreements need updating.</p><h2>What to do next</h2><p>Map each obligation to a workflow step and an owner, and make sure your system records both.</p></article><aside class="side"><dl><dt>Author</dt><dd>{ex["author"]}</dd><dt>Date</dt><dd>{fmtdate(date)}</dd><dt>Topic</dt><dd>{ex["topic"]}</dd><dt>Product</dt><dd><a href="{P(L,"/platform/"+prod+"/")}">{MOD[prod]["name"]}</a></dd></dl><p class="kicker">Related</p><ul class="plain">{relh}</ul></aside></div>'''
    elif ty == "publication":
        inner = f'''<div class="cs"><div><p class="say">{summ}</p><a class="btn dark" href="#doc">Open document ({ex["ftype"]}, {ex["size"]})</a><div class="prose" id="doc"><h2>{title}</h2><p>Accessible HTML version of the document. The tagged {ex["ftype"]} links here once uploaded to the CMS.</p></div></div><aside class="side"><dl><dt>Date</dt><dd>{fmtdate(date)}</dd><dt>File</dt><dd>{ex["ftype"]} · {ex["size"]}</dd></dl></aside></div>'''
    else:
        inner = f'<article class="prose"><p class="muted">{fmtdate(date)}</p><p class="say">{summ}</p><p>For more information, contact the RxLogix team or request a demonstration.</p>{arrowlink(P(L,"/news/"),"All news")}</article>'
    body = pagehero(L, f'{icon(TYPE_ICON[ty])} {name}', esc(title), esc(summ) if ty!="news" else fmtdate(date))
    body += sec(inner)
    page(L, f"{path}{slug}/", title, summ, body, [("/interact/",U(L,"interact")),(path,name),(f"{path}{slug}/",title)], kind=ty)

# ------------------------------------------------------------------ company
def company(L):
    t = lambda a,b=None: T(L,a,b)
    ms = [("2010","RxLogix founded by Raj More"),("2018","FDA agreement for PV Signal and PV Reports, with Booz Allen Hamilton"),("2023","Software agreement with the European Medicines Agency"),("Dec 2025","EMA goes live on PV Signal and PV Reports"),("Apr 2026","PVOne.AI, the fourth generation, with agentic AI")]
    mh = "".join(f'<li><span class="mono">{a}</span><p>{b}</p></li>' for a,b in ms)
    links = "".join(f'<a class="mcard" href="{P(L,p)}"><h3>{a}</h3><p>{b}</p></a>' for p,a,b in [("/leadership/","Leadership","The team behind the platform."),("/locations/","Locations","Offices in the US, UK, India and Japan."),("/careers/","Careers","Open roles by location and team."),("/partners/","Partners","CROs, BPOs and implementation partners."),("/contact/","Contact","Reach the right team.")])
    body = pagehero(L, esc(U(L,"company")), esc(t("Technology that keeps patients safe","患者の安全を守るテクノロジー")), esc(t("We deliver innovative products, services and technology that advance pharmacovigilance and public health.","ファーマコビジランスと公衆衛生を前進させる製品・サービス・技術を提供します。")))
    body += sec(f'<ol class="timeline">{mh}</ol>', head="Milestones")
    body += sec('<div class="stats"><div><b>105+</b><span>clients</span></div><div><b>5</b><span>countries with offices</span></div><div><b>2010</b><span>founded</span></div></div>', cls="tint", head="Global presence")
    body += sec(f'<div class="mcards rel">{links}</div>')
    page(L, "/company/", t("About RxLogix","RxLogixについて"), t("RxLogix purpose, milestones and global presence.","RxLogixの目的、沿革、グローバル拠点。"), body, [("/company/",U(L,"company"))])

def leadership(L):
    cards = ""
    for i,(n,r,b) in enumerate(LEADERS):
        ini = "".join(w[0] for w in n.split()[:2])
        cards += f'<li><button class="leader" data-bio="b{i}" aria-haspopup="dialog"><span class="mono av">{ini}</span><b>{n}</b><span>{r}</span></button><template id="b{i}"><h2>{n}</h2><p class="muted">{r}</p><p>{b}</p></template></li>'
    body = pagehero(L, U(L,"company"), "Leadership", "Select a profile to read the biography.")
    body += sec(f'<ul class="leaders">{cards}</ul><p class="fine">Portraits added from the approved photo set. Profiles unpublished in the CMS disappear here.</p>')
    body += '<div class="bio" id="bio" role="dialog" aria-modal="true" aria-labelledby="bioh" hidden><div class="biobox"><button class="ibtn" data-bio-close aria-label="Close">'+icon("x")+'</button><div id="biobody"></div></div></div>'
    page(L, "/leadership/", "Leadership team", "RxLogix leadership: names, roles and biographies.", body, [("/company/",U(L,"company")),("/leadership/","Leadership")])

def locations(L):
    regs = ["Americas","Europe","Asia Pacific"]
    fb = '<button aria-pressed="true" data-reg="all">All</button>' + "".join(f'<button aria-pressed="false" data-reg="{r}">{r}</button>' for r in regs)
    items = "".join(f'<li data-reg="{r}"><p class="kicker">{c}</p><h3>{city}</h3><p>{kind}</p><a href="{P(L,"/contact/")}">Contact this office {icon("arrow")}</a></li>' for r,c,city,kind in LOCATIONS)
    body = pagehero(L, U(L,"company"), "Locations", "Offices grouped by country. Filter by region.")
    body += sec(f'<div class="filters" role="group" aria-label="Region" data-locs>{fb}</div><ul class="locs" id="llist">{items}</ul><p class="fine">Street addresses and contact links confirmed by Operations before launch.</p>')
    page(L, "/locations/", "Office locations", "RxLogix offices in the United States, United Kingdom, India and Japan.", body, [("/company/",U(L,"company")),("/locations/","Locations")])

def careers(L):
    locs = sorted(set(j[1] for j in JOBS)); teams = sorted(set(j[2] for j in JOBS))
    lo = '<option value="">All locations</option>' + "".join(f'<option>{x}</option>' for x in locs)
    to = '<option value="">All teams</option>' + "".join(f'<option>{x}</option>' for x in teams)
    items = "".join(f'<li data-loc="{l}" data-team="{tm}"><div><b>{n}</b><span>{l} · {tm}</span></div><a class="btn ghost sm" href="https://rxlogix.com/careers/" rel="noopener">Apply {icon("arrow")}</a></li>' for n,l,tm in JOBS)
    body = pagehero(L, U(L,"company"), "Careers", "Help keep patients safe. Filter open roles by location and team.")
    body += sec(f'<div class="ftools" data-jobs><label>Location<select name="loc">{lo}</select></label><label>Team<select name="team">{to}</select></label></div><p class="count" id="jcount" aria-live="polite"></p><ul class="jobs" id="jlist">{items}</ul><div class="empty" id="jempty" hidden><p>No open roles match.</p><button class="btn dark sm" data-jreset>Reset</button></div>')
    page(L, "/careers/", "Careers at RxLogix", "Open roles at RxLogix by location and team.", body, [("/company/",U(L,"company")),("/careers/",U(L,"careers"))])

def partners(L):
    body = pagehero(L, U(L,"company"), "Partners", "Grow with RxLogix as a CRO, BPO, implementation or technology partner.")
    body += sec('<div class="whys"><div class="why"><h3>Service partners</h3><p>CROs and BPOs running safety operations on RxLogix.</p></div><div class="why"><h3>Implementation partners</h3><p>Consultancies delivering migrations and go-lives.</p></div><div class="why"><h3>Technology partners</h3><p>Data, AI and integration providers.</p></div></div>')
    body += sec('''<form class="form" data-partner novalidate><div class="fgrid2"><label>Name<input name="name" autocomplete="name" required></label><label>Work email<input type="email" name="email" autocomplete="email" required></label><label>Organization<input name="org" autocomplete="organization" required></label><label>Partnership type<select name="type"><option>Service partner</option><option>Implementation partner</option><option>Technology partner</option></select></label></div><button class="btn cta">Send partner inquiry</button><p class="ok" role="status" hidden></p><p class="err" role="alert"></p></form>''', cls="tint", head="Partner inquiry", intro="Goes to the partner team. This is not a demo request.")
    page(L, "/partners/", "Partner with RxLogix", "Partnership options and partner inquiries.", body, [("/company/",U(L,"company")),("/partners/","Partners")])

def contact(L):
    t = lambda a,b=None: T(L,a,b)
    opts = [("sales",t("Sales","営業"),t("Pricing, demos and proposals.","価格、デモ、提案。"),P(L,"/request-a-demo/")),("support",t("Customer support","カスタマーサポート"),t("Existing customers: the support portal.","既存のお客様：サポートポータル。"),"#support"),("careers",t("Careers","採用"),t("Open roles and applications.","募集職種と応募。"),P(L,"/careers/")),("partners",t("Partners","パートナー"),t("Partnership inquiries.","パートナーシップのお問い合わせ。"),P(L,"/partners/")),("safety",t("Report a side effect","副作用の報告"),t("Safety reports go to trained staff, not marketing.","安全性報告はマーケティングではなく専門スタッフへ。"),P(L,"/safety-reporting/"))]
    oh = "".join(f'<a class="route{" safety" if k=="safety" else ""}" href="{h}" data-route="{k}">{icon("shield" if k=="safety" else "arrow")}<b>{a}</b><span>{b}</span></a>' for k,a,b,h in opts)
    body = pagehero(L, U(L,"footer_contact"), esc(t("How can we help?","ご用件をお選びください")), esc(t("Choose a purpose and we route you to the right team.","目的を選ぶと適切なチームにつなぎます。")))
    body += sec(f'<div class="routes">{oh}</div><div class="supportbox" id="support"><p class="kicker">Support</p><p>Existing customers log tickets in the RxLogix support portal. Critical issues: 24×7 help desk.</p></div>')
    page(L, "/contact/", t("Contact RxLogix","お問い合わせ"), t("Contact sales, support, careers, partners or report a side effect.","営業、サポート、採用、パートナー、副作用報告への連絡。"), body, [("/contact/",U(L,"footer_contact"))], translated=True)

# ------------------------------------------------------------------ demo
def demo(L):
    t = lambda a,b=None: T(L,a,b)
    countries = ["United States","United Kingdom","Germany","France","Switzerland","Netherlands","Japan","India","China","South Korea","Canada","Australia","Brazil","Other"]
    co = f'<option value="">{esc(t("Select","選択"))}</option>' + "".join(f'<option>{c}</option>' for c in countries)
    po = f'<option value="">{esc(t("Not sure yet","未定"))}</option>' + "".join(f'<option value="{m["slug"]}">{m["name"]}</option>' for m in MODULES) + '<option value="pvone-ai">PVOne.AI</option>'
    do = f'<option value="">{esc(t("Any","指定なし"))}</option>' + "".join(f'<option value="{d["slug"]}">{esc(t(d["name"],d["ja"]))}</option>' for d in DOMAINS)
    body = f'''<section class="demo"><div class="wrap dgrid2"><div class="dcopy"><p class="eyebrow">{esc(U(L,"demo"))}</p><h1>{esc(t("See RxLogix on your workflow","あなたのワークフローでRxLogixを"))}</h1><p class="lead">{esc(t("Thirty minutes with a product specialist. We reply within one business day.","製品スペシャリストと30分。1営業日以内にご連絡します。"))}</p>
<ul class="ticks"><li>{icon("check")}{esc(t("Tailored to your product and domain","製品と領域に合わせて"))}</li><li>{icon("check")}{esc(t("Synthetic data, no patient information","架空データ、患者情報なし"))}</li><li>{icon("check")}{esc(t("No obligation","義務なし"))}</li></ul>
<div class="safetynote">{icon("shield")}<p>{esc(t("Reporting a side effect? Do not use this form.","副作用の報告ですか？このフォームは使用しないでください。"))} <a href="{P(L,"/safety-reporting/")}">{esc(t("Report it here","こちらから報告"))}</a></p></div></div>
<form class="form" id="demoform" data-demoform novalidate>
<div class="errsum" id="errsum" role="alert" tabindex="-1" hidden></div>
<div class="fgrid2">
<div class="f"><label for="fn">{esc(t("First name","名"))} *</label><input id="fn" name="first" autocomplete="given-name" required aria-describedby="fn-e"><p class="ferr" id="fn-e"></p></div>
<div class="f"><label for="ln">{esc(t("Last name","姓"))} *</label><input id="ln" name="last" autocomplete="family-name" required aria-describedby="ln-e"><p class="ferr" id="ln-e"></p></div>
<div class="f"><label for="em">{esc(t("Work email","勤務先メール"))} *</label><input id="em" name="email" type="email" autocomplete="email" required aria-describedby="em-e"><p class="ferr" id="em-e"></p></div>
<div class="f"><label for="org">{esc(t("Organization","組織名"))} *</label><input id="org" name="org" autocomplete="organization" required aria-describedby="org-e"><p class="ferr" id="org-e"></p></div>
<div class="f"><label for="ct">{esc(t("Country","国"))} *</label><select id="ct" name="country" autocomplete="country-name" required aria-describedby="ct-e">{co}</select><p class="ferr" id="ct-e"></p></div>
<div class="f"><label for="pr">{esc(t("Product interest","関心のある製品"))}</label><select id="pr" name="product">{po}</select></div>
<div class="f"><label for="dm">{esc(t("Domain","領域"))}</label><select id="dm" name="domain">{do}</select></div>
</div>
<label class="chk"><input type="checkbox" name="consent" value="yes"> <span>{esc(t("Send me occasional product news. Optional, withdraw any time.","製品ニュースを受け取る（任意、いつでも停止可）。"))}</span></label>
<p class="fine">{esc(t("We use these details only to arrange your demo.","この情報はデモの手配にのみ使用します。"))} <a href="{P(L,"/privacy/")}">{U(L,"privacy")}</a> · <a href="{P(L,"/safety-reporting/")}">{U(L,"safety")}</a></p>
<button class="btn cta lg" type="submit" id="dsub">{esc(t("Request my demo","デモを依頼する"))}</button>
<div class="ferr big" id="dfail" role="alert" hidden><p>{esc(t("We could not save your request. Nothing was submitted.","リクエストを保存できませんでした。送信されていません。"))}</p><button type="button" class="btn dark sm" data-retry>{esc(t("Retry","再試行"))}</button></div>
</form></div></section>'''
    page(L, "/request-a-demo/", t("Request a demo","デモを依頼"), t("Request a tailored RxLogix demo.","RxLogixのデモを依頼。"), body, [("/request-a-demo/",U(L,"demo"))], kind="demo", translated=True)
    body = f'''<section class="demo"><div class="wrap narrow"><div class="confirm" data-confirm><p class="tag hu">{icon("check")} {esc(t("Request received","受付完了"))}</p><h1>{esc(t("Thank you. Your demo request is saved.","ありがとうございます。デモ依頼を保存しました。"))}</h1>
<dl><dt>{esc(t("Reference","受付番号"))}</dt><dd class="mono" id="cref">—</dd><dt>{esc(t("Product","製品"))}</dt><dd id="cprod">—</dd><dt>{esc(t("Received","受付日時"))}</dt><dd id="ctime">—</dd></dl>
<p class="lead">{esc(t("Next step: a specialist emails you within one business day to schedule 30 minutes.","次のステップ：1営業日以内にスペシャリストから日程調整のメールが届きます。"))}</p>
<p class="muted" id="cnone" hidden>{esc(t("No request found in this browser. Nothing new was created.","このブラウザにリクエストはありません。新規作成はされていません。"))}</p>
<div class="acts">{btn(P(L,"/"),t("Back to home","ホームに戻る"),"dark")}<a class="btn ghost" id="cback" href="{P(L,"/platform/")}">{esc(t("Return to where you were","元のページに戻る"))}</a></div>
<details class="sfprev"><summary>{esc(t("Integration preview (staging): Salesforce payload","連携プレビュー（ステージング）：Salesforce"))}</summary><pre id="cpayload"></pre></details></div></div></section>'''
    page(L, "/confirmation/", t("Demo request received","デモ依頼を受け付けました"), t("Your RxLogix demo request reference.","デモ依頼の受付番号。"), body, [], kind="confirm", noindex=True, translated=True)

# ------------------------------------------------------------------ utilities
def site_search(L):
    t = lambda a,b=None: T(L,a,b)
    body = pagehero(L, esc(U(L,"search")), esc(t("Search RxLogix","RxLogixを検索")), esc(t("Products, domains, webinars and more. Abbreviations like PVR and PVCM work.","製品、領域、ウェビナーなど。PVRやPVCMなどの略称も使えます。")))
    body += sec(f'''<form class="bigsearch" role="search" action="" data-bigsearch><label class="vh" for="bq">{U(L,"search")}</label><input id="bq" name="q" type="search" placeholder="{esc(t("Try “aggregate reporting” or “PVR”","「aggregate reporting」や「PVR」で検索"))}"><button class="btn cta">{U(L,"search")}</button></form><p class="didyou" id="didyou" hidden></p><ol class="results" id="results" aria-live="polite"></ol><div class="empty" id="sempty" hidden><p>{esc(t("No results. Try a category:","結果がありません。カテゴリから探す:"))}</p><div class="chips"><a href="{P(L,"/platform/")}">{U(L,"platform")}</a><a href="{P(L,"/solutions/")}">{U(L,"solutions")}</a><a href="{P(L,"/interact/")}">{U(L,"interact")}</a><a href="{P(L,"/contact/")}">{U(L,"footer_contact")}</a></div></div>''')
    page(L, "/site-search/", t("Search","検索"), t("Search the RxLogix website.","RxLogixサイト内検索。"), body, [("/site-search/",U(L,"search"))], kind="search", noindex=True, translated=True)

def privacy(L):
    body = pagehero(L, U(L,"privacy"), "Privacy and cookie preferences", "Choose which optional cookies we may use. Change your mind any time.")
    body += sec('''<div class="prefs" data-prefs><div class="pref"><div><b>Essential</b><p>Security, language and form protection. Always on.</p></div><span class="chip g">Always on</span></div><div class="pref"><div><b>Analytics</b><p>Anonymous page and journey events (product_view, film_start, demo_start…). No form values are ever sent.</p></div><label class="switch"><input type="checkbox" id="pref-an"><span>Allow</span></label></div><div class="acts"><button class="btn dark" data-pref-save>Save preferences</button><button class="btn ghost" data-consent="withdraw">Withdraw consent</button></div><p class="ok" role="status" id="prefok" hidden>Saved.</p></div>''')
    body += sec('<div class="acc"><details><summary>Regional notices</summary><p>EU/UK (GDPR), US state laws and Japan (APPI) notices apply by region. Where consent is required, optional tracking waits for approval and stops after withdrawal.</p></details><details><summary>Retention</summary><p>Demo requests are kept for the period set in the approved retention policy, then deleted.</p></details><details><summary>Your rights</summary><p>Access, correction and deletion requests go to the privacy team.</p></details></div>', cls="tint")
    page(L, "/privacy/", "Privacy and cookie preferences", "RxLogix privacy notice and cookie preferences.", body, [("/privacy/",U(L,"privacy"))], kind="privacy")

def safety(L):
    t = lambda a,b=None: T(L,a,b)
    body = pagehero(L, esc(U(L,"safety")), esc(t("Reporting a side effect","副作用の報告")), esc(t("RxLogix makes safety software. To report a side effect of a medicine, contact the company that makes it or your regulator.","RxLogixは安全性ソフトウェアの企業です。医薬品の副作用は、製造販売元または規制当局へ報告してください。")), cls="safetyhero")
    body += sec(f'''<div class="routes"><a class="route" href="https://www.fda.gov/safety/medwatch-fda-safety-information-and-adverse-event-reporting-program" rel="noopener">{icon("arrow")}<b>United States</b><span>FDA MedWatch</span></a><a class="route" href="https://www.adrreports.eu/en/report_side_effect.html" rel="noopener">{icon("arrow")}<b>European Union</b><span>National competent authority (EMA list)</span></a><a class="route" href="https://www.pmda.go.jp/safety/reports/patients/0024.html" rel="noopener">{icon("arrow")}<b>Japan</b><span>PMDA</span></a></div>
<div class="supportbox"><p class="kicker">{esc(t("Sent a report to us by mistake?","誤ってこちらに報告した場合"))}</p><p>{esc(t("Misdirected reports are routed to trained staff under our approved procedure. We record receipt time and forward securely. Case details never enter marketing systems or analytics.","誤送信された報告は承認済み手順に従い専門スタッフに回送されます。受領時刻を記録し安全に転送します。症例の詳細がマーケティングや分析に入ることはありません。"))}</p><p><b>safety@rxlogix.com</b> ({esc(t("monitored by the safety team","安全性チームが対応"))})</p></div>''')
    page(L, "/safety-reporting/", t("Report a side effect","副作用の報告"), t("How to report a side effect, and what happens to reports sent to RxLogix by mistake.","副作用の報告方法。"), body, [("/safety-reporting/",U(L,"safety"))], kind="safety", translated=True)

def notfound():
    for L in ["en","ja"]:
        t = lambda a,b=None: T(L,a,b)
        body = f'''<section class="nf"><div class="wrap narrow"><p class="mono big">404</p><h1>{esc(t("This page isn’t here","ページが見つかりません"))}</h1><p class="lead">{esc(t("The link may be old. Try one of these:","リンクが古い可能性があります。こちらをお試しください:"))}</p>
<form class="bigsearch" role="search" action="{P(L,"/site-search/")}"><label class="vh" for="nq">{U(L,"search")}</label><input id="nq" name="q" type="search"><button class="btn cta">{U(L,"search")}</button></form>
<div class="acts">{btn(P(L,"/"),U(L,"home"),"dark")}{btn(P(L,"/contact/"),U(L,"footer_contact"),"ghost")}</div></div></section>'''
        global OUT
        page(L, "/404-page/", "Page not found", "Page not found", body, [], kind="404", noindex=True, translated=True)
    # move generated 404 pages to Vercel's 404.html
    shutil.move(os.path.join(OUT,"404-page","index.html"), os.path.join(OUT,"404.html"))
    os.makedirs(os.path.join(OUT,"ja"), exist_ok=True)
    shutil.move(os.path.join(OUT,"ja","404-page","index.html"), os.path.join(OUT,"ja","404.html"))
    shutil.rmtree(os.path.join(OUT,"404-page")); shutil.rmtree(os.path.join(OUT,"ja","404-page"))

def qa():
    reqs = json.load(open("reqs.json"))
    reqs = [r for r in reqs if re.match(r"^[A-Z]{3}-\d\d$", r["id"])]
    status = {}
    backend = {"DEM-05","DEM-06","DEM-07","DEL-01","DEL-02","DEL-04","DEL-08","DEL-09","DEL-10","DEL-12","DEL-13","DEL-14","USA-12","USA-13","USA-14","USA-15"}
    client = {"HOM-02","HOM-08","COM-02","COM-03","UTI-02","DEL-05","DEL-06","DEL-07","PLA-04"}
    rows = ""
    for r in reqs:
        st = "Backend / launch phase" if r["id"] in backend else ("Built · needs client asset or sign-off" if r["id"] in client else "Built in prototype")
        cls = "o" if r["id"] in client else ("" if r["id"] in backend else "g")
        p = r["path"] or ""
        link = f'<a href="{p}">{p}</a>' if p.startswith("/") else esc(p)
        rows += f'<tr data-area="{esc(r["area"])}"><td class="mono">{r["id"]}</td><td>{esc(r["area"])}</td><td>{esc(r["feature"])}</td><td>{link}</td><td><span class="chip {cls}">{st}</span></td></tr>'
    areas = sorted(set(r["area"] for r in reqs))
    fo = '<option value="">All areas</option>' + "".join(f'<option>{a}</option>' for a in areas)
    n_b = sum(1 for r in reqs if r["id"] not in backend and r["id"] not in client)
    body = pagehero("en", "QA · noindex", "Requirement traceability", f"All {len(reqs)} requirements from RxLogix_Website_Requirements.xlsx mapped to this build. {n_b} built and testable now, {len(client & set(r['id'] for r in reqs))} need a client asset or sign-off, {len(backend & set(r['id'] for r in reqs))} belong to the CMS / Salesforce / launch phase.")
    body += sec(f'<div class="ftools"><label for="qf">Area</label><select id="qf" data-qafilter>{fo}</select></div><div class="tablewrap"><table class="cmp qa"><thead><tr><th>ID</th><th>Area</th><th>Feature</th><th>Path</th><th>Status</th></tr></thead><tbody id="qrows">{rows}</tbody></table></div>')
    body += sec('<h3>Analytics event log (this browser)</h3><p>Events fire only after analytics consent. Field values are never included.</p><pre id="evlog" class="evlog">—</pre>', cls="tint")
    page("en", "/qa/", "Requirement traceability", "QA traceability", body, [("/qa/","QA")], kind="qa", noindex=True)

# ------------------------------------------------------------------ build
def main():
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    for L in ["en","ja"]:
        home(L); platform(L); architecture(L)
        for m in MODULES: module_page(L, m)
        solutions(L)
        for d in DOMAINS: domain_page(L, d)
        pvone(L); agents(L); governance(L)
        why(L); build_vs_buy(L); ownership(L); roi(L); regulatory(L); innovation(L); trust(L)
        interact(L)
        for ty in TYPE_META: type_index(L, ty)
        for c in CONTENT: content_detail(L, c)
        company(L); leadership(L); locations(L); careers(L); partners(L); contact(L)
        demo(L); site_search(L); privacy(L); safety(L)
    notfound(); qa()
    shutil.copytree("assets", os.path.join(OUT, "assets"))
    # search index (EN, de-duplicated by url+alias)
    seen = set(); idx = []
    for s in SEARCH:
        key = (s["u"], s.get("a",""))
        if key in seen: continue
        seen.add(key); idx.append(s)
    for d in DOMAINS:
        idx.append(dict(t=d["name"], d=d["desc"], u=f"/solutions/{d['slug']}/", k="alias", a=d["task"]))
    json.dump(idx, open(os.path.join(OUT,"assets","search.json"),"w"), ensure_ascii=False)
    sm = "".join(f'<url><loc>{SITE}{p}</loc><xhtml:link rel="alternate" hreflang="en" href="{SITE}{p[3:] if p.startswith("/ja/") else p}"/><xhtml:link rel="alternate" hreflang="ja" href="{SITE}{p if p.startswith("/ja/") else "/ja"+p}"/></url>' for L,p in PAGES)
    open(os.path.join(OUT,"sitemap.xml"),"w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">{sm}</urlset>')
    open(os.path.join(OUT,"robots.txt"),"w").write(f"User-agent: *\nAllow: /\nDisallow: /qa/\nDisallow: /confirmation/\nSitemap: {SITE}/sitemap.xml\n")
    json.dump({"cleanUrls": True, "trailingSlash": True, "headers":[{"source":"/(.*)","headers":[{"key":"X-Content-Type-Options","value":"nosniff"},{"key":"Referrer-Policy","value":"strict-origin-when-cross-origin"},{"key":"X-Frame-Options","value":"SAMEORIGIN"},{"key":"Strict-Transport-Security","value":"max-age=63072000"}]}]}, open(os.path.join(OUT,"vercel.json"),"w"), indent=1)
    n = sum(len(f) for _,_,f in os.walk(OUT))
    print("pages", len(PAGES), "files", n)

if __name__ == "__main__":
    main()
