"""message_all.dat 일본어 섹션(0)을 한국어로 교체하고 폰트를 생성한다."""
import os, sys, struct, re, subprocess
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(R, 'work')
O = os.path.join(W, 'orig', 'files')
P = os.path.join(W, 'patch', 'files')
os.makedirs(os.path.join(P, 'message'), exist_ok=True)
os.makedirs(os.path.join(P, 'font'), exist_ok=True)

T = {}
for fn in ('ko_a.txt', 'ko_b.txt'):
    for l in open(os.path.join(W, 'text', fn), encoding='utf8'):
        l = l.rstrip('\n')
        if l:
            i, t = l.split('|', 1); T[int(i)] = t

d = open(os.path.join(O, 'message', 'message_all.dat'), 'rb').read()
offs = list(struct.unpack('>8I', d[0x30:0x50])); sz = list(struct.unpack('>8I', d[0x50:0x70]))
L = d[offs[0]:offs[0] + sz[0]].decode('utf8').split('\r\n')
sysc, bodyc = set(), set()
for i, t in T.items():
    a = L[i]
    m = re.match(r'(\\(?:#FONT_SYSTEM)?)(.*)(\\)$', a)
    pre = m.group(1)
    L[i] = pre + t + '\\'
    plain = re.sub(r'#[A-Z_]+', '', t.replace('#COLOR_GREENWii', 'Wii')).replace('^', '')
    (sysc if 'FONT_SYSTEM' in pre else bodyc).update(plain)
# --- 실행 파일 내 시스템 메시지 (같은 자리, 길이 이하) ---
BIN = {
    ('sys', 'main.dol'): [
        (0x2138e8, 'METROID Other M 디스크를 넣어 주세요.'),
        (0x213a38, '디스크를 읽을 수 없습니다.\n자세한 내용은 Wii 본체 사용설명서를\n읽어 주세요.'),
        (0x213d90, '디스크를 확인하고 있습니다.'),
    ],
    ('files', 'rel/Release/game.rel'): [
        (0x66d9d0, '\rWii 본체 저장 메모리의 빈 용량이 부족합니다.\nWii 메뉴의 데이터 관리 화면에서 데이터를\nSD 카드로 옮기거나 데이터를 지워서\n빈 블록을 1블록 확보해 주세요.'),
        (0x66e0ac, '\rWii 본체 저장 메모리의 빈 파일 수가 부족합니다.\nWii 메뉴의 데이터 관리 화면에서 데이터를\nSD 카드로 옮기거나 데이터를 지워 주세요.'),
        (0x66e6a8, '\rWii 메뉴 데이터 관리 화면'),
    ],
}
for (kind, rel), lst in BIN.items():
    b = bytearray(open(os.path.join(W, 'orig', kind, rel), 'rb').read())
    for off, txt in lst:
        n = b.index(b'\0', off) - off
        e = txt.encode('utf8')
        assert len(e) <= n, (rel, hex(off), len(e), n)
        b[off:off + n] = e + bytes(n - len(e))
        sysc.update(txt); bodyc.update(txt)
    dst = os.path.join(W, 'patch', kind, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(b)
    print('bin', rel)
sysc -= set('\r\n'); bodyc -= set('\r\n')
sec = '\r\n'.join(L).encode('utf8')
secs = [sec] + [d[o:o + s] for o, s in zip(offs[1:], sz[1:])]
out = bytearray(d[:0x80])
no, ns = [], []
for s in secs:
    no.append(len(out)); ns.append(len(s))
    out += s
    out += bytes((-len(out)) % 0x20)
struct.pack_into('>8I', out, 0x30, *no); struct.pack_into('>8I', out, 0x50, *ns)
struct.pack_into('>I', out, 0x10, len(out))
open(os.path.join(P, 'message', 'message_all.dat'), 'wb').write(out)
print('message', len(d), '->', len(out), 'hdr0x10', hex(struct.unpack('>I', d[0x10:0x14])[0]))

allc = ''.join(sorted(sysc | bodyc))
open(os.path.join(W, 'chars.txt'), 'w', encoding='utf8').write(allc)
open(os.path.join(W, 'chars_sys.txt'), 'w', encoding='utf8').write(''.join(sorted(sysc)))
print('sys chars', len(sysc))
print('chars', len(allc), 'hangul', sum('가' <= c <= '힣' for c in allc))
py = os.path.join(R, 'tools', 'py', 'mkfont.py')
for name, ttf, size, cf in (('japanese_font', 'NanumSquareNeo-bRg.ttf', 20, 'chars.txt'), ('japanese_system_font', 'NanumSquareNeo-cBd.ttf', 20, 'chars_sys.txt')):
    subprocess.run([sys.executable, py, os.path.join(O, 'font', name + '.brfnt'), os.path.join(P, 'font', name + '.brfnt'),
                    os.path.join(R, ttf), os.path.join(W, cf), str(size)], check=True)
