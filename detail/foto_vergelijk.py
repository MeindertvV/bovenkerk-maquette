"""Render het detailmodel vanuit de teruggerekende camera's van camera_match.json (maquette 1:300 -> detail 1:100)
en leg het over de foto: detail/shots/foto_<nr>.png (links foto, midden model, rechts overlay)."""
import json, os, glob, subprocess, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"
K = 3.0   # 1:300 -> 1:100
for c in json.load(open(os.path.join(ROOT, "camera_match.json"))):
    cam = dict(c["camera"]); cam["target"] = [v * K for v in cam["target"]]; cam["distance"] *= K
    out = os.path.join(HERE, "shots", f"model_{c['nr']}.png")
    subprocess.run([SC, "snapshot", "--in", os.path.join(HERE, "bovenkerk_detail.sc"), "--out", out, "--width", str(c["breedte"]), "--height", str(c["hoogte"]),
                    "--no-grid", "--no-axes", "--camera", json.dumps(cam)], capture_output=True)
    foto = Image.open(os.path.join(ROOT, "fotos", c["foto"])).convert("RGB").resize((c["breedte"], c["hoogte"]))
    mod = Image.open(out).convert("RGB")
    over = Image.blend(foto, mod, 0.5)
    W, H = foto.size; s = 0.5
    sheet = Image.new("RGB", (int(3 * W * s), int(H * s)), "white")
    for i, im in enumerate((foto, mod, over)): sheet.paste(im.resize((int(W * s), int(H * s))), (int(i * W * s), 0))
    sheet.save(os.path.join(HERE, "shots", f"foto_{c['nr']}.png")); print("foto", c["nr"])
