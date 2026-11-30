"""welke stenen hangen los (niet via noppen verbonden met de grondplaat)? per materiaal en of er iets onder zit"""
import sys, json, numpy as np
import legger as LG, voxel as VX
from collections import Counter
nv = sys.argv[1] if len(sys.argv) > 1 else "minifig"
B, M = VX.load_model(); cfg = LG.NIVEAUS[nv]
V = VX.voxelize(B, M, cfg['scale'], LG.BOUNDS, ss=cfg['ss'], weights=LG.WEIGHTS)
col, vol = LG.kleurraster(V, cfg)
zmax = int(np.nonzero((col>=0).any((0,1)))[0].max())+1; zmax=-(-zmax//3)*3; col=col[:,:,:zmax]; vol=vol[:,:,:zmax]
for r in range(3):
    parts = LG.grondplaat(col) + LG.leg(col); chk, idg = LG.controle(parts, col.shape)
    if not LG.ondersteun(col, vol, parts, chk['los_idx']): break
parts = LG.grondplaat(col) + LG.leg(col); chk, idg = LG.controle(parts, col.shape)
names = V['materialen']
def matof(p):
    m = V['mat'][p['x'], p['y'], min(p['z0'], V['mat'].shape[2]-1)]; return names[m] if m >= 0 else '?'
los = chk['los_idx']; tot = Counter(matof(p) for p in parts)
for k, v in Counter(matof(parts[i]) for i in los).most_common(): print(f"{k:20s} los {v:6d} van {tot[k]:6d}")
emp = sum(1 for i in los if (idg[parts[i]['x']:parts[i]['x']+parts[i]['sx'], parts[i]['y']:parts[i]['y']+parts[i]['sy'], parts[i]['z0']] < 0).all())
print('totaal los', len(los), '- waarvan zonder iets eronder:', emp)
