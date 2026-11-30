"""Schrijft BOUWHANDLEIDING.md uit de actuele gegevens (bouwstappen.json, montage.json,
subassemblages.json en de onderdelenlijsten), zodat de handleiding altijd klopt met de snijbestanden."""
import json, os, csv, re
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf8"))
steps, mont, subs = J("bouwstappen.json"), J("montage.json"), J("subassemblages.json")
lst = {r["nummer"]: r for r in csv.DictReader(open(os.path.join(HERE, "onderdelenlijst.csv"), encoding="utf8"), delimiter=";")}
lst.update({r["nummer"]: r for r in csv.DictReader(open(os.path.join(HERE, "onderdelenlijst_snijbestanden_maaswerk.csv"), encoding="utf8"), delimiter=";")})

def richting_tekst(d):
    """d = richting waarin het onderdeel weg kan; plaatsen gebeurt dus vanuit die kant"""
    x, y, z = d
    if z > 0.9: return "van boven erop zetten"
    if z > 0.4:
        side = "noord" if y > 0.3 else "zuid" if y < -0.3 else "oost" if x > 0.3 else "west"
        return f"schuin van boven ({side}kant), loodrecht op het dakvlak, erop leggen"
    side = "noord" if y > 0.7 else "zuid" if y < -0.7 else "oost" if x > 0.7 else "west" if x < -0.7 else "opzij"
    return f"vanaf de {side}kant aanschuiven" if side != "opzij" else "schuin van opzij aanschuiven"

def tabel(codes):
    out = ["| nr | onderdeel | plaat | maat (mm) |", "|---|---|---|---|"]
    for c in codes:
        r = lst.get(c)
        if r: out.append(f'| {c} | {r["naam"]} | {r["plaat"]} | {r["breedte_mm"]} × {r["hoogte_mm"]} |')
    return "\n".join(out)

UITLEG = {
1: "Bouw eerst de **toren** en de twee **bijgebouwtjes** als subassemblage (zie hierboven). Zet ze dan recht omlaag in de grondplaat.",
2: "Zet de **kern** in elkaar (zie subassemblage *Kern schip + koor*). Leg de noordmuur plat, steek de spanten en de koorsluiting erin, en leg de zuidmuur erop. Zet dan het geheel recht omlaag in de grondplaat, tegen de toren aan. Het lukt het makkelijkst als je eerst één kant van de lipjes in de sleuven laat vallen.",
3: "Bouw de **zijbeuken** (zaagtandmuur + westmuur) en de **portalen** (de gegraveerde dubbele deur naar buiten), en zet ze in de grondplaat.",
4: "Zet de muurdelen van de **kooromgang** één voor één in de grondplaat. Binnenin zijn geen spanten nodig. Schuif daarna het **dak van de kooromgang** van boven over het koor: het rust op de buitenmuren en klemt om het koor.",
5: "Leg eerst de schuine **daken van de bijgebouwen** (de westmuur van elk bijgebouw steekt erdoor). Laat dan de **dakjes van de zijbeuken** recht van boven op hun plek zakken: de zaagtandmuur heeft verticale lipjes die door het dakje steken. Leg dan de twee grote **schipdakvlakken** loodrecht op het dakvlak over de spantlipjes. Het hoofddak loopt in één stuk over de viering en ligt over de bovenkant van de zijbeukdakjes.",
6: "Bouw beide **transeptarmen** (zijmuur, spanten, gevel, tweede zijmuur) en laat ze recht van boven tegen de kern in de grondplaat zakken. Ze haken over de rand van het schipdak, daarom komen ze pas nu.",
7: "Zet de **balustrade** op de uitstekende muurlipjes, daarna de **torendekplaat**, en de **spits**. De spits heeft twee hellingen: een steile naald en daaromheen een flauwe voet. Zet eerst kern B op de dekplaat, schuif de naaldvlakken N en Z tegen zijn lipjes (de inkeping onderin valt over de kern) en leg de voetvlakken N en Z ertegenaan. Laat dan kern A (met het kruisje bovenop) van boven over kern B zakken en zet de naald- en voetvlakken W en O. Steek als laatste de twee puntvinnetjes links en rechts in kern A, net boven de naaldvlakken. Leg dan de koor- en **transeptdaken** loodrecht op het dakvlak over de spantlipjes; de transeptdaken met hun schuine **schild** aan het eind sluiten aan op het schipdak (het schild rust op een klein schildspantje).",
}

import glob
NPL = len(glob.glob(os.path.join(HERE, "snijbestanden", "plaat_*.svg")))
PROEF = next((os.path.basename(f)[6:8].lstrip("0") for f in sorted(glob.glob(os.path.join(HERE, "snijbestanden", "plaat_*.svg")))
              if "PROEF" in open(f, encoding="utf8").read()), "?")
