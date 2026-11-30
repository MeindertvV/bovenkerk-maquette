"""Schrijft BOUWHANDLEIDING.md uit de actuele gegevens (bouwstappen.json, montage.json,
subassemblages.json en onderdelenlijst.csv), zodat de handleiding altijd klopt met de snijbestanden."""
import json, os, csv, re, glob
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf8"))
steps, mont, subs = J("bouwstappen.json"), J("montage.json"), J("subassemblages.json")
lst = {r["nummer"]: r for r in csv.DictReader(open(os.path.join(HERE, "onderdelenlijst.csv"), encoding="utf8"), delimiter=";")}

def kant(x, y):
    """lokale richting -> windrichting (x = zuidoost, y = noordoost)"""
    if abs(x) > abs(y): return "zuidoost" if x > 0 else "noordwest"
    return "noordoost" if y > 0 else "zuidwest"

def richting_tekst(e):
    """e['richting'] = richting waarin het onderdeel weg kan; plaatsen gebeurt dus vanuit die kant"""
    x, y, z = e["richting"]
    if z > 0.9: t = "van boven erop zetten"
    elif z > 0.3: t = f"schuin van boven ({kant(x, y)}kant), loodrecht op het dakvlak, erop leggen"
    else: t = f"vanaf de {kant(x, y)}kant aanschuiven"
    if "eerst" in e:
        ex, ey, ez = e["eerst"]
        last = "loodrecht op het wangetje" if ez > 0.1 else f"naar de {kant(-ex, -ey)}kant"
        t = f"van boven laten zakken, {e['eerst_mm']:.0f} mm ernaast, en dan het laatste stukje {last} op het lipje schuiven"
    return t

def tabel(codes):
    out = ["| nr | onderdeel | plaat | maat (mm) |", "|---|---|---|---|"]
    for c in codes:
        r = lst.get(c)
        if r: out.append(f'| {c} | {r["naam"]} | {r["plaat"]} | {r["breedte_mm"]} × {r["hoogte_mm"]} |')
    return "\n".join(out)

UITLEG = {
1: "Bouw de **kerkzaal** in de hand: vier muren met vingers op de hoeken (zie subassemblage *Kerkzaal*). Laat de doos recht omlaag in de grondplaat zakken.",
2: "Zet de acht muren van de **aanbouw** in de hand aan elkaar (zie subassemblage *Aanbouw*): het is een open ketting die om de kerkzaal heen loopt. Laat de ketting recht omlaag in de grondplaat zakken; de korte muur bij het grote raam komt tegen de noordoostmuur van de zaal. Zet dan de drie lichtgrijze **pijlers** bij de westhoek, vóór de noordwestgevel, aan weerszijden van de twee smalle ramen.",
3: "Zet het **interieur** in de zaal, alles recht van boven in de grondplaat: voorin (noordwest) de drie wanden van het **podium** en de **podiumvloer** erop, de **preekstoel** ervoor en het **witte paneel** op het podium tegen de voormuur; rechts daarvan de drie wanden van het **orgel** met de **orgelkap** en de **orgelbank**. Links voorin de twee **kerkenraadsbanken** (dwars gedraaid), tegen de voormuur bij de twee smalle ramen. Daarna de 15 **banken** (6,5 m): één blok, met vrije ruimte langs beide zijmuren. Werk van voor naar achter. Achterin, in de zuidoostmuur aan de zuidwestkant, zit de deuropening naar de consistorie.",
4: "Leg de twee **daken van de aanbouw** erop. Het noordoostelijke deel heeft aan de entreekant de **luifel** boven de deuren. Alle muurlipjes steken door het dak. Ze klemmen, maar je kunt ze er weer recht af trekken om binnen te kijken.",
5: "Bouw de **kap** in de hand (zie subassemblage *Kap*): leg de **dekplaat** ondersteboven, steek de vier **kapspanten** erin, zet de tien **dakkapel-voorkanten** met hun pen in de tongen van de dekplaat en schuif de twintig **wangen** op de lipjes van de voorkanten. Leg dan de **dakvlakken** en de **stroken** tussen de dakkapellen erop (loodrecht op het dakvlak over de spantlipjes; hun bovenrand steekt in de dekplaat). Draai de kap om en zet hem recht van boven op de zaal: de kapspanten zakken binnen de muren en houden hem op zijn plek. **De kap is er altijd weer recht af te tillen**, dan zie je het interieur.",
}

NPL = len(glob.glob(os.path.join(HERE, "snijbestanden", "plaat_*.svg")))
PROEF = next((os.path.basename(f)[6:8].lstrip("0") for f in sorted(glob.glob(os.path.join(HERE, "snijbestanden", "plaat_*.svg")))
              if "PROEF" in open(f, encoding="utf8").read() or "proef" in open(f, encoding="utf8").read()), "?")
