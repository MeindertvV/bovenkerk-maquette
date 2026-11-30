"""Alles voor de LEGO-versie in een keer: stenen leggen per niveau (legger.py) en de viewer schrijven.
    python lego/bouw_lego.py                 # alle niveaus opnieuw + viewer
    python lego/bouw_lego.py --alleen-viewer # alleen viewer.html uit de bestaande uit/viewer_*.json
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "uit")
NIVEAUS = ["micro", "midi", "minifig"]

def viewer():
    data = {}
    for nv in NIVEAUS:
        fn = os.path.join(OUT, f"viewer_{nv}.json")
        if os.path.exists(fn): data[nv] = json.load(open(fn))
    html = open(os.path.join(HERE, "viewer_template.html"), encoding="utf-8").read().replace("/*DATA*/", json.dumps(data, separators=(",", ":")))
    open(os.path.join(HERE, "viewer.html"), "w", encoding="utf-8").write(html)
    json.dump({k: v["stats"] for k, v in data.items()}, open(os.path.join(OUT, "samenvatting.json"), "w"), indent=1, ensure_ascii=False)
    print("viewer.html:", ", ".join(f"{k} {v['stats']['onderdelen']} onderdelen" for k, v in data.items()))

if __name__ == "__main__":
    if "--alleen-viewer" not in sys.argv:
        import legger, voxel
        B, M = voxel.load_model()
        groepen = json.load(open(os.path.join(voxel.ROOT, "detail", "materialen.json")))["groepen"]
        for nv in NIVEAUS: legger.bouw(nv, B, M, groepen)
    viewer()
    if "--publiceer" in sys.argv:
        import publiceer; publiceer.main()
