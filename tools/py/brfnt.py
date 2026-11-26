"""RFNT(brfnt) 읽기/쓰기."""
import struct


def be16(d, o): return struct.unpack_from('>H', d, o)[0]
def be32(d, o): return struct.unpack_from('>I', d, o)[0]


class Font:
    pass


def load(path):
    d = open(path, 'rb').read()
    f = Font()
    f.raw = d
    finf = 0x10
    assert d[finf:finf + 4] == b'FINF'
    f.finf = bytearray(d[finf + 8:finf + 0x20])
    f.fontType, f.lineFeed = d[finf + 8], d[finf + 9]
    f.alter = be16(d, finf + 10)
    f.defLeft, f.defGlyphW, f.defCharW, f.encoding = struct.unpack_from('>bBBB', d, finf + 12)
    pT, pW, pM = struct.unpack_from('>III', d, finf + 16)
    f.height, f.width, f.ascent = d[finf + 28], d[finf + 29], d[finf + 30]
    t = pT - 8
    (f.cellW, f.cellH, f.baseline, f.maxCharW, f.sheetSize, f.numSheets, f.fmt,
     f.cols, f.rows, f.sheetW, f.sheetH, sdo) = struct.unpack_from('>BBBBIHHHHHHI', d, t + 8)
    f.sheets = [d[sdo + i * f.sheetSize: sdo + (i + 1) * f.sheetSize] for i in range(f.numSheets)]
    # widths
    f.widths = {}
    o = pW - 8
    while o:
        s, e, nxt = struct.unpack_from('>HHI', d, o + 8)
        for i in range(s, e + 1):
            f.widths[i] = struct.unpack_from('>bBB', d, o + 16 + (i - s) * 3)
        o = nxt - 8 if nxt else 0
    # cmap
    f.cmap = {}
    o = pM - 8
    while o:
        b, e, m, _, nxt = struct.unpack_from('>HHHHI', d, o + 8)
        p = o + 20
        if m == 0:
            base = be16(d, p)
            for c in range(b, e + 1): f.cmap[c] = base + c - b
        elif m == 1:
            for c in range(b, e + 1):
                g = be16(d, p + (c - b) * 2)
                if g != 0xFFFF: f.cmap[c] = g
        else:
            n = be16(d, p)
            for k in range(n):
                c, g = struct.unpack_from('>HH', d, p + 2 + k * 4)
                f.cmap[c] = g
        o = nxt - 8 if nxt else 0
    return f


def save(f, path):
    """f.sheets, f.widths(list of tuples by glyph idx), f.cmap(dict) 로 새로 쓴다."""
    out = bytearray(b'RFNT\xfe\xff\x01\x04\0\0\0\0\0\x10\0\0')
    nsec = 0
    # FINF
    finf_off = len(out)
    out += b'FINF' + struct.pack('>I', 0x20) + bytes(0x18)
    nsec += 1
    # TGLP (sheet data aligned 0x20... use 0x80 alignment like Nintendo)
    tglp_off = len(out)
    hdr = 0x20
    sd = (tglp_off + hdr + 0x7F) & ~0x7F
    tsize = sd - tglp_off + f.sheetSize * len(f.sheets)
    out += b'TGLP' + struct.pack('>I', tsize)
    out += struct.pack('>BBBBIHHHHHHI', f.cellW, f.cellH, f.baseline, f.maxCharW, f.sheetSize,
                       len(f.sheets), f.fmt, f.cols, f.rows, f.sheetW, f.sheetH, sd)
    out += bytes(sd - len(out))
    for s in f.sheets:
        assert len(s) == f.sheetSize
        out += s
    nsec += 1
    # CWDH
    cw_off = len(out)
    n = len(f.wlist)
    body = struct.pack('>HHI', 0, n - 1, 0) + b''.join(struct.pack('>bBB', *w) for w in f.wlist)
    body += bytes((-(len(body) + 8)) % 4)
    out += b'CWDH' + struct.pack('>I', 8 + len(body)) + body
    nsec += 1
    # CMAP: scan method, one block
    cm_off = len(out)
    items = sorted(f.cmap.items())
    blk = struct.pack('>HHHHI', 0, 0xFFFF, 2, 0, 0) + struct.pack('>H', len(items))
    blk += b''.join(struct.pack('>HH', c, g) for c, g in items)
    blk += bytes((-(len(blk) + 8)) % 4)
    out += b'CMAP' + struct.pack('>I', 8 + len(blk)) + blk
    nsec += 1
    struct.pack_into('>bBBB', f.finf, 4, f.defLeft, f.defGlyphW, f.defCharW, f.encoding)
    struct.pack_into('>III', f.finf, 8, tglp_off + 8, cw_off + 8, cm_off + 8)
    out[finf_off + 8:finf_off + 0x20] = f.finf
    struct.pack_into('>I', out, 8, len(out))
    struct.pack_into('>H', out, 14, nsec)
    return bytes(out)


# I4 / IA4 디코드·인코드 (8x8 블록)
def dec_sheet(f, s):
    from PIL import Image
    W, H = f.sheetW, f.sheetH
    img = Image.new('L', (W, H))
    px = img.load()
    if f.fmt == 0:  # I4
        i = 0
        for by in range(0, H, 8):
            for bx in range(0, W, 8):
                for y in range(8):
                    for x in range(0, 8, 2):
                        b = s[i]; i += 1
                        px[bx + x, by + y] = (b >> 4) * 17
                        px[bx + x + 1, by + y] = (b & 15) * 17
    elif f.fmt == 1:  # I8
        i = 0
        for by in range(0, H, 4):
            for bx in range(0, W, 8):
                for y in range(4):
                    for x in range(8):
                        px[bx + x, by + y] = s[i]; i += 1
    elif f.fmt == 2:  # IA4 -> use alpha
        i = 0
        for by in range(0, H, 4):
            for bx in range(0, W, 8):
                for y in range(4):
                    for x in range(8):
                        px[bx + x, by + y] = (s[i] >> 4) * 17; i += 1
    elif f.fmt == 3:  # IA8 alpha
        i = 0
        for by in range(0, H, 4):
            for bx in range(0, W, 4):
                for y in range(4):
                    for x in range(4):
                        px[bx + x, by + y] = s[i]; i += 2
    else:
        raise ValueError(f.fmt)
    return img


def enc_sheet(f, img):
    """img: 'L' 이미지 (알파/밝기). 원본 포맷에 맞게 인코딩."""
    W, H = f.sheetW, f.sheetH
    px = img.load()
    out = bytearray()
    if f.fmt == 0:
        for by in range(0, H, 8):
            for bx in range(0, W, 8):
                for y in range(8):
                    for x in range(0, 8, 2):
                        a = px[bx + x, by + y] // 17; b = px[bx + x + 1, by + y] // 17
                        out.append(a << 4 | b)
    elif f.fmt == 2:
        for by in range(0, H, 4):
            for bx in range(0, W, 8):
                for y in range(4):
                    for x in range(8):
                        a = px[bx + x, by + y] // 17
                        out.append(a << 4 | 0xF)
    elif f.fmt == 3:
        for by in range(0, H, 4):
            for bx in range(0, W, 4):
                for y in range(4):
                    for x in range(4):
                        out += bytes((px[bx + x, by + y], 0xFF))
    else:
        raise ValueError(f.fmt)
    return bytes(out)
