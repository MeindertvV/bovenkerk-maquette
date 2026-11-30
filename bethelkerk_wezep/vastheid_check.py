"""Lijmvrij-controle: blijft alles vastzitten zonder lijm?

Een onderdeel zit vast als:
  (a) het via klemverbindingen (lipje in sleuf, vingers, kruisinkeping) verbonden is met de grondplaat,
      direct of via andere onderdelen: wrijving in de verbindingen houdt het op zijn plek; of
  (b) het nergens heen kan: in het complete model is er geen enkele richting waarin het vrij weg kan schuiven.

Werkwijze:
  1. Verbindingen uit verbindingen.json (geschreven door gen.py) -> graaf.
  2. Groepen die NIET via klemverbindingen aan de grondplaat hangen, worden als geheel getest:
     kan de groep, met al het andere aanwezig, langs een rechte lijn vrij weg? Zo ja: zonder lijm valt die eraf.
Uitvoer: vastheid.json + lijst van losse onderdelen. Exit-code 1 als er iets los zit."""
import json, os, sys
import numpy as np
from montage_check import load, free_path, directions

HERE = os.path.dirname(os.path.abspath(__file__))
P = load()
byc = {p["code"]: p for p in P}
vb = [tuple(e) for e in json.load(open(os.path.join(HERE, "verbindingen.json")))]
if os.path.exists(os.path.join(HERE, "verbindingen_maaswerk.json")):
    vb += [tuple(e) for e in json.load(open(os.path.join(HERE, "verbindingen_maaswerk.json")))]
adj = {c: set() for c in byc}
for a, b in vb:
    if a in adj and b in adj: adj[a].add(b); adj[b].add(a)

# samenhangende groepen via klemverbindingen
seen, comps = set(), []
for c in byc:
    if c in seen: continue
    stack, comp = [c], []
    seen.add(c)
    while stack:
        x = stack.pop(); comp.append(x)
        for y in adj[x]:
            if y not in seen: seen.add(y); stack.append(y)
    comps.append(comp)
basis = next(p["code"] for p in P if p["name"] == "grondplaat")
AF = json.load(open(os.path.join(HERE, "afneembaar.json"), encoding="utf8")) if os.path.exists(os.path.join(HERE, "afneembaar.json")) else []
af_codes = {c for _, cs in AF for c in cs}
UP = np.array([0, 0, 1.0])
los, afn = [], []
for comp in comps:
    if basis in comp: continue
    group = [byc[c] for c in comp]
    others = [p for p in P if p["code"] not in comp]
    vrij = []
    for d in directions(group, others, allow_down=True):
        ok, _ = free_path(group, others, d)
        if ok: vrij.append(d)
    namen = [f'{c} {byc[c]["name"]}' for c in sorted(comp)]
    alleen_omhoog = vrij and all(np.dot(d, UP) > 0.999 for d in vrij)
    if set(comp) <= af_codes and (alleen_omhoog or not vrij):
        afn.append(namen)
        print(f"afneembaar ({len(comp)} st): ligt vast op zijn plek, kan alleen recht omhoog: " + ", ".join(namen[:4]) + (" …" if len(namen) > 4 else ""))
    elif vrij:
        los.append(dict(onderdelen=namen, richting=[round(float(v), 2) for v in vrij[0]]))
        print(f"LOS zonder lijm ({len(comp)} st, kan weg in richting {np.round(vrij[0], 2)}): " + ", ".join(namen[:6]) + (" …" if len(namen) > 6 else ""))
    else:
        print(f"opgesloten (geen klemverbinding, maar kan nergens heen): " + ", ".join(namen[:6]))
# elk afneembaar dak moet er in het complete model recht af te tillen zijn
niet_af = []
for nm, cs in AF:
    group = [byc[c] for c in cs if c in byc]
    others = [p for p in P if p["code"] not in cs]
    ok, _ = free_path(group, others, UP)
    print(f"dak '{nm}' ({len(group)} st) recht omhoog af te tillen: {'ja' if ok else 'NEE'}")
    if not ok: niet_af.append(nm)
n_vast = sum(len(c) for c in comps if basis in c)
print()
print(f"via klemverbindingen aan de grondplaat: {n_vast} van {len(P)} onderdelen; afneembaar los: {sum(len(a) for a in afn)}")
print(f"los zonder lijm: {sum(len(l['onderdelen']) for l in los)} onderdelen in {len(los)} groepen")
print(f"daken niet af te tillen: {len(niet_af)}")
json.dump(dict(vast_via_klem=n_vast, totaal=len(P), afneembaar=afn, daken_af=[nm for nm, _ in AF if nm not in niet_af], los=los),
          open(os.path.join(HERE, "vastheid.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
sys.exit(1 if (los or niet_af) else 0)
