"""Onderdelen en kleuren voor de LEGO-versie.

Onderdeelnummers zijn LDraw-nummers; voor deze gangbare stenen is het BrickLink-nummer hetzelfde.
Maten in noppen (w = lengte langs de lange as, d = breedte) en plaathoogtes (h: plaat = 1, steen = 3).
LDraw: 1 nop = 20 LDU, 1 plaat = 8 LDU, oorsprong van een steen = midden van de bovenkant.
"""

# (w, d): onderdeel   -- w >= d, lange as langs LDraw-X
BRICKS = {
    (1, 1): "3005", (2, 1): "3004", (3, 1): "3622", (4, 1): "3010", (6, 1): "3009", (8, 1): "3008",
    (2, 2): "3003", (3, 2): "3002", (4, 2): "3001", (6, 2): "2456", (8, 2): "3007",
}
PLATES = {
    (1, 1): "3024", (2, 1): "3023", (3, 1): "3623", (4, 1): "3710", (6, 1): "3666", (8, 1): "3460",
    (2, 2): "3022", (3, 2): "3021", (4, 2): "3020", (6, 2): "3795", (8, 2): "3034",
}
BASEPLATES = {   # alleen voor de grondplaat
    (4, 4): "3031", (6, 4): "3032", (8, 4): "3035", (6, 6): "3958", (8, 6): "3036", (10, 6): "3033",
    (8, 8): "41539", (16, 8): "92438",
}
GLASS = {(1, 1): "3005", (2, 1): "3065", (4, 1): "3066"}   # doorzichtig: 1x2 en 1x4 zonder buisjes
SLOPE45 = "3040"   # Slope 45 2 x 1: oorsprong op de achterste nop, schuine kant naar -Z

NAMEN = {
    "3005": "Brick 1 x 1", "3004": "Brick 1 x 2", "3622": "Brick 1 x 3", "3010": "Brick 1 x 4", "3009": "Brick 1 x 6",
    "3008": "Brick 1 x 8", "3003": "Brick 2 x 2", "3002": "Brick 2 x 3", "3001": "Brick 2 x 4", "2456": "Brick 2 x 6",
    "3007": "Brick 2 x 8", "3024": "Plate 1 x 1", "3023": "Plate 1 x 2", "3623": "Plate 1 x 3", "3710": "Plate 1 x 4",
    "3666": "Plate 1 x 6", "3460": "Plate 1 x 8", "3022": "Plate 2 x 2", "3021": "Plate 2 x 3", "3020": "Plate 2 x 4",
    "3795": "Plate 2 x 6", "3034": "Plate 2 x 8", "3031": "Plate 4 x 4", "3032": "Plate 4 x 6", "3035": "Plate 4 x 8",
    "3958": "Plate 6 x 6", "3036": "Plate 6 x 8", "3033": "Plate 6 x 10", "41539": "Plate 8 x 8", "92438": "Plate 8 x 16",
    "3065": "Brick 1 x 2 without Bottom Tube", "3066": "Brick 1 x 4 without Bottom Tubes", "3040": "Slope 45 2 x 1",
    "3039": "Slope 45 2 x 2", "3038": "Slope 45 2 x 3", "3037": "Slope 45 2 x 4", "3043": "Slope 45 2 x 2 Double",
    "3665": "Slope 45 2 x 1 Inverted", "4589": "Cone 1 x 1", "3062b": "Brick Round 1 x 1", "3941": "Brick Round 2 x 2",
    "98283": "Brick 1 x 2 with Masonry Profile", "15533": "Brick 1 x 4 with Masonry Profile",
    "3070b": "Tile 1 x 1", "3069b": "Tile 1 x 2", "63864": "Tile 1 x 3", "2431": "Tile 1 x 4", "6636": "Tile 1 x 6",
    "3633": "Fence 1 x 4 x 1", "2877": "Brick 1 x 2 with Grille", "60481": "Slope 65 2 x 1 x 2", "3045": "Slope 45 2 x 2 Double Convex", "87580": "Plate 2 x 2 with 1 Center Stud",
    "4162": "Tile 1 x 8", "3068b": "Tile 2 x 2", "26603": "Tile 2 x 3", "87079": "Tile 2 x 4", "2412b": "Tile 1 x 2 Grille",
}