md = []
md.append(f"""# Bouwhandleiding – Bethelkerk Wezep 1:100

Deze handleiding is automatisch gemaakt uit het model (`python maak_handleiding.py`). Zo klopt ze altijd met de snijbestanden. Een overzicht met foto's en 3D staat in [rapport.html](rapport.html). Hoe het model gemaakt is, lees je in [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md).

> Niets van dit pakket is al echt gesneden of gebouwd. Alle controles zijn berekeningen op het model. Snijd daarom eerst de proefstrook.

## Wat heb je nodig
- **{NPL} platen** multiplex (of MDF) van 3 mm, 400 × 300 mm (`snijbestanden/`).
- Wat schuurpapier (korrel 180), een pincet en een winkelhaak. Lijm is niet nodig: alles klemt. Wil je het extra stevig, dan mag het wel.

## 1. Proefstrook snijden (eerst doen!)
Op **plaat {PROEF}** staat een strookje met sleuven van 2,7 tot 3,2 mm. Snijd alleen dat, en steek er een stukje van je plaat in. De sleuf die **stevig maar zonder forceren** klemt, is jouw maat. Is dat niet 3.0, zet dan `T` in `gen.py` op die maat en genereer alles opnieuw (`python bouw_alles.py`).

## 2. Lasersnijden
- Open de `.svg` (of `.dxf`) in je lasersoftware. Alles is op ware grootte, in mm.
- **Rood = snijden**, **blauw = graveren**, groen = plaatrand (niet snijden).
- Blauw is: het onderdeelnummer (aan de binnenkant), de **dakpanbanen** op de mansardekap, de letters *Hersteld Hervormde Kerk*, de deuromlijsting en de borstweringen onder de ramen (aan de buitenkant). Onderdelen met gevelgravure liggen daarom gespiegeld op de plaat en hebben geen nummer: zoek ze op in `bestellen/onderdelenkaart.pdf`.
- **Goedkoper, zonder nummers**: de bestanden in `bestellen/` hebben geen nummergravure (de gevelgravure blijft). Gebruik dan de onderdelenkaart en schrijf de nummers met potlood op de binnenkant voordat je de onderdelen uit de plaat haalt.
- Snijd binnencontouren vóór buitencontouren ("cut inner shapes first"). De wangen van de dakkapellen en de banken zijn klein: laat ze in de plaat liggen tot je ze nodig hebt.

## 3. Waarom subassemblages?
Een muur met onderlipjes moet recht **omlaag** de grondplaat in. Zit er ook een zijlipje in een buurmuur, dan moet hij tegelijk **opzij**, en dat kan niet. Daarom zet je de kerkzaal, de aanbouw en de kap eerst "in de hand" in elkaar, zonder grondplaat, en laat je elk geheel daarna recht omlaag op de grondplaat zakken. Een computercontrole (`montage_check.py`) heeft nagerekend dat deze volgorde echt werkt: geen enkel onderdeel hoeft ergens doorheen.

Algemene tips:
- Alles **klemt**: lipjes gaan stevig in de sleuven. Wil je toch lijmen, doe dat dan met een tandenstoker in de sleuven, niet op de zichtvlakken.
- Klemt iets, schuur dan het **lipje** iets bij, niet de sleuf.
- In de plaatjes zijn de nieuwe onderdelen oranje.

## 4. Subassemblages (eerst in de hand)
""")
for g, cs in subs:
    info = mont["subassemblages"][g]
    fn = re.sub(r"[^a-z0-9]+", "_", g.lower()).strip("_")
    md.append(f"### {g}\n![{g}](screenshots/sub_{fn}.png)\n")
    md.append(f"Begin met **{info['basis']}** (bruin in het plaatje). Daarna, in deze volgorde:\n")
    for i, e in enumerate(info["volgorde"], 1):
        md.append(f"{i}. {e['unit']} – {richting_tekst(e)}")
    md.append("")
md.append("## 5. De bouwstappen\n")
volg = {c: e for e in mont["volgorde"] for c in e["codes"]}
for s in steps:
    codes = [o.split(" ", 1)[0] for o in s["onderdelen"]]
    md.append(f"### Stap {s['stap']} – {s['titel']}\n![stap {s['stap']}](screenshots/stap_{s['stap']}.png)\n")
    md.append(UITLEG[s["stap"]] + "\n")
    md.append(tabel(codes) + "\n")
    los = [(c, volg[c]) for c in codes if c in volg and len(volg[c]["codes"]) == 1]
    if los:
        md.append("Plaatsen: " + "; ".join(f"{c} {richting_tekst(e)}" for c, e in los) + ".\n")
md.append("""## 6. Afwerking (optioneel)
- Banken en orgel licht beitsen (eiken), podium en preekstoel baksteenrood, de pijlers lichtgrijs. Mansardekap en dekplaat donker bruingrijs beitsen (de echte kap heeft donkere leien/shingles), muren roodbruin of licht laten (baksteen), de dakkapel-voorkanten en de rand van het aanbouwdak crème (de echte dakkapellen zijn met licht metaal bekleed). Doe dat **vóór** het in elkaar zetten, maar niet in de sleuven en op de lipjes: verf maakt ze dikker.
- Achter de ramen kun je transparant of matwit folie plakken.
- Uitstekende lipjes op de gevels kun je na het in elkaar zetten vlak schuren.
""")
open(os.path.join(HERE, "BOUWHANDLEIDING.md"), "w", encoding="utf8").write("\n".join(md))
print("BOUWHANDLEIDING.md geschreven")
