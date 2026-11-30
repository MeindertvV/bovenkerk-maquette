"""Bouwt rapport.html: een overzicht voor iedereen (kerk, model, 3D, bouwpakket, controles, vergelijking met foto's).
Het 3D-model (rapport/bethelkerk.glb, export uit SolidCraft) en alle afbeeldingen worden ingebed, zodat het bestand
zonder webserver opent. De 3D-viewer gebruikt three.js van jsDelivr (internet nodig).
Let op: de foto's van de echte kerk zijn niet vrij gelicentieerd (zie fotos/bronvermelding.csv). Het rapport is daarom
voor eigen gebruik; deel het niet openbaar zonder toestemming van de makers, of bouw het met --zonder-fotos."""
import base64, json, os, csv, re, sys
from io import BytesIO
from PIL import Image
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
ZONDER_FOTOS = "--zonder-fotos" in sys.argv
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf8"))
P = J("panels.json")
steps, mont, subs = J("bouwstappen.json"), J("montage.json"), J("subassemblages.json")
vast = J("vastheid.json")
CM = J("camera_match.json")
CRED = {r["bestand"]: r for r in csv.DictReader(open(os.path.join(HERE, "fotos", "bronvermelding.csv"), encoding="utf8"), delimiter=";")}

# ---------- gegevens voor de viewer
stap = {o.split(" ", 1)[0]: s["stap"] for s in steps for o in s["onderdelen"]}
richting = {}
for e in mont["volgorde"]:
    for c in e["codes"]: richting[c] = e["richting"]
for g, info in mont["subassemblages"].items():
    for e in info["volgorde"]:
        for c in e["codes"]: richting[c] = e["richting"]
data = dict(stap=stap, richting=richting, titels={s["stap"]: s["titel"] for s in steps}, nstap=len(steps),
            dak=[p["code"] for p in P if p.get("group") in ("kap", "dak")],
            spant=[p["code"] for p in P if p.get("group") == "interieur"])

# ---------- statistieken
per = sum(Polygon(p["outline"][0], p["outline"][1:]).length for p in P)
area = sum(Polygon(p["outline"][0], p["outline"][1:]).area for p in P)
slots = sum(1 for p in P for r in p["outline"][1:] if Polygon(r).area < 60 and len(r) <= 6)
nplates = len([f for f in os.listdir(os.path.join(HERE, "snijbestanden")) if f.endswith(".svg")])
bag = J("bron/bag_pand.json")["feature"]["CityObjects"]["NL.IMBAG.Pand.0269100000011961"]["attributes"]
n_two = sum(1 for e in mont["volgorde"] if "eerst" in e)
glb = base64.b64encode(open(os.path.join(HERE, "rapport", "bethelkerk.glb"), "rb").read()).decode()
CSS = open(os.path.join(HERE, "rapport", "stijl.css"), encoding="utf8").read()
JS = open(os.path.join(HERE, "rapport", "viewer.js"), encoding="utf8").read()

def fig(src, alt, cap=""):
    return f'<figure><img src="{src}" alt="{alt}" loading="lazy"><figcaption>{cap or alt}</figcaption></figure>'
def foto(fn, alt, cap):
    if ZONDER_FOTOS: return f'<figure><div style="padding:40px;text-align:center" class="muted">[foto {fn} weggelaten]</div><figcaption>{cap}</figcaption></figure>'
    c = CRED[fn]
    return fig(f"fotos/{fn}", alt, f"{cap} <span class='muted'>Foto: {c['maker']}; {c['licentie']}.</span>")

stap_html = "".join(
    f'<div class="step"><img src="screenshots/stap_{s["stap"]}.png" alt="bouwstap {s["stap"]}" loading="lazy">'
    f'<div><b>Stap {s["stap"]}</b> – {s["titel"]}<br><span class="muted">{len(s["onderdelen"])} onderdelen'
    + (f' · subassemblages: {", ".join(s["subassemblages"])}' if s["subassemblages"] else "") + "</span></div></div>"
    for s in steps)
sub_html = "".join(
    f'<figure><img src="screenshots/sub_{re.sub(r"[^a-z0-9]+", "_", g.lower()).strip("_")}.png" alt="{g}" loading="lazy">'
    f'<figcaption><b>{g}</b> · {len(cs)} onderdelen</figcaption></figure>' for g, cs in subs)