# ---- creatieve onderdelen (Minifig-niveau)
# dakpannen per breedte (langs de goot): oorsprong = midden van de achterste rij, schuine kant naar -Z
SLOPES = {1: "3040", 2: "3039", 3: "3038", 4: "3037"}
RIDGE2 = "3043"          # 2x2 dubbel: nok in het midden, oorsprong in het midden
INVSLOPE = "3665"        # 2x1 omgekeerd: oorsprong op de ondersteunde (achterste) nop, overstek naar -Z
CONE = "4589"; ROUND1 = "3062b"; ROUND2 = "3941"
MASONRY = {(2, 1): "98283", (4, 1): "15533"}
TILES = {(1, 1): "3070b", (2, 1): "3069b", (3, 1): "63864", (4, 1): "2431", (6, 1): "6636", (8, 1): "4162",
         (2, 2): "3068b", (3, 2): "26603", (4, 2): "87079"}
GRILLE = "2412b"
SLOPE65 = "60481"        # Slope 65 2x1x2: zoals 3040, maar twee stenen hoog (oorsprong bovenop de achterste nop)
FENCE = "3633"           # Fence 1x4x1 (een steen hoog): opengewerkte balustrades
GRILLE_BRICK = "2877"    # Brick 1x2 met rooster aan de lange zijden: galmborden
CORNER = "3045"          # Slope 45 2x2 dubbel convex: nop op de achterste hoek, hellingen naar lokaal +X en -Z
JUMPER = "87580"         # Plate 2x2 met 1 nop in het midden (voor een kegel midden op een 2x2-pinakel)
# LDraw-bestandsnaam waar die afwijkt van het BrickLink-nummer
LDRAW_FILE = {"3665": "3665a", "60481": "60481a"}
def ldraw_file(pid): return LDRAW_FILE.get(pid, pid) + ".dat"

# LEGO-kleuren: naam -> (LDraw-code, BrickLink-kleur-id, hex voor de viewer)
KLEUREN = {
    "Tan": (19, 2, "#e4cd9e"),
    "Dark Tan": (28, 69, "#958a73"),
    "Reddish Brown": (70, 88, "#582a12"),
    "Dark Orange": (484, 68, "#a95500"),
    "Dark Bluish Gray": (72, 85, "#6c6e68"),
    "Light Bluish Gray": (71, 86, "#a0a5a9"),
    "White": (15, 1, "#f4f4f4"),
    "Black": (0, 11, "#1b2a34"),
    "Trans-Clear": (47, 12, "#e8f4f8"),
    "Trans-Black": (40, 13, "#3a3f4a"),
    "Dark Blue": (272, 63, "#0a3463"),
    "Pearl Gold": (297, 115, "#aa7f2e"),
    "Dark Brown": (308, 120, "#352100"),
}

# materiaal uit het detailmodel -> LEGO-kleur
MATERIAAL_KLEUR = {
    "natuursteen": "Tan", "natuursteen_binnen": "Tan", "zandsteen_licht": "Tan", "tufsteen": "Dark Tan",
    "baksteen": "Reddish Brown", "baksteen_rood": "Dark Orange",
    "leisteen": "Dark Bluish Gray", "lood": "Dark Bluish Gray",
    "glas": "Trans-Clear", "maaswerk": "Tan", "balustrade": "Tan", "goud": "Pearl Gold", "wijzerplaat": "Dark Blue",
    "deur": "Dark Brown", "hout": "Reddish Brown", "ijzer": "Black",
    "grond": "Light Bluish Gray", "gewelf": "White", "rib": "Tan", "vloer": "Light Bluish Gray",
}
DAK = {"leisteen", "lood"}
GLAS_KLEUR_DICHT = "Black"   # op Micro/Midi worden ramen dichte zwarte stenen

def ldraw_rot(direction):
    """rotatiematrix (9 getallen) zodat lokaal -Z (voorkant van een dakpan) naar 'direction' wijst.
    direction in wereld-rasterassen: (1,0)=+x (oost), (0,1)=+y (noord). LDraw: X = x, Y = -z, Z = y."""
    return {(0, -1): (1, 0, 0, 0, 1, 0, 0, 0, 1),
            (0, 1): (-1, 0, 0, 0, 1, 0, 0, 0, -1),
            (1, 0): (0, 0, -1, 0, 1, 0, 1, 0, 0),
            (-1, 0): (0, 0, 1, 0, 1, 0, -1, 0, 0)}[direction]

ROT0 = (1, 0, 0, 0, 1, 0, 0, 0, 1)
ROT90 = (0, 0, 1, 0, 1, 0, -1, 0, 0)    # lange as langs LDraw-Z (= wereld y)
