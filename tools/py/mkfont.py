"""한글 brfnt 생성: 원본의 비(非)일본어 글리프는 유지하고, 필요한 글자를 TTF로 렌더링해 추가.
python mkfont.py <원본.brfnt> <출력.brfnt> <ttf> <글자목록.txt> [size] [yoff]
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import brfnt
from PIL import Image, ImageDraw, ImageFont

src, dst, ttf, chars_fn = sys.argv[1:5]
size = int(sys.argv[5]) if len(sys.argv) > 5 else 20
yoff = int(sys.argv[6]) if len(sys.argv) > 6 else 0

f = brfnt.load(src)
need = sorted(set(open(chars_fn, encoding='utf8').read()) - set('\r\n'))
FORCE = set('!！')  # 원본 글리프가 기울어져 '/'처럼 보이는 글자는 새로 그림
need = sorted(set(need) | (FORCE & {chr(c) for c in f.cmap}))
JP = re.compile('[぀-ヿ一-鿿㐀-䶿]')

# 원본 글리프 이미지 추출
sx, sy = f.cellW + 1, f.cellH + 1
per = f.cols * f.rows
sheets = [brfnt.dec_sheet(f, s) for s in f.sheets]


def get_glyph(idx):
    s, r = divmod(idx, per)
    y, x = divmod(r, f.cols)
    return sheets[s].crop((x * sx, y * sy, x * sx + f.cellW, y * sy + f.cellH))


glyphs = []  # (code, img, width tuple)
for c, g in sorted(f.cmap.items()):
    ch = chr(c)
    if (JP.match(ch) and ch not in need) or ch in FORCE:
        continue
    glyphs.append((c, get_glyph(g), f.widths.get(g, (f.defLeft, f.defGlyphW, f.defCharW))))
have = {c for c, _, _ in glyphs}

font = ImageFont.truetype(ttf, size)
asc, desc = font.getmetrics()
for ch in need:
    c = ord(ch)
    if c in have or c < 0x20:
        continue
    im = Image.new('L', (f.cellW, f.cellH), 0)
    d = ImageDraw.Draw(im)
    # 베이스라인 맞춤: 글꼴 ascent 를 원본 baseline 에 정렬
    y = f.baseline - asc + yoff
    bbox = font.getbbox(ch)
    adv = font.getlength(ch)
    if '가' <= ch <= '힣' or 'ㄱ' <= ch <= 'ㆎ':
        x = max(0, (f.cellW - (bbox[2] - bbox[0])) // 2 - bbox[0])
        d.text((x, y), ch, 255, font=font)
        cw = min(f.cellW, max(int(round(adv)), bbox[2] - bbox[0] + 1))
        # 셀 안에서 잉크 범위로 left/width 계산
        bb = im.getbbox() or (0, 0, 1, 1)
        left = bb[0]
        im2 = Image.new('L', im.size, 0); im2.paste(im.crop((left, 0, f.cellW, f.cellH)), (0, 0)); im = im2
        gw = bb[2] - bb[0]
        glyphs.append((c, im, (1, gw, gw + 2)))
    else:
        x = -min(0, bbox[0])
        d.text((x, y), ch, 255, font=font)
        bb = im.getbbox()
        if bb is None:  # 공백류
            glyphs.append((c, im, (0, 0, max(1, int(round(adv))))))
        else:
            im2 = Image.new('L', im.size, 0); im2.paste(im.crop((bb[0], 0, f.cellW, f.cellH)), (0, 0))
            gw = bb[2] - bb[0]
            glyphs.append((c, im2, (max(0, bb[0] - x), gw, max(gw + 1, int(round(adv))))))
    have.add(c)

# 한글용으로 반각 공백 폭 축소
glyphs = [(c, im, (0, 0, 7) if c == 32 else w) for c, im, w in glyphs]
# 시트 재구성
n = len(glyphs)
nsheet = (n + per - 1) // per
new_sheets = []
for s in range(nsheet):
    sh = Image.new('L', (f.sheetW, f.sheetH), 0)
    for k in range(per):
        i = s * per + k
        if i >= n: break
        y, x = divmod(k, f.cols)
        sh.paste(glyphs[i][1], (x * sx, y * sy))
    new_sheets.append(brfnt.enc_sheet(f, sh))
f.sheets = new_sheets
f.wlist = [g[2] for g in glyphs]
f.cmap = {g[0]: i for i, g in enumerate(glyphs)}
# alter char (기본 대체 글자) 는 '?' 또는 0
f.finf[2:4] = (f.cmap.get(ord('？'), f.cmap.get(ord('?'), 0))).to_bytes(2, 'big')
open(dst, 'wb').write(brfnt.save(f, dst))
print(os.path.basename(dst), 'glyphs', n, 'sheets', nsheet, 'size', os.path.getsize(dst))