HTML = """<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bethelkerk Wezep – maquette 1:100</title>
<style>__CSS__</style>
</head>
<body>
<header>
  <h1>De Bethelkerk in Wezep</h1>
  <p>Azaleastraat 4 · een maquette op schaal 1:100 als lasergesneden bouwpakket: gemeten met laserdata, ontworpen en gecontroleerd in SolidCraft, en zo ingedeeld dat het echt in elkaar past – zonder lijm. De daken zijn er af te tillen; binnen staan de banken, de preekstoel en het orgel.</p>
</header>
<nav>
  <a href="#kerk">De kerk in het kort</a><a href="#model">Het model</a><a href="#meten">Meten</a><a href="#d3">3D</a><a href="#pakket">Bouwpakket</a>
  <a href="#interieur">Interieur</a><a href="#dakkapellen">Dakkapellen</a><a href="#montage">In elkaar zetten</a><a href="#controles">Controles</a>
  <a href="#vereenvoudigingen">Vereenvoudigingen</a><a href="#weetjes">Weetjes</a><a href="#vergelijking">Model vs. foto</a><a href="#bronnen">Bronnen</a>
</nav>
<main>
<section id="kerk" style="border-bottom:0">
<h2>De Bethelkerk in het kort</h2>
<div class="grid2" style="align-items:start">
<div>
<p>De <b>Bethelkerk</b> staat op de hoek van de Azaleastraat en de Spireastraat in Wezep. Het is de kerk van de <b>Hersteld Hervormde Gemeente Wapenveld-Wezep</b>.</p>
<ul>
<li>Gebouwd in <b>1976–1977</b> (BAG: bouwjaar 1976) als kerk van de Gereformeerde Kerk (vrijgemaakt)</li>
<li>In <b>1986</b> uitgebreid; eind 2004 verhuisde de vrijgemaakte kerk naar een nieuw gebouw</li>
<li>Op <b>1 december 2004</b> als Bethelkerk in gebruik genomen door de Hersteld Hervormde Gemeente</li>
<li>Een kerkzaal van ca. 20 × 11 m met een <b>mansardekap</b>: steile, donkere dakvlakken met een plat dak erop, en aan beide lange zijden <b>vijf spitse dakkapellen</b>. Daaromheen een lage, platte aanbouw in baksteen met de ingang onder een luifel.</li>
</ul>
<p class="muted">Bron geschiedenis: website van de gemeente (hhgwezep.nl/kerkgebouw), BAG.</p>
</div>
__FOTO_INTRO__
</div>
</section>

<section id="model" style="border-bottom:0;padding-top:24px">
<h2>Het model</h2>
<div class="kpis">
  <div class="kpi"><b>1 : 100</b><span>1 mm op de maquette = 10 cm in het echt</span></div>
  <div class="kpi"><b>__NP__</b><span>houten onderdelen (3 mm)</span></div>
  <div class="kpi"><b>__NPL__ platen</b><span>van 400 × 300 mm</span></div>
  <div class="kpi"><b>27 × 22 cm</b><span>grondplaat · 5,9 cm hoog</span></div>
  <div class="kpi"><b>0</b><span>botsende onderdelen (gecontroleerd)</span></div>
  <div class="kpi"><b>0</b><span>onderdelen los zonder lijm (gecontroleerd)</span></div>
</div>
<img src="screenshots/01_noordhoek.png" alt="Het model van de Bethelkerk vanaf de noordhoek" style="width:100%;border-radius:12px;border:1px solid var(--line);background:#fff">
<div class="grid2">
  __FIG02__
  __FIG03__
  __FIG17__
</div>
</section>

<section id="meten">
<h2>Van laserpuntjes naar maten</h2>
<p>Het model is niet op het oog getekend. Het is gebaseerd op de <b>3D BAG</b> (een open 3D-model van elk gebouw in Nederland) en het <b>AHN</b>, de hoogtekaart die vanuit een vliegtuig met een laser is gemeten. Voor de Bethelkerk zijn dat ongeveer __DENS__ meetpunten per vierkante meter (meting 2022).</p>
<p>De 3D BAG beschrijft het gebouw met maar __NV__ dakvlakken: een plat blok van 5,86 m en een plat blok van 3,17 m. Het mansardedak zit er dus niet in. Daarom zijn de maten van de kap rechtstreeks uit de <b>AHN-hoogtekaart</b> (0,5 m raster) gehaald, met doorsneden door de kerkzaal. Daaruit blijkt dat de dakrand op 3,2 m ligt, het platte dak op 5,85 m, en dat het schuine deel maar ca. 1,1 m breed is: de helling is dus heel steil (67,5°). Langs de noordoostrand staan vijf duidelijke pieken: de dakkapellen, om de 2,2 m. Aan de zuidwestkant staan bomen tegen de gevel, zodat de laser daar weinig zegt; de foto van het interieur laat zien dat de dakkapellen aan beide kanten gelijk zijn.</p>
<div class="grid2">
  __FIG_AHN__
  __FIG_BAG__
</div>
<table>
<tr><th>Onderdeel</th><th>Werkelijk (AHN / BAG)</th><th>Maquette</th></tr>
<tr><td>Kerkzaal (buitenwerks)</td><td>19,8 × 11,2 m</td><td>198 × 112 mm</td></tr>
<tr><td>Goot mansardekap / plat dak</td><td>3,2 m / 5,85 m</td><td>32 / 58,5 mm</td></tr>
<tr><td>Helling mansard</td><td>2,65 m hoogte over ca. 1,1 m</td><td>67,5°</td></tr>
<tr><td>Dakkapellen</td><td>2 × 5 (beide lange zijden), om de 2,2 m, ca. 1,5 m breed</td><td>15 mm breed, 22 mm hart-op-hart</td></tr>
<tr><td>Aanbouw (plat dak)</td><td>3,17 m</td><td>32 mm</td></tr>
<tr><td>Totaal grondvlak</td><td>25,2 × 20,7 m</td><td>252 × 207 mm</td></tr>
</table>
</section>

<section id="d3">
<h2>Bekijk het in 3D</h2>
<p class="muted">Draaien: slepen · zoomen: scrollen · verschuiven: rechtermuisknop. Speel de bouwstappen af om te zien in welke volgorde en richting alles op zijn plek komt. Zet de daken uit om het interieur te zien.</p>
<div id="viewer"><div id="vstatus">3D-model laden…</div></div>
<div class="controls">
  <label>Bouwstap <input id="stap" type="range" min="1" max="__NSTAP__" value="__NSTAP__"> <span id="staptxt"></span></label>
  <button id="play">▶ Bouwstappen afspelen</button>
  <button id="explode" class="sec">Uit elkaar</button>
  <label><input id="roofs" type="checkbox" checked> daken</label>
  <label><input id="tracery" type="checkbox" checked> interieur</label>
  <label>doorsnede <input id="clip" type="range" min="0" max="100" value="100"></label>
</div>
</section>

<section id="pakket">
<h2>Het bouwpakket</h2>
<p>Alles wordt uit platen multiplex of MDF van 3 mm gelaserd. Op 1:100 is 3 mm precies een muur van 30 cm: zo dik is een echte spouwmuur. De onderdelen <b>klikken niet</b>, maar <b>passen</b>: lipjes steken door sleuven, en op hoeken grijpen vingers in elkaar. Alles <b>klemt</b>: zonder lijm blijft het in elkaar zitten (nagerekend, zie Controles).</p>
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
<p><b>Gravure</b> (blauw op de snijplaat) geeft reliëf zonder extra onderdelen: de banen van de dakbedekking op de mansardekap, de letters <i>Hersteld Hervormde Kerk</i> naast de ingang, de omlijsting van de deuren en de donkere borstweringen onder de hoge ramen. Op een van de platen staat een <b>proefstrook</b> met sleuven van 2,7 tot 3,2 mm, om eerst te testen hoe dik jouw plaat echt is.</p>
<p>De sleuven zijn <b>niet met de hand getekend</b>. Een programma kijkt waar een lipje van het ene onderdeel door het andere steekt, en snijdt daar precies de sleuf uit.</p>
<div class="grid2">
  __FIG10__
  __FIG11__
</div>
</section>

<section id="interieur">
<h2>Interieur en afneembare daken</h2>
<p>De <b>kap</b> van de kerkzaal (dekplaat, schuine dakvlakken, dakkapellen en vier kapspanten) is één los geheel dat je er recht af tilt. De twee <b>daken van de aanbouw</b> klemmen op hun muurlipjes en kun je er ook recht af trekken, los van de kap. Zo zie je het interieur, ingericht naar de foto's op ReliWiki, twee foto's en aanwijzingen van de opdrachtgever:</p>
<ul>
<li>voorin, aan de noordwestkant: een bakstenen <b>podium</b> met de bakstenen <b>preekstoel</b> ervoor en een hoog <b>wit paneel</b> erachter;</li>
<li>links voorin twee <b>kerkenraadsbanken</b>, dwars op de andere banken, tegen de voormuur bij de twee smalle ramen;</li>
<li>rechts daarvan het <b>Leeflang-orgel</b> (gebouwd voor de Gereformeerde kerk in Hellendoorn, na 2005 hier geplaatst), met gegraveerde pijpen;</li>
<li><b>15 banken</b> van 6,5 m in één blok, met vrije ruimte langs beide zijmuren (langs de zuidwestmuur het breedst, met voorin de kerkenraadsbanken);</li>
<li>achterin, in de zuidoostmuur aan de zuidwestkant, een <b>deuropening naar de consistorie</b> in de aanbouw.</li>
</ul>
<div class="grid2">
  __FIG14__
  __FIG15__
</div>
<div class="grid2">
  __FIG06__
  __FIG16__
</div>
</section>

<section id="dakkapellen">
<h2>De dakkapellen</h2>
<p>De tien spitse dakkapellen (vijf aan elke lange zijde) zijn het kenmerk van de kerk, en ook het lastigste deel van het model. Ze zijn maar 1,5 m breed en 1,1 m diep: op 1:100 is dat 15 × 11 mm, terwijl het hout 3 mm dik is.</p>
<ul>
<li>De <b>voorkant</b> van elke dakkapel staat precies in de gevellijn op de muur, met het driehoekige raam erin. Hij hoort bij de kap: een pen bovenop steekt in een tong van de dekplaat.</li>
<li>De twee schuine <b>wangen</b> (78°) zijn losse driehoekjes. Ze hangen aan een lipje van de voorkant.</li>
<li>Elk lang <b>dakvlak</b> valt uiteen in zes stroken. Waar een strook tegen een wang komt (de kilgoot), is precies weggesneden wat anders in de wang zou steken. De stroken worden vastgehouden door lipjes aan hun bovenrand, die in de dekplaat steken.</li>
<li>De <b>dekplaat</b> heeft tien tongen die de bovenkant van de dakkapellen vormen.</li>
</ul>
<div class="grid2">
  __FIG08__
  __FIG09__
</div>
<div class="callout">Een eerste versie gebruikte de kilgootregel van een eerder model (de Bovenkerk in Kampen): elk dakvlak bijsnijden zodat ook zijn bovenkant binnen zijn eigen stuk plattegrond blijft. Bij flauwe daken werkt dat. Bij deze steile vlakken bleef er van de wangen bijna niets over (16 van de 110 mm²). Nu wordt de overlap exact berekend en alleen uit de dakstroken weggesneden: de wangen blijven heel.</div>
</section>

<section id="montage">
<h2>Kan het echt in elkaar?</h2>
<p>Met lipjes door gesloten sleuven kan een onderdeel maar in één richting bewegen. Een <b>montageplanner</b> haalt het model daarom virtueel uit elkaar: steeds zoekt hij een onderdeel dat vrij weg kan schuiven, en controleert dat elke halve millimeter met duizenden meetpunten. Lukt dat tot alleen de grondplaat over is, dan is de omgekeerde volgorde een geldige bouwvolgorde.</p>
<div class="callout">
<b>Wat er eerst misging, en hoe het is opgelost:</b>
<ul>
<li>De planner vond een onderdeel al "vrij" als het niets meer raakte, ook als het daarvoor de lege kerkzaal in schoof. Dat is te soepel: nu telt een onderdeel pas als vrij als het helemaal buiten het model is.</li>
<li>De wangen van de dakkapellen kunnen niet in één rechte lijn op hun plek. In het echt laat je ze van boven zakken en schuif je het laatste stukje op het lipje. De planner kent nu ook zulke <b>bewegingen in twee stappen</b> (eerst hoogstens 6 mm opzij, dan recht weg). __NTWO__ onderdelen gaan zo.</li>
<li>Een spant tussen twee dakkapellen stond in de weg: daar is tussen de voeten van twee wangen maar 1,1 mm ruimte. De spanten staan nu buiten de dakkapellen.</li><li>Om de daken af te kunnen nemen hangen de spanten nu aan de dekplaat (<b>kapspanten</b>) in plaats van tot de vloer te lopen. Eerst kon de kap dan 3 mm opzij schuiven op de muurranden; nu steken de kapspanten 6 mm binnen de muren omlaag, zodat hij alleen recht omhoog kan.</li>
<li>De wangen moeten vóór de dakstroken: daarna is er geen ruimte meer om ze op het lipje te schuiven.</li>
</ul>
<b>Uitkomst: ja.</b> De drie subassemblages (kerkzaal, aanbouw en kap) kunnen in de hand in elkaar, en alles kan daarna botsingsvrij op zijn plek, in de volgorde van de bouwstappen.</div>
<h3>De subassemblages, uit elkaar getrokken</h3>
<p class="muted">Oranje onderdelen schuiven in de getoonde richting op het (bruine) basisonderdeel.</p>
<div class="grid2">__SUBS__</div>
<h3>De bouwstappen</h3>
__STEPS__
</section>

<section id="controles">
<h2>Controles</h2>
<table>
<tr><th>Wat</th><th>Hoe</th><th>Resultaat</th></tr>
<tr><td>Overlappen onderdelen elkaar?</td><td>Elk onderdeel bemonsterd met punten om de 0,4 mm; getest of een punt in een ander onderdeel valt. Vooraf getest met een expres 2 mm verschoven spant: dat gaf 7 overlappende paren.</td><td class="ok">0 overlappende paren</td></tr>
<tr><td>Heeft elk lipje een sleuf?</td><td>Bij het genereren</td><td class="ok">ja, 0 losse lipjes</td></tr>
<tr><td>Te dunne stukjes hout?</td><td>Alles smaller dan 1,2 mm opgespoord</td><td class="ok">0</td></tr>
<tr><td>Vallen onderdelen in stukken?</td><td>Door ramen of sleuven</td><td class="ok">nee</td></tr>
<tr><td>Blijft het vast zonder lijm?</td><td>Elk onderdeel moet via klemverbindingen (lipje in sleuf, vingers) aan de grondplaat hangen, of nergens heen kunnen.</td><td class="ok">ja: __VAST__ van __NP__ onderdelen hangen via klemverbindingen aan de grondplaat; de kap (__NKAP__ onderdelen) klemt in zichzelf en ligt vast op zijn plek, maar kan recht omhoog</td></tr>
<tr><td>Kan het in elkaar?</td><td>Montageplanner (zie hierboven)</td><td class="ok">ja, in __NSTAP__ stappen met 3 subassemblages</td></tr><tr><td>Zijn de daken af te nemen?</td><td>Voor de kap en elk aanbouwdak: kan het, met al het andere aanwezig, recht omhoog weg?</td><td class="ok">ja, alle drie, elk los van de andere</td></tr>
<tr><td>Klopt de vorm?</td><td>AHN-doorsneden en de 3D BAG over het model gelegd</td><td class="ok">goede overeenkomst (zie "Meten")</td></tr>
<tr><td>Klopt het met foto's?</td><td>Camerastandpunt van de foto teruggerekend, model vanuit hetzelfde punt gerenderd</td><td class="warn">foto 1: goed (mediaan 14 px op 1772 px). Foto 2: dak goed, maar de nabije hoek van de aanbouw wijkt 30–40 px af (zie "Model vs. foto")</td></tr>
</table>
<div class="grid2">
  __FIG07__
  __FIG12B__
</div>
</section>

<section id="vereenvoudigingen">
<h2>Vereenvoudigingen en aannames</h2>
<table>
<tr><th>In het echt</th><th>In het model</th><th>Waarom</th></tr>
<tr><td>Ingang: deuren teruggelegen in een portaal onder een iets lagere luifel</td><td>Deuren in de gevellijn; de luifel is een uitloper van het aanbouwdak op dezelfde hoogte</td><td>Eenvoudiger en steviger; op foto 1 is te zien dat de deuren dieper liggen en de luifel lager hangt</td></tr>
<tr><td>Zuidwestgevel van zaal en aanbouw</td><td>Dichte baksteen met dakkapellen</td><td>Street View (april 2025) toont boven een lichtgrijze schutting van golfplaat alleen baksteen; wat achter de schutting zit is niet te zien. De schutting zelf (langs het braakliggende terrein) zit niet in het model.</td></tr>
<tr><td>Westhoek: drie lichtgrijze pijlers met twee smalle ramen</td><td>Drie platen van 6 × 3 mm, 45 mm hoog, los vóór de gevel; ramen in de muur</td><td>Naar Street View; diepte en hoogte geschat (ca. 0,6 × 0,3 × 4,5 m)</td></tr>
<tr><td>Indeling van de aanbouw (zalen, gangen)</td><td>Leeg</td><td>Onbekend</td></tr>
<tr><td>Interieur kerkzaal</td><td>Podium, preekstoel, wit paneel, orgel met bank, 2 kerkenraadsbanken en 15 banken als losse platen; het aantal rijen is geschat</td><td>Naar de interieurfoto&#39;s; geen stoelen, verlichting, liedborden of vouwwand</td></tr>
<tr><td>Plafond: houten latten, schuin langs de kap en vlak in het midden</td><td>Niet nagebouwd; de kap is van binnen kaal hout met spanten</td><td>Anders kan de kap niet in één stuk af</td></tr>
<tr><td>Objecten op het platte dak (ca. 1 m hoog; ventilatie of lichtkoepels, volgens het AHN)</td><td>Weggelaten</td><td>Vanaf de straat niet te zien; wat het precies is, is niet bekend</td></tr>
<tr><td>Ramen met kozijnen en roeden</td><td>Uitsparingen; grote ramen in ruiten verdeeld met stijlen van 1,5 mm</td><td>Echte kozijnen zijn op 1:100 dunner dan 1,2 mm</td></tr>
<tr><td>Metalen bekleding van de dakkapellen, dakgoten, regenpijpen, schoorsteen</td><td>Niet apart; kleur alleen in de afwerking</td><td>Te klein</td></tr>
<tr><td>Dakbedekking in horizontale banen</td><td>Gegraveerde lijnen (5 banen)</td><td>Reliëf zonder extra onderdelen</td></tr>
<tr><td>Het aanbouwdak is één vlak</td><td>Twee delen met een naad in het verlengde van de zaalmuur</td><td>Past zuiniger op de platen; beide delen klemmen op hun eigen muren</td></tr>
</table>
</section>

<section id="weetjes">
<h2>Weetjes</h2>
<div class="kpis">
  <div class="kpi"><b>__CUT__ m</b><span>totale snijlijn van de laser</span></div>
  <div class="kpi"><b>__SLOTS__</b><span>sleuven en inkepingen</span></div>
  <div class="kpi"><b>__AREA__ dm²</b><span>hout in de onderdelen</span></div>
  <div class="kpi"><b>67,5°</b><span>helling van de mansardekap</span></div>
  <div class="kpi"><b>11 mm</b><span>zo diep is een dakkapel op de maquette</span></div>
  <div class="kpi"><b>3 mm</b><span>plaatdikte = 30 cm muur in het echt</span></div>
</div>
<ul>
<li>De daken zijn niet getekend maar <b>berekend</b>: als vlakken met een helling die elkaar snijden. Zo ontstaan de hoeken van de mansardekap en de kilgoten van de dakkapellen vanzelf.</li>
<li>Het hele model is tekst: een script met ruim 600 opdrachten dat SolidCraft stap voor stap uitvoert. Andere plaatdikte of schaal? Eén getal aanpassen en <code>python bouw_alles.py</code>.</li>
<li>De nummers worden aan de <b>binnenkant</b> gegraveerd. Onderdelen met gravure aan de buitenkant (letters, dakbanen) krijgen geen nummer: die staan op de onderdelenkaart.</li>
</ul>
</section>

<section id="vergelijking">
<h2>Model naast de echte kerk</h2>
__VERG__
</section>

<section id="bronnen">
<h2>Bronnen en bestanden</h2>
<ul>
<li>3D BAG (TU Delft / 3DGI), pand 0269100000011961, AHN4 2022 – <a href="https://3dbag.nl">3dbag.nl</a></li>
<li>AHN4 DSM 0,5 m via PDOK (Rijkswaterstaat) – hoogtekaart voor de mansardekap en de dakkapellen</li>
<li>OpenStreetMap (ligging, adres, straten)</li>
<li>Geschiedenis: Hersteld Hervormde Gemeente Wapenveld/Wezep, <a href="https://hhgwezep.nl/kerkgebouw/">hhgwezep.nl/kerkgebouw</a></li>
<li>Google Street View, Spireastraat en Azaleastraat (opnamen april 2025): noordwest-, zuidwest- en zuidoostgevel (alleen bekeken, niet opgenomen)</li>
<li>Foto's: via hhgwezep.nl (volgens de site afkomstig van ReliWiki). De makers zijn niet vermeld en de foto's zijn <b>niet vrij gelicentieerd</b>: ze zijn hier alleen als referentie gebruikt. Deel dit rapport niet openbaar zonder hun toestemming (of bouw het met <code>python build_rapport.py --zonder-fotos</code>).</li>
<li>Ontwerp en controle: SolidCraft (scripts), Python (generator, controles, plaatindeling)</li>
</ul>
<p>In deze map: <code>README.md</code>, <code>BOUWHANDLEIDING.md</code>, <code>TECHNISCHE_DOCUMENTATIE.md</code>, de snijbestanden in <code>snijbestanden/</code> en <code>bestellen/</code>, en het SolidCraft-model <code>bethelkerk.sc</code> (gegroepeerd per bouwdeel).</p>
</section>
</main>
<footer>Bethelkerk Wezep · maquette 1:100 · gemaakt met SolidCraft · niets van dit pakket is al echt gesneden of gebouwd</footer>
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"}}</script>
<script type="module">__JS__</script>
</body>
</html>
"""
FIGS = {
    "__FIG02__": fig("screenshots/02_oost_azaleastraat.png", "Vanaf de Azaleastraat (oosten)", "Vanaf de Azaleastraat: de ingang met luifel en de vijf dakkapellen."),
    "__FIG03__": fig("screenshots/04_west.png", "Vanaf het westen", "Vanaf het westen: de kerkzaal met de mansardekap; de aanbouw ligt erachter."),
    "__FIG_AHN__": fig("bron/bag_ahn_views.png", "AHN-hoogtekaart en doorsneden", "Links de AHN-hoogtekaart met de BAG-omtrek (wit) en de dakkapellen (rood). Midden en rechts: doorsneden van het AHN (grijs) met het model (rood)."),
    "__FIG_BAG__": fig("screenshots/12_vergelijking_3dbag.png", "Model met 3D BAG eroverheen", "Controle: de 3D BAG (rood, doorschijnend) over het bouwpakket. Grondvlak en hoogtes vallen samen; de BAG kent de schuine kap niet."),
    "__FIG10__": fig("screenshots/10_detail_ingang.png", "Detail ingang", "De ingang: glazen deuren onder de luifel, en de gegraveerde letters."),
    "__FIG11__": fig("screenshots/11_detail_raamgevel.png", "Detail raamgevel", "Het grote raam in de inspringende hoek, in ruiten verdeeld."),
    "__FIG08__": fig("screenshots/08_detail_dakkapellen.png", "Detail dakkapellen", "De dakkapellen aan de straatkant: voorkant met driehoekig raam, wangen (licht) en de tongen van de dekplaat."),
    "__FIG09__": fig("screenshots/09_detail_dakkapel_zij.png", "Dakkapellen van opzij", "Van opzij: de wangen liggen in de kilgoot tegen de dakstroken; de lipjes van de voorkant steken door de wangen."),
    "__FIG06__": fig("screenshots/06_interieur_doorsnede.png", "Doorsnede op 3,1 m", "Doorsnede net onder de dakrand: banken, podium, preekstoel en orgel; dwars eroverheen de onderkant van de kapspanten."),
    "__FIG17__": fig("screenshots/17_westhoek.png", "Westhoek", "De westhoek (naar Street View): drie lichtgrijze pijlers met twee smalle ramen ertussen, en de dakkapellen aan de zuidwestkant."),
    "__FIG14__": fig("screenshots/14_zonder_kap.png", "Zonder kap", "De kap eraf: het interieur van de kerkzaal."),
    "__FIG15__": fig("screenshots/15_kap_opgetild.png", "Kap opgetild", "De kap is één geheel en gaat er recht af."),
    "__FIG16__": fig("screenshots/16_dakkapellen_zuidwest.png", "Dakkapellen zuidwest", "De vijf dakkapellen aan de zuidwestkant, en de gegraveerde deur achterin."),
    "__FIG12B__": fig("screenshots/05_boven.png", "Bovenaanzicht", "Bovenaanzicht: tien dakkapellen, de dekplaat met tongen, en de twee aanbouwdaken."),
    "__FIG07__": fig("screenshots/07_dwarsdoorsnede.png", "Dwarsdoorsnede", "Dwarsdoorsnede door dakkapel 3: mansardekap, dekplaat en aanbouw."),
    "__FOTO_INTRO__": foto("01_noordhoek.jpg", "De Bethelkerk vanaf de kruising", "De Bethelkerk vanaf de kruising Spireastraat/Azaleastraat."),
}
sheet = '<figure><img src="snijbestanden/plaat_02_voorbeeld.png" alt="Snijplaat 2" loading="lazy"><figcaption>Snijplaat 2: rood wordt gesneden, blauw gegraveerd.</figcaption></figure>'

