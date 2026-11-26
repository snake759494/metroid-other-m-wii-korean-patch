"""일본어 UI 이미지(TPL)를 한글로 교체해 patch/files/<번호> 아카이브를 만든다."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import u8, tpl
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NUM = os.path.join(R, 'work', 'num', 'files')
OUT = os.path.join(R, 'work', 'patch', 'files')
FR = os.path.join(R, 'NanumSquareNeo-bRg.ttf')
FB = os.path.join(R, 'NanumSquareNeo-cBd.ttf')
FH = os.path.join(R, 'NanumSquareNeo-dEb.ttf')

ITEMS = {
    'diffusion_beam': '디퓨전 빔', 'grapple_beam': '그래플링 빔', 'gravity_suit': '그래비티 기능',
    'ice_beam': '아이스 빔', 'morph_ball': '모프 볼', 'normal_beam': '노멀 빔', 'normal_bomb': '노멀 봄',
    'normal_missile': '노멀 미사일', 'paralyzer': '패럴라이저', 'plasma_beam': '플라즈마 빔',
    'power_bomb': '파워 봄', 'power_suit': '파워드 슈트', 'screw_attack': '스크루 어택',
    'seeker_missile': '시커 미사일', 'shinespark': '샤인 스파크', 'space_jump': '스페이스 점프',
    'speed_booster': '스피드 부스터', 'super_missile': '슈퍼 미사일', 'varia_suit': '배리어 기능',
    'wave_beam': '웨이브 빔',
}


GAL = os.path.join(R, 'Galmuri11-Bold.ttf')
GAL7 = os.path.join(R, 'Galmuri7.ttf')


def fit_font(path, text, size, maxw):
    """글자가 아주 작아지면(13px 미만) 갈무리체 비트맵 크기로 전환."""
    while True:
        if size < 13:
            for p, s in ((GAL, 12), (GAL7, 8)):
                f = ImageFont.truetype(p, s)
                if f.getlength(text) <= maxw: return f
            return f
        f = ImageFont.truetype(path, size)
        if f.getlength(text) <= maxw: return f
        size -= 1
    return f


def plain(w, h, text, size, align='left', x0=2, font=FR):
    im = Image.new('L', (w, h), 0)
    f = fit_font(font, text, size, w - x0 - 2)
    d = ImageDraw.Draw(im)
    tw = f.getlength(text)
    bb = f.getbbox(text)
    y = (h - (bb[3] + bb[1])) / 2
    x = x0 if align == 'left' else (w - tw) / 2
    d.text((x, y), text, 255, font=f)
    return im.convert('RGBA')


def glow_text(orig, text, size, x0):
    """원본에서 ② 아이콘 부분을 남기고 나머지 글자를 다시 그린다 (발광 효과 포함)."""
    w, h = orig.size
    # 원본 발광색: 가장 채도 높은 픽셀
    px = orig.convert('RGB')
    col = max(px.getdata(), key=lambda c: (max(c) - min(c), sum(c)))
    out = orig.copy()
    ImageDraw.Draw(out).rectangle((x0, 0, w, h), fill=(0, 0, 0, 255))
    f = fit_font(FR, text, size, w - x0 - 6)
    m = Image.new('L', (w, h), 0)
    bb = f.getbbox(text)
    ImageDraw.Draw(m).text((x0 + 1, (h - (bb[3] + bb[1])) / 2), text, 255, font=f)
    g = m.filter(ImageFilter.GaussianBlur(2.2)).point(lambda v: min(255, v * 2))
    lay = Image.new('RGBA', (w, h), (0, 0, 0, 255))
    lay.paste(Image.new('RGBA', (w, h), col + (255,)), (0, 0), g)
    lay.paste(Image.new('RGBA', (w, h), (235, 250, 245, 255)), (0, 0), m)
    reg = lay.crop((x0, 0, w, h))
    out.paste(reg, (x0, 0))
    return out


def first_ink_gap(im):
    """② 원 아이콘 오른쪽 끝(첫 번째 빈 세로줄) 찾기."""
    g = im.convert('L')
    w, h = g.size
    cols = [max(g.getpixel((x, y)) for y in range(h)) for x in range(w)]
    i = 0
    while i < w and cols[i] < 40: i += 1
    while i < w and cols[i] >= 40: i += 1
    return i + 2


def patch_archive(num, fn_map):
    d = open(os.path.join(NUM, num), 'rb').read()
    fs = u8.files(d)
    rep = {}
    for p, func in fn_map.items():
        o, s, _ = fs[p]
        b = bytearray(d[o:o + s])
        t = tpl.tpl_images(b)[0]
        orig = tpl.decode(b, t).convert('RGBA')
        img = func(orig, t)
        rep[p] = tpl.encode_into(bytes(b), t, img)
    nd = u8.replace(d, rep)
    assert len(nd) <= len(d), (num, len(nd), len(d))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, num), 'wb').write(nd)
    print('archive', num, len(rep), len(d), '->', len(nd))
    return rep


UI = {  # 영어 장식 글자 → 한글 (파일 이름 기준, 일본판 아카이브 공통)
    'back': '뒤로', 'select': '선택', 'game_select': '게임 선택', 'cancel': '취소', 'copy': '복사',
    'delete': '삭제', 'hard': '하드', 'hard_mode': '하드 모드', 'no': '아니요', 'normal': '노멀',
    'normal_mode': '노멀 모드', 'ok': '확인', 'slot_1': '슬롯 1', 'slot_2': '슬롯 2', 'slot_3': '슬롯 3',
    'start_game': '게임 시작', 'yes': '예', 'data_corrupted': '데이터 손상', 'no_data': '데이터 없음',
    'bioweapon_research_center': '생체 병기 연구소', 'main_sector': '메인 섹터', 'new_game': '새 게임',
    'sector_0': '섹터 제로', 'sector_1': '섹터 1', 'sector_2': '섹터 2', 'sector_3': '섹터 3',
    'theater_mode': '시어터 모드', 'all_chapters': '전체 재생', 'pause': '일시정지', 'play': '재생',
    'skip': '스킵', 'gallery_mode': '갤러리 모드', 'move': '이동', 'zoom': '확대', 'art': '원화',
    'continue': '컨티뉴?', 'game_over': '게임 오버', 'now_loading': '로딩 중', 'now_saving': '저장 중',
    'missiles_empty': '미사일\n없음', 'data_file': '데이터 파일', 'name': '이름',
    'item_collection': '아이템 수집률', 'character': '등장인물', 'sector_select': '섹터 선택',
    'status': '상태', 'story': '줄거리', 'next': '다음', 'start': '시작', 'chapter': '챕터',
    'item_collection_00': '아이템 수집률은', 'item_collection_01': '다음과 같습니다',
    # 상태 화면
    'accel_charge': '액셀 차지', 'beam': '빔', 'beam_s': '빔', 'bomb': '봄', 'bomb_s': '봄',
    'diffusion_shot': '디퓨전', 'energy_parts': '에너지 파츠', 'grapple': '그래플링', 'gravity': '그래비티',
    'ice': '아이스', 'misc': '기타', 'missile': '미사일', 'missile_s': '미사일', 'morph_ball': '모프 볼',
    'paralyzer': '패럴라이저', 'plasma': '플라즈마', 'power': '파워', 'screw_attack': '스크루 어택',
    'seeker': '시커', 'shinespark': '샤인 스파크', 'space_jump': '스페이스 점프',
    'speed_booster': '스피드 부스터', 'suit': '슈트', 'suit_s': '슈트', 'super': '슈퍼', 'varia': '배리어',
    'wave': '웨이브', 'weapon': '무기',
    # 획득 화면 이름
    'name_accel_charge': '액셀 차지', 'name_adam': '아담', 'name_anthony': '앤서니',
    'name_energy_parts': '에너지 파츠', 'name_energy_tank': '에너지 탱크',
    'name_e_recovery_tank': 'E-리커버리 탱크', 'name_grappling_beam': '그래플링 빔', 'name_james': '제임스',
    'name_kg': 'K.G.', 'name_lab_worker': '연구원', 'name_lyle': '라일', 'name_maurice': '모리스',
    'name_mb': 'MB', 'name_missile_tank': '미사일 탱크', 'name_normal_bomb': '노멀 봄',
    'name_normal_missile': '노멀 미사일', 'name_power_bomb': '파워 봄', 'name_speed_booster': '스피드 부스터',
    'name_super_missile': '슈퍼 미사일', 'name_unknown': '상세 불명',
    # 옵션
    'jp_english': '영어', 'jp_japanese': '일본어', 'jp_voice': '음성', 'japanese': '한국어', 'english': '영어',
    'jp_language': '언어', 'jp_back': '뒤로', 'jp_start': '시작', 'jp_off': '끔', 'jp_on': '켬', 'jp_subtitle': '자막',
}
UI_ARCH = [3384, 3392, 3400, 3408, 3424, 3433, 3441, 3458, 3466, 3475, 3483, 3499, 3507, 3515, 3523,
           3531, 3539, 3547, 3555, 3563, 3571, 3579, 3595, 3603, 3611, 3619, 3627, 3635, 3643, 3683,
           3175, 3177, 3178, 3179]
GLOW = {3499: (60, 140, 255), 3507: (40, 200, 140), 3515: (40, 200, 140), 3643: (40, 200, 140),
        3683: (40, 200, 140), 3579: (110, 110, 110)}


def lum(c): return (c[0] * 3 + c[1] * 6 + c[2]) // 10


def relabel(orig, text, glow=None):
    """원본 글자를 지우고 같은 위치·높이·기울기·색으로 한글을 다시 그린다."""
    import math
    w, h = orig.size
    px = orig.load()
    L = [[lum(px[x, y]) * px[x, y][3] // 255 for x in range(w)] for y in range(h)]
    mx = max(max(r) for r in L)
    th = mx * 0.55
    cols = {}
    for x in range(w):
        c = [y for y in range(h) if L[y][x] > th]
        if c: cols[x] = (c[0], c[-1])
    if not cols: return orig
    xs = sorted(cols)
    x0, x1 = xs[0], xs[-1] + 1
    y0 = min(v[0] for v in cols.values()); y1 = max(v[1] for v in cols.values()) + 1
    lines = text.split(chr(10))
    ext = sorted(v[1] - v[0] + 1 for v in cols.values())
    gh = ext[int(len(ext) * 0.9)] if len(lines) == 1 else (y1 - y0) / len(lines) * 0.75
    # 기울기 (열 중심선 회귀)
    n = len(xs); mxx = sum(xs) / n; my = sum(sum(cols[x]) / 2 for x in xs) / n
    vx = sum((x - mxx) ** 2 for x in xs) or 1
    slope = sum((x - mxx) * (sum(cols[x]) / 2 - my) for x in xs) / vx
    ang = math.degrees(math.atan(slope)) if abs(slope) > 0.04 else 0
    fg = max((px[x, y] for y in range(y0, y1) for x in range(x0, x1)), key=lambda c: lum(c) * c[3])
    ring = []
    for x in range(max(0, x0 - 3), min(w, x1 + 3)):
        for y in (max(0, y0 - 3), min(h - 1, y1 + 2)): ring.append(px[x, y])
    for y in range(y0, y1):
        for x in (max(0, x0 - 3), min(w - 1, x1 + 2)): ring.append(px[x, y])
    ring.sort(key=lum); bg = ring[len(ring) // 4]
    clear = bg[3] < 128
    if glow and not clear and lum(bg) < 40: bg = (0, 0, 0, 255)
    if clear:
        out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    elif glow:
        out = Image.new('RGBA', (w, h), bg)
    else:
        out = orig.copy()
        ImageDraw.Draw(out).rectangle((max(0, x0 - 2), max(0, y0 - 2), min(w - 1, x1 + 1), min(h - 1, y1 + 1)), fill=bg)
    outline = clear and not glow
    size = max(8, int(gh * 1.2))
    avail = (x1 - x0) / math.cos(math.radians(ang)) if ang else w - 4
    avail = max(8, min(avail + 6, w - 4) - (4 if outline else 0))
    f = fit_font(FH, max(lines, key=len), size, avail)
    for ln in lines:
        if f.getlength(ln) > avail: f = fit_font(FH, ln, f.size, avail)
    gal = 'Galmuri' in f.path
    # 큰 캔버스에 수평으로 그린 뒤 회전해 중앙에 붙인다
    S = max(w, h) * 2
    m = Image.new('L', (S, S), 0); dm = ImageDraw.Draw(m)
    if gal: dm.fontmode = '1'
    lh = gh * (1.35 if len(lines) > 1 else 1)
    for i, ln in enumerate(lines):
        bb = f.getbbox(ln); tw = f.getlength(ln)
        cy = S / 2 + (i - (len(lines) - 1) / 2) * lh
        dm.text((S / 2 - tw / 2, cy - (bb[1] + bb[3]) / 2), ln, 255, font=f)
    stroke = None
    if outline:
        stroke = Image.new('L', (S, S), 0); ds = ImageDraw.Draw(stroke)
        if gal: ds.fontmode = '1'
        for i, ln in enumerate(lines):
            bb = f.getbbox(ln); tw = f.getlength(ln)
            cy = S / 2 + (i - (len(lines) - 1) / 2) * lh
            ds.text((S / 2 - tw / 2, cy - (bb[1] + bb[3]) / 2), ln, 255, font=f, stroke_width=1 if f.size < 16 else 2, stroke_fill=255)
    def place(img):
        if ang: img = img.rotate(-ang, Image.BICUBIC)
        cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
        return img.crop((int(S / 2 - cx), int(S / 2 - cy), int(S / 2 - cx) + w, int(S / 2 - cy) + h))
    m = place(m)
    if stroke is not None:
        stroke = place(stroke)
        sh = stroke.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: min(160, v))
        out.paste(Image.new('RGBA', (w, h), (0, 0, 0, 255)), (0, 0), sh)
        out.paste(Image.new('RGBA', (w, h), (0, 0, 0, 255)), (0, 0), stroke)
    if glow:
        g = m.filter(ImageFilter.GaussianBlur(2)).point(lambda v: min(255, v * (3 if clear else 4)))
        out.paste(Image.new('RGBA', (w, h), glow + (255,)), (0, 0), g)
    out.paste(Image.new('RGBA', (w, h), fg[:3] + (255,)), (0, 0), m)
    return out


def main():
    plan = {}
    def add(num, path, func): plan.setdefault(num, {})[path] = func
    # 0) 영어 UI 글자
    for num in UI_ARCH:
        d = open(os.path.join(NUM, str(num)), 'rb').read()
        for p in u8.files(d):
            k = p.rsplit('/', 1)[-1][:-4]
            skip = (num == 3563 and k.startswith('name_')) or (num == 3579 and not k.startswith('name_')) or (num == 3531 and k == 'select')
            if p.endswith('.tpl') and k in UI and not skip:
                add(num, p, (lambda v, g: lambda o, t: relabel(o, v, g))(UI[k], GLOW.get(num)))
    # 1) 아이템 이름 (상태 화면)
    for k, v in ITEMS.items():
        add('3563', 'status/timg/name_%s.tpl' % k, (lambda v: lambda o, t: plain(t['w'], t['h'], v, 22))(v))
    # 2) 옵션 머리말 (첫 실행 옵션 / 세이브 / 시어터 / 갤러리 화면)
    opt = lambda o, t: plain(t['w'], t['h'], '옵션', 24, 'center')
    add('3175', 'option/timg/jp_options.tpl', opt)
    add('3384', 'save/timg/options.tpl', opt)
    add('3441', 'theater/timg/options.tpl', opt)
    # 3) ②를 눌러 주세요
    pp = lambda sz: lambda o, t: glow_text(o, '버튼을 누르세요', sz, first_ink_gap(o))
    add('3491', 'title_01/timg/please_press_2.tpl', pp(25))
    add('3675', 'please_press_2/timg/please_press_2.tpl', pp(21))
    prev = {}
    merged = {}
    for k, v in plan.items(): merged.setdefault(str(k), {}).update(v)
    for num, m in sorted(merged.items()):
        prev.update({num + ':' + p: b for p, b in patch_archive(num, m).items()})
    # 미리보기
    ims = []
    for p, b in prev.items():
        ims.append(tpl.decode(b, tpl.tpl_images(b)[0]).convert('RGBA'))
    W = 900; x = y = rh = 0; pos = []
    for i in ims:
        if x + i.width > W: x = 0; y += rh + 3; rh = 0
        pos.append((x, y, i)); x += i.width + 3; rh = max(rh, i.height)
    c = Image.new('RGBA', (W, y + rh), (255, 0, 255, 255))
    for x, y, i in pos: c.alpha_composite(i.crop((0, 0, min(i.width, W), i.height)), (x, y))
    c.save(os.path.join(R, 'work', 'pv_img.png'))


if __name__ == '__main__':
    main()