md = []
md.append(f"""# Bouwhandleiding – Bovenkerk Kampen 1:300

Deze handleiding is automatisch gemaakt uit het model (`python maak_handleiding.py`). Zo klopt ze altijd met de snijbestanden. Een overzicht met foto's en 3D staat in [rapport.html](rapport.html). Hoe het model gemaakt is, lees je in [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md).

## Wat heb je nodig
- **{NPL} platen** multiplex van 3 mm, 400 × 300 mm (`snijbestanden/`).
- Optioneel voor het maaswerk: **1 plaatje van 1 mm**, 200 × 150 mm (vliegtuigtriplex of stevig karton; `snijbestanden_maaswerk/`).
- Wat schuurpapier (korrel 180), een pincet en een winkelhaak. Lijm is niet nodig: alles klemt. Wil je het extra stevig, dan mag het wel.

## 1. Proefstrook snijden (eerst doen!)
Op **plaat {PROEF}** staat een strookje `PROEF` met sleuven van 2,7 tot 3,2 mm. Snijd alleen dat, en steek er een stukje van je plaat in. De sleuf die **stevig maar zonder forceren** klemt, is jouw maat. Is dat niet 3.0, zet dan `T` in `gen.py` op die maat en genereer alles opnieuw (zie [README.md](README.md#opnieuw-genereren)).

## 2. Lasersnijden
- Open de `.svg` (of `.dxf`) in je lasersoftware. Alles is op ware grootte, in mm.
- **Rood = snijden**, **blauw = graveren** (onderdeelnummer, aan de binnenkant), groen = plaatrand (niet snijden).
- **Goedkoper, zonder gravure**: de bestanden in `bestellen/` hebben geen nummers. Gebruik dan `bestellen/onderdelenkaart.pdf` en schrijf de nummers met potlood op de binnenkant voordat je de onderdelen uit de plaat haalt. Zie `bestellen/PRIJZEN.md`.
- Snijd binnencontouren vóór buitencontouren ("cut inner shapes first").
- Het maaswerk is fijn (stijlen van 0,8 mm): snijd het met lage snelheid/vermogen en laat het in de plaat liggen tot je het nodig hebt.

## Maaswerk (optioneel): eerst in de muren klemmen
Elk maaswerkstuk past **klemmend in zijn raam**: de buitenrand is 0,12 mm groter gesneden. Leg de muur plat op een vlakke plank, **buitenkant naar beneden**, en druk het maaswerk van binnenuit in het raam tot het op de plank rust. Dan ligt het gelijk met de buitenkant. Doe dit vóórdat je de subassemblages bouwt. Klemt het te los, dan een druppel lijm; te strak, dan de rand licht schuren. Het nummer op het maaswerk (M..) hoort bij de muur in de naam (zie `onderdelenlijst_snijbestanden_maaswerk.csv`).

## 3. Waarom subassemblages?
Een muur met onderlipjes moet recht **omlaag** de grondplaat in. Zit er ook een zijlipje in een buurmuur, dan moet hij tegelijk **opzij**, en dat kan niet. Daarom zet je eerst een paar groepen "in de hand" in elkaar, zonder grondplaat, en laat je elk geheel daarna recht omlaag op de grondplaat zakken. Een computercontrole (`montage_check.py`) heeft nagerekend dat deze volgorde echt werkt: geen enkel onderdeel hoeft ergens doorheen.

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
        md.append(f"{i}. {e['unit']} – {richting_tekst(e['richting'])}")
    md.append("")
md.append("## 5. De bouwstappen\n")
for s in steps:
    codes = [o.split(" ", 1)[0] for o in s["onderdelen"]]
    md.append(f"### Stap {s['stap']} – {s['titel']}\n![stap {s['stap']}](screenshots/stap_{s['stap']}.png)\n")
    md.append(UITLEG[s["stap"]] + "\n")
    md.append(tabel(codes) + "\n")
md.append("""## 6. Afwerking (optioneel)
- Daken donkergrijs beitsen of schilderen (lei), muren licht beitsen. Doe dat **vóór** het in elkaar zetten, maar niet in de sleuven en op de lipjes (verf maakt ze dikker).
- Achter het maaswerk kun je transparant of matwit folie plakken.
- Uitstekende lipjes op de gevels kun je na het in elkaar zetten vlak schuren.
""")
open(os.path.join(HERE, "BOUWHANDLEIDING.md"), "w", encoding="utf8").write("\n".join(md))
print("BOUWHANDLEIDING.md geschreven")
