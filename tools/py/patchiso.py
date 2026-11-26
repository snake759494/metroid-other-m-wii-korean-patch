"""복호화 이미지(dec.iso)에 patch/files 의 파일을 원래 자리에 쓰고, 바뀐 2MB 그룹만 해시 재계산.
python patchiso.py dec.iso
"""
import sys, os, glob, struct
sys.path.insert(0, os.path.dirname(__file__))
import inject as I

img = sys.argv[1]
with open(img, 'r+b') as f:
    po = I.data_partition(f)
    p = I.Part(f, po)
    boot = p.read(0, 0x440)
    fst_off, fst_size = [struct.unpack('>I', boot[a:a + 4])[0] << 2 for a in (0x424, 0x428)]
    fst = bytearray(p.read(fst_off, fst_size))
    paths = I.fst_entries(fst)
    groups = set()
    GB = 64 * I.DS

    def touch(o, n):
        for g in range(o // GB, (o + n - 1) // GB + 1): groups.add(g)
    for fn in sorted(glob.glob(os.path.join(I.PATCH, '**', '*'), recursive=True)):
        if not os.path.isfile(fn): continue
        rel = os.path.relpath(fn, I.PATCH).replace(os.sep, '/')
        i = paths[rel]
        o, s = struct.unpack('>II', fst[i * 12 + 4:i * 12 + 12]); o <<= 2
        d = open(fn, 'rb').read()
        assert len(d) <= s, rel
        # 남는 꼬리는 0으로 채워 이전 데이터 제거
        p.write(o, d + bytes(s - len(d)))
        fst[i * 12 + 8:i * 12 + 12] = struct.pack('>I', len(d))
        touch(o, s)
        print('write', rel, len(d), '/', s)
    dol = os.path.join(os.path.dirname(I.PATCH), 'sys', 'main.dol')
    if os.path.exists(dol):
        doff = struct.unpack('>I', boot[0x420:0x424])[0] << 2
        dd = open(dol, 'rb').read()
        assert p.read(doff, 4) == dd[:4]
        p.write(doff, dd); touch(doff, len(dd)); print('write main.dol', len(dd))
    p.write(fst_off, bytes(fst)); touch(fst_off, fst_size)
print('groups', sorted(groups))
I.rehash(img, sorted(groups))
