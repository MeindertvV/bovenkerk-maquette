"""Zet de LEGO-viewer op de website (calvintomoor.com/assets/bovenkerk/) op de server.

viewer.html is een paginafragment (voor de Claude-Artifact); hier wordt er een volledig HTML-document van gemaakt
en met scp naar de server gezet. De PRDL-site serveert /assets/* al publiek, dus er hoeft niets aan de
Caddy-configuratie of de containers te veranderen. Caddy cachet 5 minuten (Cache-Control max-age=300).
    python lego/publiceer.py
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HOST = "server"                                                       # uit ~/.ssh/config
DOEL = "/data/prdl/DigitalRivet/frontend/assets/bovenkerk"
URL = "https://calvintomoor.com/assets/bovenkerk/"

def document():
    frag = open(os.path.join(HERE, "viewer.html"), encoding="utf-8").read()
    head_end = frag.index("</style>") + len("</style>")
    head, body = frag[:head_end], frag[head_end:]
    head = head.replace('<meta charset="utf-8">', "")
    return ('<!doctype html>\n<html lang="nl">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + head + "\n</head>\n<body>\n" + body + "\n</body>\n</html>\n")

def main():
    out = os.path.join(HERE, "uit", "web", "index.html"); os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(document())
    subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"mkdir -p {DOEL}"], check=True)
    subprocess.run(["scp", "-q", "-o", "BatchMode=yes", out, f"{HOST}:{DOEL}/index.html.nieuw"], check=True)
    subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"mv {DOEL}/index.html.nieuw {DOEL}/index.html"], check=True)   # in een keer vervangen
    print("gepubliceerd:", URL, f"({os.path.getsize(out) / 1e6:.1f} MB)")

if __name__ == "__main__":
    main()
