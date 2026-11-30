"""Bouwt rapport.html: een overzicht voor iedereen (foto's, interactieve 3D, resultaten, vereenvoudigingen).
Het 3D-model (rapport/bovenkerk.glb, export uit SolidCraft) wordt in de HTML ingebed, zodat het bestand
zonder webserver opent. Afbeeldingen komen uit screenshots/, snijbestanden/ en rapport/.
De 3D-viewer gebruikt three.js van jsDelivr (internet nodig); foto's van de echte kerk komen van Wikimedia Commons."""
import base64, json, os, csv, re
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf8"))
P, M = J("panels.json"), J("maaswerk.json")
steps, mont, subs = J("bouwstappen.json"), J("montage.json"), J("subassemblages.json")

# ---------- gegevens voor de viewer
stap = {o.split(" ", 1)[0]: s["stap"] for s in steps for o in s["onderdelen"]}
richting = {}
for e in mont["volgorde"]:
    for c in e["codes"]: richting[c] = e["richting"]
for g, info in mont["subassemblages"].items():
    for e in info["volgorde"]:
        for c in e["codes"]: richting[c] = e["richting"]
data = dict(stap=stap, richting=richting, titels={s["stap"]: s["titel"] for s in steps})

# ---------- statistieken
per = sum(Polygon(p["outline"][0], p["outline"][1:]).length for p in P + M)
area = sum(Polygon(p["outline"][0], p["outline"][1:]).area for p in P)
slots = sum(1 for p in P for r in p["outline"][1:] if Polygon(r).area < 60 and len(r) <= 6)
nplates = len([f for f in os.listdir(os.path.join(HERE, "snijbestanden")) if f.endswith(".svg")])
bag = J("bron/data/bag3d.json")["feature"]["CityObjects"]["NL.IMBAG.Pand.0166100000016074"]["attributes"]

glb = base64.b64encode(open(os.path.join(HERE, "rapport", "bovenkerk.glb"), "rb").read()).decode()

def img(src, alt, cap=""):
    return f'<figure><img src="{src}" alt="{alt}" loading="lazy"><figcaption>{cap or alt}</figcaption></figure>'

stap_html = "".join(
    f'<div class="step"><img src="screenshots/stap_{s["stap"]}.png" alt="bouwstap {s["stap"]}" loading="lazy">'
    f'<div><b>Stap {s["stap"]}</b> – {s["titel"]}<br><span class="muted">{len(s["onderdelen"])} onderdelen'
    + (f' · subassemblages: {", ".join(s["subassemblages"])}' if s["subassemblages"] else "") + "</span></div></div>"
    for s in steps)
sub_html = "".join(
    f'<figure><img src="screenshots/sub_{re.sub(r"[^a-z0-9]+", "_", g.lower()).strip("_")}.png" alt="{g}" loading="lazy">'
    f'<figcaption><b>{g}</b> · {len(cs)} onderdelen</figcaption></figure>' for g, cs in subs)

