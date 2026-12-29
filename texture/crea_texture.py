"""Ricostruisce le facce 60 x 120 cm delle mattonelle doccia da una foto del campione.

La foto mostra solo una parte della lastra: si corregge la luce, poi si allunga il disegno fino al rapporto 1:2
con altri ritagli della stessa foto, uniti lungo il percorso meno visibile (taglio di costo minimo).
I colori medi sono avvicinati ai cataloghi Naxos: corten = Bold Beat, damasco = Pictura Frammenti.
Uso: python3 crea_texture.py corten|damasco foto.jpg     -> <nome>-1.jpg, -2.jpg, -3.jpg (1024 x 2048, senza EXIF)
"""
import sys
import numpy as np
from PIL import Image, ImageFilter, ImageOps

W, H, OV = 1024, 2048, 260
TIPI = {
    # ritaglio (sx, alto, dx, basso) in frazioni; correzione di luce e tinta; luminosità;
    # facce: (trasformazione del primo ritaglio, riga di partenza, trasformazione del secondo)
    "corten": dict(crop=(0, 0, 1, 1), luce=0.45, tinta=0.0, lum=1.0, oro=0.9, media=(111, 98, 82), contrasto=0.72,
                   facce=(("i", 0, "i"), ("v", 230, "v"), ("h", 120, "h"))),
    "damasco": dict(crop=(0.01, 0, 0.965, 1), luce=0.95, tinta=0.45, lum=1.0, oro=0, media=(231, 223, 215), contrasto=0.80,
                    facce=(("i", 0, "h"), ("r", 230, "v"), ("h", 120, "i"))),
}
T = {"i": lambda a: a, "v": lambda a: a[::-1], "h": lambda a: a[:, ::-1], "r": lambda a: a[::-1, ::-1]}


def sfoca(a, r):
    """Sfocatura ampia, calcolata in piccolo con bordi riflessi."""
    k = 8
    im = Image.fromarray(np.uint8(np.clip(a, 0, 255))).resize((a.shape[1] // k, a.shape[0] // k), Image.BOX)
    b = np.asarray(im)
    p = min(b.shape[:2]) // 2
    b = np.pad(b, ((p, p), (p, p), (0, 0)), mode="reflect")
    b = np.asarray(Image.fromarray(b).filter(ImageFilter.GaussianBlur(r / k)))[p:-p, p:-p]
    return np.asarray(Image.fromarray(b).resize((a.shape[1], a.shape[0]), Image.BICUBIC)).astype(float)


def verso_catalogo(a, t):
    """Attenua l'oro delle venature e porta colore medio e contrasto verso quelli della lastra a catalogo."""
    if t["oro"]:
        giallo = np.minimum(a[:, :, 0], a[:, :, 1]) - a[:, :, 2]
        m = np.clip((giallo - 22) / 40, 0, 1)[:, :, None] * t["oro"]
        lum = a.mean(axis=2, keepdims=True)
        grana = np.clip(lum / np.maximum(sfoca(a, 16).mean(axis=2, keepdims=True), 1), 0.7, 1.35)
        a = a * (1 - m) + np.array([158, 124, 88]) * grana * m               # ocra spento al posto dell'oro
        freddo = np.clip((a[:, :, 2] - a[:, :, 0] + 14) / 30, 0, 1)[:, :, None]
        a = a + freddo * np.array([-14, 4, 12])                              # zone grigie verso l'azzurro
    a = (a - a.mean(axis=(0, 1))) * t["contrasto"] + np.array(t["media"])
    return np.clip(a, 0, 255)


def carica(foto, t):
    im = ImageOps.exif_transpose(Image.open(foto)).convert("RGB")
    w, h = im.size
    c = t["crop"]
    im = im.crop((int(c[0] * w), int(c[1] * h), int(c[2] * w), int(c[3] * h)))
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    b = sfoca(a, 230)
    lum = b.mean(axis=2, keepdims=True)
    a = a * (lum.mean() / lum) ** t["luce"]                                  # luce non uniforme
    crom = b / lum
    a = a * (crom.mean(axis=(0, 1), keepdims=True) / crom) ** t["tinta"]     # dominanti locali
    return verso_catalogo(np.clip(a * t["lum"], 0, 255), t)


def unisci(sopra, sotto):
    """Sovrappone le ultime OV righe di 'sopra' alle prime OV di 'sotto' lungo il taglio di costo minimo."""
    p, q = sopra[-OV:], sotto[:OV]
    e = sfoca(np.abs(p - q).sum(axis=2, keepdims=True).repeat(3, axis=2) / 3, 8)[:, :, 0] + 2
    c = e.copy()
    for x in range(1, W):
        prec = np.pad(c[:, x - 1], 1, constant_values=1e12)
        c[:, x] += np.minimum(np.minimum(prec[:-2], prec[1:-1]), prec[2:])
    y = int(c[:, -1].argmin())
    taglio = np.zeros(W)
    for x in range(W - 1, -1, -1):
        taglio[x] = y
        if x:
            y0, y1 = max(0, y - 1), min(OV, y + 2)
            y = y0 + int(c[y0:y1, x - 1].argmin())
    m = np.clip((np.arange(OV)[:, None] - taglio[None]) / 10 + 0.5, 0, 1)[:, :, None]
    return np.concatenate([sopra[:-OV], p * (1 - m) + q * m, sotto[OV:]]), c[:, -1].min() / W


def allunga(a, b):
    """Prosegue 'a' con 'b' fino a H righe: un solo ritaglio grande, così il disegno non si ripete a strisce."""
    serve = H - len(a) + OV
    y = min(range(0, len(b) - serve + 1, 6), key=lambda y: np.abs(a[-OV:] - b[y:y + OV]).mean())
    f, costo = unisci(a, b[y:y + serve])
    print("  secondo ritaglio dalla riga", y, "- differenza lungo il taglio %.1f" % costo)
    return f


if __name__ == "__main__":
    nome, foto = sys.argv[1:3]
    t = TIPI[nome]
    base = carica(foto, t)
    for i, (t1, inizio, t2) in enumerate(t["facce"], 1):
        print(nome, i)
        f = allunga(T[t1](base)[inizio:], T[t2](base))
        Image.fromarray(np.uint8(f)).save(f"{nome}-{i}.jpg", quality=82, optimize=True, progressive=True)