# vergelijking met foto's
UITLEG = {
 "01": "Dakkapellen, de hoeken van de mansardekap, het grote raam en de ingang vallen samen. Verschillen: de luifel hangt in het echt iets lager en de deuren liggen dieper; de dakkapelkappen zijn in het echt wat forser.",
 "02": "Het dak met de dakkapellen valt goed samen. De hoek van de aanbouw dichtbij de camera wijkt 30–40 px af: in het model staat hij groter in beeld dan op de foto. Een lagere muur, een andere gevellijn of een hogere camera lossen dat niet op. Mogelijk is de foto vertekend of bijgesneden. Dit is niet opgelost.",
}
VERSCHIL = [
 ("Hoofdvorm", "Kerkzaal met mansardekap; lage platte aanbouw er in een L omheen", "Idem", "Gelijk", "Maten uit 3D BAG + AHN"),
 ("Mansardekap", "Steile donkere vlakken in horizontale banen, plat dak erop", "67,5°, 5 gegraveerde banen, dekplaat", "Gelijk", "Hoogtes uit het AHN"),
 ("Dakkapellen", "Vijf spitse kapellen met driehoekig raam, metaal bekleed", "Vijf kapellen: voorkant met raam, twee wangen, tong van de dekplaat", "Gelijk", "Positie uit de AHN-pieken; vorm uit de foto's"),
 ("Ingang", "Glazen deuren in een portaal onder een iets lagere luifel", "Deuren in de gevellijn onder een luifel op dakhoogte", "Vereenvoudigd", ""),
 ("Letters", "Hersteld Hervormde Kerk naast de ingang; BETHELKERK op de luifel", "Eerste tekst gegraveerd; de luifelrand (3 mm) is te smal voor tekst", "Vereenvoudigd", ""),
 ("Straatgevel naast de ingang", "Twee paar hoge ramen met donkere borstwering", "Idem (borstwering gegraveerd)", "Gelijk", "Plaats naar foto 2 en 3"),
 
 ("Zuidwestkant", "Dakkapellen; baksteen boven een schutting (Street View)", "Dakkapellen, dichte muur", "Gelijk", "Achter de schutting niet te zien"),
 ("Westhoek", "Drie lichtgrijze pijlers met twee smalle ramen (Street View)", "Drie pijlers, twee ramen", "Gelijk", "Maten geschat"),
 ("Zuidoostgevel", "Glazen pui van 4 ruiten, deur, band van 8 bovenlichten (Street View)", "Idem", "Gelijk", ""),
 ("Hoek aanbouw bij de Azaleastraat", "Op foto 2 kleiner in beeld dan het model voorspelt", "Volgens BAG/AHN", "Afwijking", "Niet opgelost (zie boven)"),
]
def tag(t):
    cls = {"Gelijk": "ok", "Vereenvoudigd": "muted", "Aanname": "warn", "Afwijking": "warn"}[t]
    return f'<span class="{cls}">{t}</span>'