HTML = r"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bovenkerk Kampen maquette</title>
<style>
:root{--bg:#f7f4ee;--card:#fffdf9;--ink:#2b2622;--muted:#6f655b;--line:#e3dccf;--accent:#b5651d;--accent2:#5f6b75;--ok:#2f7d4a;--warn:#b0761a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#1d1b19;--card:#262320;--ink:#ece6dc;--muted:#a99f93;--line:#3a3530;--accent:#e08a3c;--accent2:#9fb0bd;--ok:#5fbf7f;--warn:#e0a84a}}
:root[data-theme="dark"]{--bg:#1d1b19;--card:#262320;--ink:#ece6dc;--muted:#a99f93;--line:#3a3530;--accent:#e08a3c;--accent2:#9fb0bd;--ok:#5fbf7f;--warn:#e0a84a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Georgia,"Times New Roman",serif}
header{padding:56px 16px 32px;text-align:center;border-bottom:1px solid var(--line)}
header h1{font-size:clamp(28px,5vw,46px);margin:0 0 6px;letter-spacing:.5px}
header p{color:var(--muted);margin:0 auto;max-width:720px}
nav{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);overflow-x:auto;white-space:nowrap;padding:8px 16px;font:14px system-ui,sans-serif}
nav a{color:var(--muted);text-decoration:none;margin-right:16px}nav a:hover{color:var(--accent)}
main{max-width:1060px;margin:0 auto;padding:0 16px 80px}
section{padding:40px 0 8px;border-bottom:1px solid var(--line)}
h2{font-size:28px;margin:0 0 12px}h3{font-size:19px;margin:24px 0 8px}
p,li{max-width:76ch}
.muted{color:var(--muted)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:24px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi b{display:block;font:600 26px system-ui,sans-serif;color:var(--accent)}
.kpi span{font:13px system-ui,sans-serif;color:var(--muted)}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
figure img{width:100%;display:block;background:#fff}
figcaption{padding:8px 12px;font:13px/1.4 system-ui,sans-serif;color:var(--muted)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin:16px 0}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:16px 0}
.step{display:grid;grid-template-columns:minmax(120px,240px) 1fr;gap:14px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px;margin:8px 0;font:14px system-ui,sans-serif}
.step img{width:100%;border-radius:6px;background:#fff}
table{border-collapse:collapse;width:100%;font:14px system-ui,sans-serif;margin:12px 0;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}th{background:var(--bg)}
.ok{color:var(--ok);font-weight:600}.warn{color:var(--warn);font-weight:600}
.callout{background:var(--card);border-left:4px solid var(--accent);padding:12px 16px;border-radius:6px;margin:16px 0}
#viewer{position:relative;height:min(70vh,620px);background:linear-gradient(#dfe7ee,#f3efe8);border:1px solid var(--line);border-radius:12px;overflow:hidden}
#viewer canvas{display:block;width:100%;height:100%}
#vstatus{position:absolute;left:12px;top:10px;font:13px system-ui,sans-serif;color:#333;background:#fffc;padding:4px 8px;border-radius:6px}
.controls{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;margin:12px 0;font:14px system-ui,sans-serif}
.controls input[type=range]{width:180px}
button{font:14px system-ui,sans-serif;background:var(--accent);color:#fff;border:0;border-radius:6px;padding:7px 12px;cursor:pointer}
button.sec{background:var(--accent2)}
.diagram{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.diagram svg{width:100%;height:auto}
.pair{margin:20px 0 28px}.pair h3{margin-bottom:6px}.pair p{margin:6px 0}
.gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.gallery figure{cursor:zoom-in}.gallery img{aspect-ratio:1/1;object-fit:cover}
.gallery figcaption{font-size:11px;padding:4px 6px}
#lightbox{position:fixed;inset:0;background:#000d;display:none;align-items:center;justify-content:center;flex-direction:column;z-index:50;padding:16px}
#lightbox img{max-width:100%;max-height:85vh}#lightbox div{color:#ddd;font:14px system-ui;margin-top:8px;text-align:center}
.cmp{position:relative;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#000;user-select:none;touch-action:pan-y}
.cmp img{display:block;width:100%;height:auto}
.cmp .top{position:absolute;inset:0;clip-path:inset(0 0 0 50%)}
.cmp .top img{width:100%;height:100%}
.cmp .bar{position:absolute;top:0;bottom:0;left:50%;width:3px;background:#fff;box-shadow:0 0 6px #0008;pointer-events:none}
.cmp .lbl{position:absolute;top:8px;font:12px system-ui;background:#000a;color:#fff;padding:3px 8px;border-radius:4px}
.cmp .l{left:8px}.cmp .r{right:8px}
.cmpctl{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin:8px 0 4px;font:14px system-ui}
.cmpctl input[type=range]{flex:1;min-width:160px}
footer{max-width:1060px;margin:0 auto;padding:24px 16px;color:var(--muted);font:13px system-ui,sans-serif}
@media (max-width:600px){.step{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>De Bovenkerk van Kampen</h1>
  <p>Een maquette op schaal 1:300 als lasergesneden bouwpakket: gemeten met laserdata, ontworpen en gecontroleerd in SolidCraft, en zo ingedeeld dat het echt in elkaar past.</p>
</header>
<nav>
  <a href="#kerk">De kerk in het kort</a><a href="#model">Het model</a><a href="#meten">Meten</a><a href="#d3">3D</a><a href="#pakket">Bouwpakket</a>
  <a href="#doorkijk">Doorkijk</a><a href="#maaswerk">Maaswerk</a><a href="#montage">In elkaar zetten</a>
  <a href="#controles">Controles</a><a href="#vereenvoudigingen">Vereenvoudigingen</a><a href="#weetjes">Weetjes</a>
  <a href="#vergelijking">Model vs. foto</a><a href="#galerij">Foto's</a><a href="#bronnen">Bronnen</a>
</nav>
<main>
<section id="kerk" style="border-bottom:0">
<h2>De Bovenkerk in het kort</h2>
<div class="grid2" style="align-items:start">
<div>
<p>De <b>Bovenkerk</b> (Sint-Nicolaaskerk) is de grootste kerk van Kampen en een rijksmonument. Het is een gotische kruisbasiliek, gebouwd tussen de 13e en 15e eeuw.</p>
<ul>
<li><b>Koor</b> met kooromgang en zeven straalkapellen, 14e eeuw (bouwmeester Rutger van Keulen, vanaf 1369)</li>
<li><b>Schip</b> rond 1450 verbreed tot vijf beuken, met de kenmerkende rij dwarse dakjes op de zijbeuken</li>
<li><b>Toren</b> uit de 15e eeuw met een 19e-eeuwse spits</li>
<li>ca. 81 m lang; schilder Hendrick Avercamp ligt er begraven</li>
</ul>
</div>
<figure><img src="fotos/03_20150909_Zicht_op_Kampen3_met_Bovenkerk_en_Koornmarktspoort.jpg" alt="De Bovenkerk gezien vanaf de IJssel"><figcaption>De Bovenkerk boven de stad, gezien vanaf de IJssel. Foto: Gouwenaar, CC0, Wikimedia Commons</figcaption></figure>
</div>
</section>

<section id="model" style="border-bottom:0;padding-top:24px">
<h2>Het model</h2>
<div class="kpis">
  <div class="kpi"><b>1 : 300</b><span>1 mm op de maquette = 30 cm in het echt</span></div>
  <div class="kpi"><b>__NP__</b><span>houten onderdelen (3 mm)</span></div>
  <div class="kpi"><b>__NM__</b><span>maaswerk-inzetjes (1 mm, optioneel)</span></div>
  <div class="kpi"><b>__NPL__ platen</b><span>van 400 × 300 mm</span></div>
  <div class="kpi"><b>28 × 17 cm</b><span>grondvlak · 24 cm hoog</span></div>
  <div class="kpi"><b>0</b><span>botsende onderdelen (gecontroleerd)</span></div>
</div>
<img src="screenshots/01_zuidwest.png" alt="Het model van de Bovenkerk vanuit het zuidwesten" style="width:100%;border-radius:12px;border:1px solid var(--line);background:#fff">
</section>



<section id="meten">
<h2>Van laserpuntjes naar maten</h2>
<p>Het model is niet op het oog getekend. Het is gebaseerd op de <b>3D BAG</b>: een open 3D-model van elk gebouw in Nederland. Dat wordt automatisch gemaakt uit de BAG (de officiële gebouwregistratie) en het <b>AHN</b>, een hoogtekaart die vanuit een vliegtuig met een laser is gemeten. Voor de Bovenkerk zijn dat ongeveer __DENS__ meetpunten per vierkante meter (meting 2022). Het dak is beschreven met __NV__ vlakken; gemiddeld wijkt dat dakmodel ongeveer __RMSE__ m af van de gemeten punten.</p>
<p>Kerk en toren zijn in de BAG twee aparte "panden". Uit beide heb ik doorsneden gemaakt en zo de maten opgemeten. Foto's vulden aan wat de laser niet ziet, zoals de vorm van de ramen, de balustrade en de dwarskapjes.</p>
<div class="grid2">
  <figure><img src="bron/bag_views.png" alt="Plattegrond en aanzichten uit de 3D BAG" loading="lazy"><figcaption>De 3D BAG van de Bovenkerk: daken gekleurd naar hoogte, en zij- en vooraanzicht.</figcaption></figure>
  <figure><img src="screenshots/09_vergelijking_3dbag_zuid.png" alt="Model met 3D BAG eroverheen" loading="lazy"><figcaption>Controle: het gemeten gebouw (rood, doorschijnend) over het bouwpakket. Hoogtes en lengtes vallen samen.</figcaption></figure>
</div>
<table>
<tr><th>Onderdeel</th><th>Werkelijk</th><th>Maquette</th></tr>
<tr><td>Toren: romp / top van de spits</td><td>40 m / 68 m (kruis 71 m)</td><td>133 / 227 mm (kruis 238 mm)</td></tr>
<tr><td>Middenschip en koor: goot / nok</td><td>26,8 / 33,6 m</td><td>89 / 112 mm</td></tr>
<tr><td>Zijbeuken: goot / nok van de dwarskapjes</td><td>12,6 / 17,3 m</td><td>42 / 58 mm</td></tr>
<tr><td>Totale lengte</td><td>ca. 81 m</td><td>272 mm</td></tr>
<tr><td>Breedte over de transeptportalen</td><td>ca. 47 m</td><td>156 mm</td></tr>
</table>
</section>

<section id="d3">
<h2>Bekijk het in 3D</h2>
<p class="muted">Draaien: slepen · zoomen: scrollen · verschuiven: rechtermuisknop. Speel de bouwstappen af om te zien in welke volgorde en richting alles op zijn plek komt.</p>
<div id="viewer"><div id="vstatus">3D-model laden…</div></div>
<div class="controls">
  <label>Bouwstap <input id="stap" type="range" min="1" max="8" value="8"> <span id="staptxt"></span></label>
  <button id="play">▶ Bouwstappen afspelen</button>
  <button id="explode" class="sec">Uit elkaar</button>
  <label><input id="roofs" type="checkbox" checked> daken</label>
  <label><input id="tracery" type="checkbox" checked> maaswerk</label>
  <label>doorsnede <input id="clip" type="range" min="0" max="100" value="100"></label>
</div>
</section>

<section id="pakket">
<h2>Het bouwpakket</h2>
<p>Alles wordt uit platen multiplex van 3 mm gelaserd. De onderdelen <b>klikken niet</b>, maar <b>passen</b>: lipjes steken door sleuven, en op hoeken grijpen vingers in elkaar. Alles <b>klemt</b>: zonder lijm blijft het in elkaar zitten (nagerekend, zie Controles). Lijm mag, maar hoeft niet.</p>
<div class="grid2">
<div class="diagram">
<svg viewBox="0 0 420 220" role="img" aria-label="Lipje en sleuf">
  <rect x="20" y="150" width="380" height="24" fill="#d9c49c" stroke="#6b5532"/>
  <rect x="150" y="150" width="24" height="24" fill="#fff" stroke="#6b5532"/>
  <rect x="246" y="150" width="24" height="24" fill="#fff" stroke="#6b5532"/>
  <path d="M120 40 h180 v110 h-30 v24 h-24 v-24 h-72 v24 h-24 v-24 h-30z" fill="#c9a46e" stroke="#6b5532" stroke-width="1.5"/>
  <text x="210" y="95" text-anchor="middle" font-family="system-ui" font-size="15" fill="#3a2e20">muur</text>
  <text x="210" y="200" text-anchor="middle" font-family="system-ui" font-size="14" fill="#3a2e20">grondplaat met sleuven</text>
  <text x="330" y="140" font-family="system-ui" font-size="13" fill="#3a2e20">← lipjes</text>
</svg>
<p class="muted" style="font:13px system-ui;margin:4px 0 0">Een muur met lipjes zakt in de sleuven van de grondplaat. Sleuf = 3 mm = plaatdikte.</p>
</div>
__SHEET__
</div>
<p>Elk onderdeel heeft een gegraveerd nummer aan de binnenkant. Op een van de platen (zie de handleiding) staat een <b>proefstrook</b> met sleuven van 2,7 tot 3,2 mm. Daarmee test je eerst hoe dik jouw plaat echt is: "3 mm" multiplex is vaak 2,8–3,2 mm, en de laser brandt er ook nog wat af.</p>
<p>De sleuven zijn <b>niet met de hand getekend</b>. Een programma kijkt waar een lipje van het ene onderdeel door het andere steekt, en snijdt daar precies de sleuf uit. Zo past alles op de tiende millimeter.</p>
</section>

<section id="doorkijk">
<h2>Door de kerk heen kijken</h2>
<p>In een echte gotische kerk zijn de muren tussen het middenschip en de zijbeuken geen dichte wanden, maar rijen <b>arcades</b>: spitsbogen op pijlers. Dat zit nu ook in het model. Ook de spanten, die binnenin het dak dragen, zijn open bogen in plaats van dichte schotten. Door een zijbeukraam kijk je het schip in; door het grote transeptraam kijk je dwars door de viering naar de andere kant.</p>
<div class="grid2">
  <figure><img src="screenshots/07_doorsnede_lengte.png" alt="Lengtedoorsnede" loading="lazy"><figcaption>Lengtedoorsnede: arcades, open spanten en het kruisje dat de spits draagt.</figcaption></figure>
  <figure><img src="screenshots/06_doorsnede_z100.png" alt="Horizontale doorsnede" loading="lazy"><figcaption>Doorsnede op 10 cm hoogte: de binnenkant van schip, transept en koor.</figcaption></figure>
</div>
</section>

<section id="maaswerk">
<h2>Maaswerk</h2>
<p>Gotische ramen zijn verdeeld door stenen stijlen en sierlijke figuren in de top: het <b>maaswerk</b>. Op schaal 1:300 zou een stenen stijl ongeveer 0,7 mm breed zijn. Dat kan niet uit 3 mm hout, daarom zijn het aparte stukjes van <b>1 mm</b> (vliegtuigtriplex of stevig karton) die <b>klemmend in de raamopening</b> passen: de buitenrand wordt 0,12 mm groter gesneden dan het raam. Je drukt ze van binnen naar buiten tot ze gelijk liggen met de buitenkant van de muur, terwijl de muur nog plat op tafel ligt. Lijm is niet nodig.</p>
<p>Het patroon is opgebouwd zoals bij echte gotische ramen: een middenstijl verdeelt het raam in twee <b>lancetten</b> (smalle spitsboogjes). In de top komt een rond venster met een <b>vierpas</b> (vier cirkelbogen). Bij het brede transeptraam herhaalt het patroon zich in elke helft nog eens. Alle stijlen zijn minstens 0,8 mm, zodat de laser ze heel laat.</p>
<figure><img src="rapport/maaswerk_ontwerpen.png" alt="Maaswerkontwerpen per raamsoort" loading="lazy"><figcaption>De vijf raamsoorten met hun maaswerk.</figcaption></figure>
<div class="grid2" style="margin-top:14px">
  <figure><img src="screenshots/12_detail_maaswerk_transept.png" alt="Detail transeptraam" loading="lazy"><figcaption>Het transeptraam met vier lancetten en drie vierpassen.</figcaption></figure>
  <figure><img src="screenshots/13_detail_kooromgang.png" alt="Detail koor" loading="lazy"><figcaption>Koor en kooromgang met maaswerk.</figcaption></figure>
</div>
</section>

<section id="montage">
<h2>Kan het echt in elkaar?</h2>
<p>Dit was de lastigste vraag. Met lipjes door gesloten sleuven kan een onderdeel maar in één richting bewegen. Een muur die met zijn onderkant omlaag de grondplaat in moet, kan niet ook nog <i>zijwaarts</i> met een lipje in een buurmuur. En een spant met lipjes in <i>beide</i> lange muren past er niet meer tussen als die muren al staan.</p>
<p>Daarom is er een <b>montageplanner</b> geschreven. Die haalt het model virtueel uit elkaar. Steeds zoekt hij een onderdeel dat langs een rechte lijn vrij weg kan schuiven, en controleert dat elke halve millimeter met duizenden meetpunten. Lukt dat tot alleen de grondplaat over is, dan is de omgekeerde volgorde een geldige bouwvolgorde.</p>
<div class="callout"><b>Eerste uitkomst: nee.</b> 63 onderdelen zaten vast. De oplossing, zoals bij echte bouwpakketten:
<ul>
<li><b>Subassemblages</b>: toren, kern, transeptarmen, zijbeuken, portalen en bijgebouwen zet je eerst los in de hand in elkaar. Daarna laat je elk geheel recht omlaag op de grondplaat zakken.</li>
<li>Een paar lipjes <b>tussen</b> subassemblages zijn vervallen. Elke subassemblage klemt met zijn eigen lipjes in de grondplaat, dus het blijft toch vast zitten.</li>
<li>De dakjes van de zijbeuken kregen <b>verticale</b> lipjes: ze zakken recht van boven op hun plek en klemmen zonder elkaar te blokkeren. De spanten binnenin zijn tot het nodige beperkt (21 → 10).</li>
</ul>
<b>Uitkomst nu: ja.</b> Elke subassemblage kan in elkaar, en alles kan daarna botsingsvrij op zijn plek. De volgorde klopt met de 7 bouwstappen hieronder; het maaswerk telt mee als deel van zijn muur.</div>
<h3>De subassemblages, uit elkaar getrokken</h3>
<p class="muted">Oranje onderdelen schuiven in de getoonde richting op het (bruine) basisonderdeel.</p>
<div class="grid3">__SUBS__</div>
<h3>De bouwstappen</h3>
__STEPS__
</section>

<section id="controles">
<h2>Controles</h2>
<table>
<tr><th>Wat</th><th>Hoe</th><th>Resultaat</th></tr>
<tr><td>Overlappen onderdelen elkaar?</td><td>Elk onderdeel bemonsterd met punten om de 0,4 mm; getest of een punt in een ander onderdeel valt. Vooraf getest met expres 0,5 mm verschoven delen, die werden gevonden.</td><td class="ok">0 overlappende paren</td></tr>
<tr><td>Heeft elk lipje een sleuf?</td><td>Bij het genereren</td><td class="ok">ja, 0 losse lipjes</td></tr>
<tr><td>Te dunne stukjes hout?</td><td>Alles smaller dan 1,2 mm opgespoord</td><td class="ok">0</td></tr>
<tr><td>Vallen onderdelen in stukken?</td><td>Door ramen, sleuven of arcades</td><td class="ok">nee</td></tr>
<tr><td>Blijft het vast zonder lijm?</td><td>Lijmvrij-controle: elk onderdeel moet via klemverbindingen (lipje in sleuf, vingers) aan de grondplaat hangen, of nergens heen kunnen. Groepen die los hangen worden getest op een vrije uitweg.</td><td class="ok">ja: alle onderdelen klemmen vast</td></tr>
<tr><td>Kan het in elkaar?</td><td>Montageplanner (zie hierboven)</td><td class="ok">ja, in 7 stappen met 10 subassemblages</td></tr>
<tr><td>Klopt de vorm?</td><td>3D BAG over het model gelegd</td><td class="ok">goede overeenkomst</td></tr>
<tr><td>Interferentiecheck van SolidCraft</td><td>Ingebouwde botsingscontrole</td><td class="warn">vond eerst echte fouten (opgelost); meldt nu nog 4 "overlappen" bij de viering. Die zijn aantoonbaar onjuist: de dakvlakken overlappen in bovenaanzicht niet eens. Het is een rekenfout van de software bij precies rakende vlakken.</td></tr>
</table>
<div class="grid2">
  <figure><img src="screenshots/08_detail_viering.png" alt="Detail viering" loading="lazy"><figcaption>De viering: hier komen de dakvlakken van schip en transept samen in schuine kilgoten.</figcaption></figure>
  <figure><img src="screenshots/11_detail_portaal.png" alt="Detail portaal" loading="lazy"><figcaption>Het portaal na de reparatie: het dak steekt aan beide kanten netjes over.</figcaption></figure>
</div>
</section>

<section id="vereenvoudigingen">
<h2>Vereenvoudigingen</h2>
<p>Een maquette van 3 mm hout op 1:300 kan niet alles tonen. Dit is bewust weggelaten of vereenvoudigd:</p>
<table>
<tr><th>In het echt</th><th>In het model</th><th>Waarom</th></tr>
<tr><td>Achtkantige naaldspits op een schilddak</td><td>Vierkante spits met twee hellingen: flauwe voet (55°), steile naald</td><td>Acht schuine vlakken van 3 mm sluiten niet netjes aan. De punt van de naald is te dun voor platen en bestaat uit kruislings gestoken vinnen.</td></tr>
<tr><td>Dwarskapjes van de zijbeuken met een schild aan de buitenkant</td><td>Zadeldakjes met puntgevel (zaagtand)</td><td>Een zaagtandmuur draagt alle dakjes; schilden vragen veel kleine stukjes.</td></tr>
<tr><td>Zeven veelhoekige straalkapellen met eigen kapjes</td><td>Eén veelhoek met plat dak en balustrade</td><td>Op deze schaal zijn de kapjes achter de balustrade nauwelijks te zien.</td></tr>
<tr><td>Steunberen, traptoren, pinakels</td><td>Weggelaten</td><td>Te klein en te kwetsbaar in 3 mm hout.</td></tr>
<tr><td>Pijlers en gewelven binnen</td><td>Arcades in de muren en een paar open spanten</td><td>Geeft doorkijk, maar is geen exacte binnenkant.</td></tr>
<tr><td>Vijf beuken op losse kolommen, pijlers en gewelven</td><td>Middenschip + één brede zijbeuk per kant; weinig spanten binnenin</td><td>De binnenkant is grotendeels onzichtbaar; alleen waar het dak of de muren steun nodig hebben staat een spant (5 in schip en koor, 1 per transeptarm, 3 in de koorsluiting).</td></tr>
<tr><td>Lipjes tussen alle muren</td><td>Geen lipjes tussen subassemblages; elk deel klemt in de grondplaat. Dakjes van de zijbeuk met verticale lipjes</td><td>Anders kan het niet in elkaar (zie "Kan het echt in elkaar?").</td></tr>
<tr><td>Raam van de laatste zijbeuktravee</td><td>Weggelaten</td><td>Zit achter het portaal en is onzichtbaar.</td></tr>
</table>
</section>

<section id="weetjes">
<h2>Weetjes</h2>
<div class="kpis">
  <div class="kpi"><b>__CUT__ m</b><span>totale snijlijn van de laser</span></div>
  <div class="kpi"><b>__SLOTS__</b><span>sleuven en inkepingen</span></div>
  <div class="kpi"><b>__AREA__ dm²</b><span>hout in de onderdelen</span></div>
  <div class="kpi"><b>ca. 68 m</b><span>de toren is in het echt zo hoog als 23 cm op de maquette (zonder het kruis)</span></div>
  <div class="kpi"><b>0,7 mm</b><span>zo breed is een stenen raamstijl op deze schaal</span></div>
  <div class="kpi"><b>3 mm</b><span>plaatdikte = 90 cm muurdikte in het echt</span></div>
</div>
<ul>
<li>De daken zijn niet getekend maar <b>berekend</b>: als vlakken met een helling die elkaar snijden. Zo ontstaan de nokken, de kilgoten en de veelhoekige koorsluiting vanzelf.</li>
<li>Bij een kilgoot steekt een dakplaat van 3 mm met zijn bovenkant in de buurplaat. Daarom is elk dakvlak zo bijgesneden dat het helemaal binnen zijn eigen stuk plattegrond blijft.</li>
<li>Het hele model bestaat uit tekst: een script met ruim 800 opdrachten dat SolidCraft stap voor stap uitvoert. Andere plaatdikte of schaal? Eén getal aanpassen en alles opnieuw genereren.</li>
<li>De nummers worden aan de <b>binnenkant</b> gegraveerd. Daarom worden dakvlakken op de snijplaat gespiegeld.</li>
</ul>
</section>

<section id="vergelijking">
<h2>Model naast de echte kerk</h2>
<p>Steeds een foto van de echte kerk met het model ernaast, vanuit hetzelfde standpunt. Onder de foto's staan de verschillen in een tabel. Verderop liggen dezelfde foto's ook precies <a href="#overelkaar">over elkaar</a>.</p>
<h3>Naast elkaar</h3>
__NAASTPAREN__
<h3>Verschillen</h3>
__VERSCHILTABEL__
<h3 id="overelkaar">Over elkaar</h3>
<p>Hier liggen foto en model <b>precies over elkaar</b>. Sleep de schuif om te wisselen tussen foto en model, of zet ze doorschijnend op elkaar. Zo zie je in één oogopslag wat klopt en wat afwijkt.</p>
<p class="muted">Hoe het standpunt is gevonden: op elke foto zijn herkenbare punten aangewezen (de top van de spits, de top van het koordak, de hoeken van het transept), waarvan de plek in het model bekend is. Daaruit is teruggerekend waar de fotograaf stond en met welke lens. Er is aangenomen dat de foto op ooghoogte is gemaakt (1,6 m) en dat de camera recht stond. Het model is daarna in SolidCraft vanuit precies die camera gerenderd.</p>
__VERGPAREN__
<h3>Wat de vergelijking laat zien</h3>
<ul>
<li><b>De hoofdvorm klopt</b>: kooromgang met balustrade, de hoge koorsluiting met haar ramen, de rij dwarskapjes op de zijbeuken en de plaats en dikte van de toren vallen samen.</li>
<li><b>Transept</b>: het transept eindigt, net als in het echt, in een vlakke gevel met het dak afgewolfd erachter (eerst had het model hier een puntgevel).</li>
<li><b>Portalen</b>: aan beide kanten staat in het echt een hoog portaal met een grote deur en een spitsboograam. In het model is het portaal een kleiner huisje; de voorgevel heeft wel dezelfde opbouw: spitsboog-omlijsting, glas bovenin (open) en een gegraveerde dubbele deur.</li>
<li><b>Spits</b>: de spits heeft net als in het echt twee hellingen (een flauwe voet en een steile naald) en reikt tot 68 m. De laserhoogtemeting (63,5 m) mist de dunne top; een officiële hoogte is er niet (bronnen noemen 65–75 m). De echte naald is achtkantig, die van het model vierkant.</li>
<li><b>Details</b>: steunberen, pinakels, het traptorentje bij het noordtransept en de kapdakjes van de kapellen zitten niet in het model.</li>
</ul>
</section>

<section id="galerij">
<h2>Fotogalerij</h2>
<p class="muted">Alle 50 vrij gelicentieerde foto's van de buitenkant uit Wikimedia Commons (categorie <i>Exterior of Bovenkerk, Kampen</i>). Ze zijn gebruikt als referentie voor het model. Klik op een foto voor de grote versie.</p>
<div class="gallery">__GALLERY__</div>
</section>

<section id="bronnen">
<h2>Bronnen en bestanden</h2>
<ul>
<li>3D BAG (TU Delft / 3DGI), panden 0166100000016074 (kerk) en 0166100000016070 (toren), AHN4 2022 – <a href="https://3dbag.nl">3dbag.nl</a></li>
<li>OpenStreetMap (ligging), Rijksmonumentenregister nr. 23053, Wikipedia "Bovenkerk (Kampen)", Archimon</li>
<li>Foto's: Wikimedia Commons, <i>Exterior of Bovenkerk, Kampen</i>. Maker en licentie staan bij elke foto en in <code>fotos/bronvermelding.csv</code>. Licenties: CC0, publiek domein, CC BY 3.0, CC BY-SA 3.0/4.0. Hergebruik onder dezelfde voorwaarden, met naamsvermelding.</li>
<li>Ontwerp en controle: SolidCraft (scripts), Python (generator, controles, plaatindeling)</li>
</ul>
<p>In deze map: <code>README.md</code>, <code>BOUWHANDLEIDING.md</code>, <code>TECHNISCHE_DOCUMENTATIE.md</code>, de snijbestanden in <code>snijbestanden/</code> en <code>snijbestanden_maaswerk/</code>, en het SolidCraft-model <code>bovenkerk.sc</code> (gegroepeerd per bouwdeel, maaswerk als aparte groep).</p>
</section>
</main>
<footer>Bovenkerk Kampen · maquette 1:300 · gemaakt met SolidCraft</footer>

<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const DATA = __DATA__;
const GLB = "__GLB__";
const el = document.getElementById('viewer'), status = document.getElementById('vstatus');
const renderer = new THREE.WebGLRenderer({antialias:true}); renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.localClippingEnabled = true; el.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#e6ecf1');
const cam = new THREE.PerspectiveCamera(35, 1, 0.005, 20);
const ctl = new OrbitControls(cam, renderer.domElement); ctl.enableDamping = true;
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a66, 2.2));
const sun = new THREE.DirectionalLight(0xffffff, 2.0); sun.position.set(-1, 2, 1.5); scene.add(sun);
const clipPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 10);
function resize(){ const w = el.clientWidth, h = el.clientHeight; renderer.setSize(w, h); cam.aspect = w / h; cam.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();
const parts = [];
const ORANGE = new THREE.Color('#f08a24');
const bin = Uint8Array.from(atob(GLB), c => c.charCodeAt(0)).buffer;
new GLTFLoader().parse(bin, '', g => {
  const root = g.scene; scene.add(root);
  root.traverse(o => {
    if (o.isMesh) {
      o.material = o.material.clone(); o.material.side = THREE.DoubleSide; o.material.clippingPlanes = [clipPlane];
      const node = /^(G?\d{3}|M\d{2})[ _]/.test(o.name) ? o : o.parent;
      if (!node.userData.p) {
        const nm = node.name.replace(/_/g, ' ');      // GLTFLoader maakt van spaties underscores
        const code = nm.split(' ')[0].replace(/^G(?=\d{3})/, '');   // gravure beweegt mee met zijn onderdeel
        const d = DATA.richting[code] || [0, 0, 1];
        node.userData.p = {code, name: node.name, stap: DATA.stap[code] || (code === '032' ? 1 : 1), home: node.position.clone(),
                           dir: new THREE.Vector3(d[0], d[1], d[2]), mats: [], roof: / dak| spits [NZWO]$/.test(nm), tr: code.startsWith('M')};
        parts.push(node);
      }
      node.userData.p.mats.push({m: o.material, c: o.material.color.clone()});
    }
  });
  const box = new THREE.Box3().setFromObject(root), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  ctl.target.copy(c); cam.position.set(c.x - s.x * 0.9, c.y + s.y * 0.9, c.z + s.x * 1.1); cam.near = s.length() / 500; cam.far = s.length() * 20; cam.updateProjectionMatrix();
  clipPlane.constant = box.max.z + 0.01; window._box = box;
  status.textContent = parts.length + ' onderdelen geladen'; setTimeout(() => status.style.display = 'none', 2500);
  apply();
}, e => { status.textContent = '3D-model kon niet laden (' + e.message + ')'; });

const ui = {stap: document.getElementById('stap'), txt: document.getElementById('staptxt'), roofs: document.getElementById('roofs'),
            tr: document.getElementById('tracery'), clip: document.getElementById('clip')};
let explode = 0, anim = null;
function apply(t = 1) {
  const s = +ui.stap.value; ui.txt.textContent = s + ' – ' + (DATA.titels[s] || '');
  for (const n of parts) {
    const p = n.userData.p;
    let vis = p.stap <= s && (ui.roofs.checked || !p.roof) && (ui.tr.checked || !p.tr);
    n.visible = vis;
    const isNew = p.stap === s && s < 8;
    for (const mm of p.mats) mm.m.color.copy(isNew ? ORANGE : mm.c);
    const off = (isNew ? (1 - t) * 60 : 0) + explode * 25;
    n.position.copy(p.home).addScaledVector(p.dir, off);
  }
  if (window._box) { const b = window._box; const f = +ui.clip.value / 100; clipPlane.constant = b.min.z + (b.max.z - b.min.z) * f + 0.0001; }
}
for (const k of ['stap', 'roofs', 'tr', 'clip']) ui[k].addEventListener('input', () => apply());
document.getElementById('explode').onclick = e => { explode = explode ? 0 : 1; e.target.textContent = explode ? 'In elkaar' : 'Uit elkaar'; apply(); };
document.getElementById('play').onclick = () => {
  let s = 1, t0 = performance.now(); ui.stap.value = 1; explode = 0;
  anim = now => { const t = Math.min(1, (now - t0) / 1400); apply(t);
    if (t >= 1) { if (s >= 8) { anim = null; return; } s++; ui.stap.value = s; t0 = now; } };
};
renderer.setAnimationLoop(now => { if (anim) anim(now); ctl.update(); renderer.render(scene, cam); });
</script>
</body>
</html>
"""
sheet = '<figure><img src="snijbestanden/plaat_02_voorbeeld.png" alt="Snijplaat 2" loading="lazy"><figcaption>Snijplaat 2: rood wordt gesneden, blauw gegraveerd.</figcaption></figure>'
out = (HTML.replace("__NP__", str(len(P))).replace("__NM__", str(len(M))).replace("__NPL__", str(nplates))
       .replace("__DENS__", f'{bag["b3_puntdichtheid_ahn4"]:.0f}').replace("__NV__", str(bag["b3_n_vlakken"]))
       .replace("__RMSE__", f'{bag["b3_rmse_lod22"]:.1f}'.replace(".", ","))
       .replace("__CUT__", f"{per / 1000:.0f}").replace("__SLOTS__", str(slots)).replace("__AREA__", f"{area / 1e4:.0f}")
       .replace("__SHEET__", sheet).replace("__SUBS__", sub_html).replace("__STEPS__", stap_html)
       .replace("__DATA__", json.dumps(data)).replace("__GLB__", glb))
# alle eigen afbeeldingen inbouwen (data-URI, JPEG), zodat het rapport overal werkt, ook zonder de mappen ernaast
from io import BytesIO
from PIL import Image
def data_uri(rel, maxw=1400, q=82):
    im = Image.open(os.path.join(HERE, rel)).convert("RGB")
    if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    buf = BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
cache = {}
def emb(mo):
    rel = mo.group(1)
    if rel not in cache: cache[rel] = data_uri(rel)
    return f'src="{cache[rel]}"'
out = re.sub(r'src="((?:screenshots|bron|rapport|snijbestanden|fotos)/[^"]+\.(?:png|jpg))"', emb, out)
# schuifvergelijkingen (camera uit camera_match.py)
CM = json.load(open(os.path.join(HERE, "camera_match.json"), encoding="utf8"))
CRED = {r["bestand"]: r for r in csv.DictReader(open(os.path.join(HERE, "fotos", "bronvermelding.csv"), encoding="utf8"), delimiter=";")}
UITLEG = {
 "08": "Kooromgang, koorramen en spits vallen samen, en ook het afgewolfde dak boven de vlakke transeptgevel.",
 "32": "Ook op deze oudere foto (Rijksdienst, ca. 1970) passen koor, balustrade en spits. Rechts zie je het grotere echte portaal.",
 "07": "Toren, de dwarskapjes en het zuidportaal vallen op hun plek. De spits heeft twee hellingen, net als op de foto: een flauwe voet en een steile naald. Het echte portaal is hoger en breder.",
}
order = ["32", "08", "07"]
paren = ""
for nr in order:
    r = next(x for x in CM if x["nr"] == nr); c = CRED[r["foto"]]
    paren += (f'<h3>{r["titel"]}</h3><div class="cmp" data-mode="slide"><img src="fotos/{r["foto"]}" alt="Foto: {r["titel"]}">'
              f'<div class="top"><img src="screenshots/match_{nr}.png" alt="Model: {r["titel"]}"></div><div class="bar"></div>'
              f'<span class="lbl l">foto</span><span class="lbl r">model</span></div>'
              f'<div class="cmpctl"><input type="range" min="0" max="100" value="50" aria-label="schuif tussen foto en model">'
              f'<label><input type="checkbox" class="blend"> doorschijnend over elkaar</label></div>'
              f'<p>{UITLEG[nr]} <span class="muted">Foto: {c["maker"]}, {c["licentie"]}, Wikimedia Commons. '
              f'Gemiddelde afwijking van de ijkpunten: {r["afwijking_px"]:.0f} px op {r["breedte"]} px breed.</span></p>')
out = out.replace("__VERGPAREN__", paren)
# naast elkaar
naast = ""
for nr in order:
    r = next(x for x in CM if x["nr"] == nr); c = CRED[r["foto"]]
    naast += (f'<div class="pair"><b>{r["titel"]}</b><div class="grid2">'
              f'<figure><img src="fotos/{r["foto"]}" alt="Foto: {r["titel"]}" loading="lazy"><figcaption>Foto: {c["maker"]}, {c["licentie"]}, Wikimedia Commons</figcaption></figure>'
              f'<figure><img src="screenshots/match_{nr}.png" alt="Model: {r["titel"]}" loading="lazy"><figcaption>Model, vanuit hetzelfde standpunt (SolidCraft)</figcaption></figure></div></div>')
out = out.replace("__NAASTPAREN__", naast)
VERSCHIL = [
 ("Hoofdvorm", "Toren, middenschip, transept, koor met kooromgang", "Zelfde opbouw en verhoudingen", "Gelijk", "Maten uit de 3D BAG (laserhoogtemeting)"),
 ("Kooromgang", "Veelhoekig, met balustrade en kleine kapdakjes per kapel", "Veelhoek met plat dak en balustrade, zonder kapdakjes", "Vereenvoudigd", "Kapjes zijn achter de balustrade nauwelijks te zien en vragen veel kleine onderdelen"),
 ("Koorsluiting", "Hoog, veelhoekig, met grote spitsboogramen", "Idem, met maaswerk-inzetjes", "Gelijk", ""),
 ("Dwarskapjes zijbeuk", "Rij dakjes met een schild (schuin vlak) aan de buitenkant", "Rij zadeldakjes met puntgevel (zaagtand)", "Vereenvoudigd", "Eén zaagtandmuur draagt alle dakjes"),
 ("Transept", "Vlakke gevel; dak afgewolfd erachter", "Vlakke gevel met afgewolfd dak (schild)", "Gelijk", "Eerst een puntgevel; na vergelijking met de foto's aangepast"),
 ("Dak over de viering", "Het dak van het schip loopt in één vlak door; het transeptdak sluit erop aan", "Idem", "Gelijk", "Eerst stopte het schipdak bij de kruising; aangepast"),
 ("Toren", "Geledingen met spitsboognissen, galmgaten en een vierkant uurwerk met cijferring", "Twee verdiepingen met per zijde drie spitsbogen: de middelste open, de buitenste gegraveerd; gegraveerde vierkante wijzerplaat met ring, uurstreepjes en wijzers", "Vereenvoudigd", "Gravure geeft het reliëf zonder extra onderdelen"),
 ("Interieur", "Stenen spitsboog-kruisribgewelven die hoog aanzetten; houten trekbalken; slanke schalken langs de muren", "Elk spant toont de gewelfboog met trekbalk en twee schalken; geen gewelfvlakken", "Vereenvoudigd", "Zelfde onderdelen als eerst, alleen een andere uitsparing"),
 ("Kruis op de spits", "Kruis op de top", "Kruis, uit één stuk met het binnenspant van de spits", "Gelijk", ""),
 ("Portalen", "Hoog, bijna zo hoog als de zijbeuk, met grote deur en spitsboograam", "Kleiner huisje; voorgevel met spitsboog-omlijsting, glas boven en een dubbele deur onderin (gegraveerd)", "Afwijking", "Grootte te klein ingeschat uit de 3D BAG; de deur volgt foto 40/48"),
 ("Spits", "Flauwe voet (schilddak) met daarop een steile achtkantige naald; hoogte onzeker (65–75 m)", "Flauwe voet (55°) met daarop een steile vierkante naald; top 68 m", "Vereenvoudigd", "Achtkant is lastig in 3 mm hout; de punt van de naald bestaat uit vinnen"),
 ("Steunberen en pinakels", "Rondom, met torentjes op de hoeken", "Niet aanwezig", "Weggelaten", "Te klein en te kwetsbaar in 3 mm hout"),
 ("Traptoren noordtransept", "Klein torentje met spits", "Niet aanwezig", "Weggelaten", "Te klein"),
 ("Ramen", "Stenen maaswerk met glas", "Uitsparingen met optionele maaswerk-inzetjes van 1 mm", "Vereenvoudigd", "Stijlen zijn op 1:300 maar 0,7 mm breed"),
 ("Bijgebouwtjes bij de toren", "Lage aanbouwen met een schuin dak tegen de toren", "Lage aanbouwen met lessenaarsdak (15°)", "Gelijk", ""),
]
def tag(t):
    cls = {"Gelijk": "ok", "Vereenvoudigd": "muted", "Weggelaten": "muted", "Afwijking": "warn"}[t]
    return f'<span class="{cls}">{t}</span>'
tabel = ('<table><tr><th>Onderdeel</th><th>Echte kerk (foto)</th><th>Model</th><th>Beoordeling</th><th>Waarom</th></tr>'
         + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{tag(d)}</td><td>{e}</td></tr>" for a, b, c, d, e in VERSCHIL)
         + "</table>")
out = out.replace("__VERSCHILTABEL__", tabel)
out = re.sub(r'src="((?:screenshots|fotos)/[^"]+\.(?:png|jpg))"', emb, out)   # ook deze afbeeldingen inbouwen
out = out.replace("</body>", """<script>
document.querySelectorAll('.cmp').forEach(box=>{
  const top=box.querySelector('.top'), bar=box.querySelector('.bar'), ctl=box.nextElementSibling;
  const rng=ctl.querySelector('input[type=range]'), bl=ctl.querySelector('.blend');
  function set(v){ if(bl.checked){top.style.clipPath='none';top.style.opacity=v/100;bar.style.display='none';}
                   else{top.style.opacity=1;top.style.clipPath='inset(0 0 0 '+v+'%)';bar.style.display='block';bar.style.left=v+'%';} }
  rng.oninput=()=>set(rng.value); bl.onchange=()=>set(rng.value);
  let drag=false; const mv=e=>{if(!drag||bl.checked)return; const b=box.getBoundingClientRect(); const x=(e.touches?e.touches[0].clientX:e.clientX);
    rng.value=Math.max(0,Math.min(100,(x-b.left)/b.width*100)); set(rng.value);};
  box.addEventListener('pointerdown',e=>{drag=true;mv(e);}); addEventListener('pointerup',()=>drag=false); box.addEventListener('pointermove',mv);
  set(50);
});
</script>
</body>""")

# fotogalerij: klein plaatje in het raster, grote versie in de lightbox
rows_g = list(csv.DictReader(open(os.path.join(HERE, "fotos", "bronvermelding.csv"), encoding="utf8"), delimiter=";"))
gal = "".join(f'<figure data-big="{data_uri("fotos/" + r["bestand"], 700, 62)}"><img src="{data_uri("fotos/" + r["bestand"], 260, 65)}" alt="{r["titel"]}" loading="lazy">'
              f'<figcaption>{r["maker"][:40]} · {r["licentie"]}</figcaption></figure>' for r in rows_g)
out = out.replace("__GALLERY__", gal)
out = out.replace("</body>", """<div id="lightbox" onclick="this.style.display='none'"><img alt=""><div></div></div>
<script>document.querySelectorAll('.gallery figure').forEach(f=>f.onclick=()=>{const lb=document.getElementById('lightbox');
lb.querySelector('img').src=f.dataset.big;lb.querySelector('div').textContent=f.querySelector('img').alt+' - '+f.querySelector('figcaption').textContent;lb.style.display='flex';});</script>
</body>""")
open(os.path.join(HERE, "rapport.html"), "w", encoding="utf8").write(out)
print("ingebouwde afbeeldingen:", len(cache))
print("rapport.html geschreven:", round(len(out) / 1e6, 1), "MB")
