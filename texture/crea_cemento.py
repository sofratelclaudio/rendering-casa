"""Genera le facce del gres effetto cemento spazzolato Mirage Glocal: GC 01 Clear SP (60 x 120) e GC 07 Sugar SP (60 x 60 e 60 x 120).

Il disegno è calcolato, non copiato: dal catalogo vengono solo il colore medio e l'ampiezza delle variazioni.
Uso: python3 crea_cemento.py     -> gc01-1..3.jpg (1024 x 2048) gc07-1..4.jpg (1024 x 1024) e gc07-60x120-1..3.jpg (1024 x 2048)
"""
import numpy as np
from PIL import Image

W, H = 1024, 2048
# nome: (colore medio, deviazione standard della luminosità, altezza, semi). Valori dai campioni del catalogo,
# tranne i colori, schiariti per scelta: a catalogo GC 01 = (214, 210, 201) con deviazione 5.1, GC 07 = (173, 160, 141)
TIPI = {
    "gc01": ((245, 243, 238), 3.6, H, (101, 202, 303)),
    "gc07": ((234, 231, 224), 3.3, W, (411, 422, 433, 444)),
    "gc07-60x120": ((234, 231, 224), 3.3, H, (511, 522, 533)),
}


def rumore(r, cx, cy):
    """Rumore morbido con macchie larghe cx e alte cy pixel, media 0 e deviazione 1."""
    g = r.normal(size=(H // cy + 4, W // cx + 4)).astype(np.float32)
    im = Image.fromarray(g).resize(((W // cx + 4) * cx, (H // cy + 4) * cy), Image.BICUBIC)
    a = np.asarray(im)[cy:cy + H, cx:cx + W]
    return (a - a.mean()) / a.std()


def faccia(seme, colore, variazione, alta):
    r = np.random.default_rng(seme)
    nuvole = sum(p * rumore(r, c, c) for c, p in ((420, .35), (190, .6), (90, .7), (44, .6), (20, .5), (9, .35), (5, .25)))
    # spatolate: segni corti nei due versi, presenti solo a zone
    zona = 1 / (1 + np.exp(-2 * rumore(r, 230, 230)))
    segni = zona * rumore(r, 5, 26) + (1 - zona) * rumore(r, 30, 5)
    grana = rumore(r, 2, 2)
    v = nuvole + .38 * segni + .16 * grana
    v = (v - v.mean()) / v.std()
    v = np.where(v < 0, v * 1.1, v * .9) * variazione          # ombre un po' più marcate delle luci
    v -= v.mean()
    a = np.stack([colore[0] + v, colore[1] + v, colore[2] + v], axis=2)
    return Image.fromarray(np.uint8(np.clip(a.round(), 0, 255))).crop((0, 0, W, alta))


if __name__ == "__main__":
    for nome, (colore, variazione, alta, semi) in TIPI.items():
        for i, seme in enumerate(semi, 1):
            im = faccia(seme, colore, variazione, alta)
            im.save(f"{nome}-{i}.jpg", quality=85, optimize=True, progressive=True)
            a = np.asarray(im, float)
            print(nome, i, im.size, "media", a.mean((0, 1)).round(1), "deviazione %.1f" % a.mean(2).std())