tabel = ('<table><tr><th>Onderdeel</th><th>Echte kerk (foto)</th><th>Model</th><th>Beoordeling</th><th>Toelichting</th></tr>'
         + "".join(f"<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{tag(d)}</td><td>{e}</td></tr>" for a, b, c, d, e in VERSCHIL) + "</table>")
if ZONDER_FOTOS:
    verg = "<p class='muted'>Deze versie is zonder de foto's van de echte kerk gebouwd (rechten bij de makers).</p>" + tabel
else:
    verg = ("<p>Steeds een foto van de echte kerk met het model ernaast, vanuit hetzelfde standpunt. Daaronder liggen ze precies over elkaar: sleep de schuif, of zet ze doorschijnend op elkaar.</p>"
            "<p class='muted'>Hoe het standpunt is gevonden: op elke foto zijn herkenbare punten aangewezen (de bovenkant van de dakkapellen, de hoeken van het platte dak, hoeken van de aanbouw), waarvan de plek in het model bekend is. Daaruit is teruggerekend waar de fotograaf stond en met welke lens, aangenomen dat de camera recht stond op ongeveer ooghoogte. De foto's hebben geen EXIF-gegevens, dus de brandpuntsafstand is ook teruggerekend; bij foto 1 is aangenomen dat de fotograaf op de kruising stond.</p>")
    for r in CM:
        nr = r["nr"]; c = CRED[r["foto"]]
        verg += (f'<div class="pair"><h3>{r["titel"]}</h3><div class="grid2">'
                 f'<figure><img src="fotos/{r["foto"]}" alt="Foto: {r["titel"]}" loading="lazy"><figcaption>Foto: {c["maker"]}</figcaption></figure>'
                 f'<figure><img src="screenshots/match_{nr}.png" alt="Model: {r["titel"]}" loading="lazy"><figcaption>Model, vanuit hetzelfde standpunt (camera ca. {r["camera_m"][0]:.0f}, {r["camera_m"][1]:.0f} m; mediane afwijking {r["afwijking_px"]:.0f} px op {r["breedte"]} px)</figcaption></figure></div>'
                 f'<div class="cmp"><img src="fotos/{r["foto"]}" alt="Foto"><div class="top"><img src="screenshots/match_{nr}.png" alt="Model"></div><div class="bar"></div>'
                 f'<span class="lbl l">foto</span><span class="lbl r">model</span></div>'
                 f'<div class="cmpctl"><input type="range" min="0" max="100" value="50" aria-label="schuif tussen foto en model">'
                 f'<label><input type="checkbox" class="blend"> doorschijnend over elkaar</label></div>'
                 f'<p>{UITLEG[nr]}</p></div>')
    verg += "<h3>Verschillen</h3>" + tabel
    verg += "<h3>Het gebouw vroeger</h3><div class='grid2'>" + foto("03_gkv_1977.jpg", "Het gebouw als Gereformeerde Kerk", "Het gebouw als Gereformeerde Kerk (vrijgemaakt), waarschijnlijk vóór de uitbreiding van 1986. Dezelfde dakkapellen; de zuidoosthoek (links) had toen nog hoge ramen.") + "</div>"

