"""U8 아카이브 파싱/재작성 (파일 크기 변경 가능)."""
import struct


def parse(d):
    assert d[:4] == b'\x55\xaa\x38\x2d'
    root, hsz, dat = struct.unpack('>III', d[4:16])
    n = struct.unpack('>I', d[root + 8:root + 12])[0]
    st = root + n * 12
    nodes = []
    for i in range(n):
        t, no, a, b = struct.unpack('>BxHII', bytes([d[root + i * 12]]) + b'\0' + d[root + i * 12 + 2:root + i * 12 + 12]) if False else (
            d[root + i * 12], int.from_bytes(d[root + i * 12 + 1:root + i * 12 + 4], 'big'),
            *struct.unpack('>II', d[root + i * 12 + 4:root + i * 12 + 12]))
        e = d.index(b'\0', st + no)
        nodes.append([t, d[st + no:e].decode('latin1'), a, b])
    # 경로 계산
    paths = [''] * n
    stack = [(0, n)]
    for i in range(1, n):
        while stack and i >= stack[-1][1]: stack.pop()
        par = '/'.join(paths[j] for j in [])
        t, nm, a, b = nodes[i]
        prefix = paths[stack[-1][0]] if stack and stack[-1][0] else ''
        paths[i] = (prefix + '/' if prefix else '') + nm
        if t == 1: stack.append((i, b))
    return nodes, paths


def files(d):
    nodes, paths = parse(d)
    return {paths[i]: (nd[2], nd[3], i) for i, nd in enumerate(nodes) if nd[0] == 0}


def replace(d, rep):
    """rep: {path: bytes}. 데이터 영역을 다시 배치."""
    d = bytearray(d)
    nodes, paths = parse(d)
    root, hsz, dat = struct.unpack('>III', d[4:16])
    order = sorted([i for i, nd in enumerate(nodes) if nd[0] == 0], key=lambda i: nodes[i][2])
    out = bytearray(d[:dat])
    for i in order:
        o, s = nodes[i][2], nodes[i][3]
        blob = rep.get(paths[i], bytes(d[o:o + s]))
        out += bytes((-len(out)) % 0x20)
        struct.pack_into('>II', out, root + i * 12 + 4, len(out), len(blob))
        out += blob
    out += bytes((-len(out)) % 0x20)
    return bytes(out)
