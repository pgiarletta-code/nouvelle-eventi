from PIL import Image

OUT = "/app/frontend/public/platform"
A = Image.open("/app/scripts/brand/ne_alpha.png")
W = Image.open("/app/scripts/brand/ne_alpha_white.png")
SPLIT = 615


def trim(img, pad=8):
    x0, y0, x1, y1 = img.getchannel("A").point(lambda p: 255 if p > 8 else 0).getbbox()
    return img.crop((max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)))


def rs(img, w):
    return img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)


def build(src, suffix):
    rs(trim(src), 600).save(f"{OUT}/nouvelle-eventi-logo{suffix}.png", optimize=True)
    mark = trim(src.crop((0, 0, src.width, SPLIT)))
    word = trim(src.crop((0, SPLIT, src.width, src.height)))
    rs(word, 600).save(f"{OUT}/nouvelle-eventi-wordmark{suffix}.png", optimize=True)
    h = 300
    m = mark.resize((round(mark.width * h / mark.height), h), Image.LANCZOS)
    wh = round(h * 0.8)
    wd = word.resize((round(word.width * wh / word.height), wh), Image.LANCZOS)
    hor = Image.new("RGBA", (m.width + 40 + wd.width, h), (0, 0, 0, 0))
    hor.alpha_composite(m, (0, 0))
    hor.alpha_composite(wd, (m.width + 40, (h - wh) // 2))
    rs(hor, 800).save(f"{OUT}/nouvelle-eventi-horizontal{suffix}.png", optimize=True)
    return mark


mark = build(A, "")
build(W, "-white")
s = max(mark.size) + 24
sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
sq.alpha_composite(mark, ((s - mark.width) // 2, (s - mark.height) // 2))
for n in (512, 192, 64, 32):
    sq.resize((n, n), Image.LANCZOS).save(f"{OUT}/icon-{n}.png", optimize=True)
sq.resize((256, 256), Image.LANCZOS).save(f"{OUT}/favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