out = HTML.replace("__CSS__", CSS).replace("__JS__", JS)
for k, v in FIGS.items(): out = out.replace(k, v)
out = (out.replace("__NP__", str(len(P))).replace("__NPL__", str(nplates)).replace("__NSTAP__", str(len(steps)))
       .replace("__DENS__", f'{bag["b3_puntdichtheid_ahn4"]:.0f}').replace("__NV__", str(bag["b3_n_vlakken"]))
       .replace("__CUT__", f"{per / 1000:.1f}".replace(".", ",")).replace("__SLOTS__", str(slots)).replace("__AREA__", f"{area / 1e4:.0f}")
       .replace("__VAST__", str(vast["vast_via_klem"])).replace("__NKAP__", str(sum(1 for p in P if p.get("group") == "kap"))).replace("__NTWO__", str(n_two))
       .replace("__SHEET__", sheet).replace("__SUBS__", sub_html).replace("__STEPS__", stap_html).replace("__VERG__", verg)
       .replace("__DATA__", json.dumps(data)).replace("__GLB__", glb))

# alle afbeeldingen inbouwen (data-URI, JPEG), zodat het rapport overal werkt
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
naam = "rapport_zonder_fotos.html" if ZONDER_FOTOS else "rapport.html"
open(os.path.join(HERE, naam), "w", encoding="utf8").write(out)
print("ingebouwde afbeeldingen:", len(cache))
print(f"{naam} geschreven:", round(len(out) / 1e6, 1), "MB")
