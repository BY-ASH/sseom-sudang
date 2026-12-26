"""docs/story/ep01.md ~ ep04.md 대본과 art/img 그림으로 index.html 을 만든다. (Pillow 필요)"""
import base64, io, json, re, pathlib, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = pathlib.Path(__file__).resolve().parent.parent
img_dir = root / 'art/img'

# ---------- 대본 ----------
md = (root / 'docs/story/ep01.md').read_text(encoding='utf-8')
story, quote = [], []
SCENE_BG = ['cg-busstop', 'bg-office', 'bg-store', 'bg-meeting', 'bg-pantry', 'bg-desk']
scene = 0

def flush():
    if not quote:
        return
    lines = [q for q in quote if q]
    quote.clear()
    m = re.fullmatch(r'\*\*(99일 전|1화 끝)\*\*', lines[0])
    if m:
        story.append({'k': 'cap', 'text': m[1]})
        return
    m = re.match(r'^\*\*(백일|박 팀장)\*\*\s*(.*)$', lines[0])
    if m:
        who, lines[0] = m[1], m[2]
    else:
        who = '문자' if lines[0].startswith('[') else '백일'
    story.append({'k': 'msg', 'who': who, 'text': '\n'.join(l for l in lines if l)})

def when_ep1(tag):
    value = tag.split(': ', 1)[-1].strip('"').rstrip('.')
    for i in range(len(story) - 1, -1, -1):
        if story[i]['k'] == 'choice':
            for n, option in enumerate(story[i]['options']):
                if option.strip('"').rstrip('.') == value:
                    return [i, n]
    raise SystemExit(f'조건에 맞는 선택지가 없음: {tag}')

for raw in md[md.index('## 장면'):].splitlines():
    line = raw.strip()
    if m := re.match(r'^`\[(.+?)\]`\s*(.+)$', line):  # 고른 답에 따라 나오는 줄
        flush()
        cond, body = when_ep1(m[1]), m[2]
        if body.startswith('>'):
            quote.append(body[1:].strip())
            flush()
        elif s := re.match(r'^\*\*(나\(속마음\)|나|박 팀장)\*\*\s*(.+)$', body):
            story.append({'k': 'say', 'who': s[1], 'text': s[2]})
        else:
            story.append({'k': 'narr', 'text': body[1:-1]})
        story[-1]['when'] = cond
        continue
    if line.startswith('>'):
        quote.append(line[1:].strip())
        continue
    flush()
    if not line or line == '---':
        continue
    if line.startswith('## '):
        story.append({'k': 'scene', 'bg': SCENE_BG[scene]})
        scene += 1
    elif re.fullmatch(r'\*\*선택 \w\*\*', line):
        story.append({'k': 'choice', 'options': []})
    elif line.startswith('- '):
        story[-1]['options'].append(line[2:])
    elif m := re.match(r'^\*\*(나\(속마음\)|나|박 팀장|선배|직원들|\?\?\?)\*\*\s*(.+)$', line):
        story.append({'k': 'say', 'who': m[1], 'text': m[2]})
    elif line.startswith('(') and line.endswith(')'):
        story.append({'k': 'narr', 'text': line[1:-1]})
    else:
        raise SystemExit(f'해석하지 못한 줄: {line}')
flush()
assert all(len(s['options']) == 3 for s in story if s['k'] == 'choice')

# ---------- 연출 ----------
def find(text):
    hit = [s for s in story if text in s.get('text', '')]
    assert hit, f'대본에 없는 연출 위치: {text}'
    return hit[0]

# 박 팀장 표정: 대사 일부 -> 표정
for text, face in {
    '바빠요?': 'smile', '간단한 거예요': 'smile', '돌려 말하지': 'serious', '전환도 당연히': 'shy',
    '써 본 커플이': 'serious', '100일 동안 연애': 'smile', '월 수당': 'smile', '연애 좋아하는구나': 'smile',
    '아무튼 훌륭해요': 'smile', '구해 와야죠': 'serious', '사내에서. 1층': 'smile',
}.items():
    find(text)['face'] = face
find('화면이 꺼진다')['fx'] = 'black'
find('버스 불빛이 다가온다')['fx'] = 'bus'
find('로딩 막대')['fx'] = 'loading'
find('이별 확률 97%')['fx'] = 'alarm'
find('마지막 남은 전등')['bg'] = 'bg-office-night'
find('그때, 불 꺼진')['bg'] = 'cg-office-shadow'

# ---------- 2화 ----------
# 조건 줄(`[..]`)은 앞선 선택지의 (줄 번호, 선택 번호)로 바꿔 둔다.
NAMES = ['지수', '하린', '윤아']

# 4화: 데이트 장면 셋을 두 번(첫 번째·두 번째 약속) 펼치고, 고른 사람 것만 보이게 표시를 단다
def expand_ep4(text):
    parts = re.split(r'(?m)^(?=## 장면)', text[text.index('## 장면'):])
    head = {p.split('\n')[0].split('.')[0].replace('## 장면 ', ''): p for p in parts}
    def block(name, n):
        lines = []
        for l in head[f'2-{name}'].replace('\n---', '').split('\n'):
            if l.startswith('`[첫 번째 데이트]`'):
                if n == 2:
                    continue
                l = l.replace('`[첫 번째 데이트]` ', '')
            lines.append(l)
        return f'@block {n} {name}\n' + '\n'.join(lines) + '\n@end\n'
    options = '\n'.join('- ' + n for n in NAMES)
    return ''.join([head['1'],
                    *[block(n, 1) for n in NAMES],
                    head['3'].split('**선택')[0] + '**선택: 두 번째 만남**\n' + options + '\n\n',
                    *[block(n, 2) for n in NAMES],
                    head['3-2'], head['4'], head['5'], head['6'], head['7']])

def parse_ep(ep, title, backgrounds, faces):
    text = (root / f'docs/story/ep0{ep}.md').read_text(encoding='utf-8')
    if ep == 4:
        text = expand_ep4(text)
    meets, block, look = [], None, None  # 만남 선택 줄 번호, 지금 펼치는 데이트 장면
    bgs = iter(backgrounds)
    base = len(story)
    out, header = [{'k': 'cap', 'text': title}], ''
    doc, doc_tag = [], None  # 3화부터: 이어지는 '>' 줄은 문서·알림 한 장으로 묶는다
    def flush_doc():
        nonlocal doc, doc_tag
        if not doc:
            return
        lines, doc = doc, []
        if lines[0] == f'**{ep}화 끝**':
            out.append({'k': 'cap', 'text': f'{ep}화 끝'})
            return
        if lines[0] == '**백일**':
            who, lines = '백일', lines[1:]
        elif lines[0].startswith('**박 팀장**'):
            who, lines[0] = '박 팀장', lines[0][len('**박 팀장**'):].strip()
        elif lines[0].startswith('지난 연애는'):
            who = '백일'
        elif lines[0].startswith('*['):
            who = '알림'
        elif lines[0].startswith('**작성자') or '확률은' in lines[0]:
            who = '기획안'
        elif lines[0].startswith('**D-'):
            who = '알림'
        elif lines[0].startswith('**참여자'):
            who = '체험 동의서'
        elif lines[0].startswith('**100일째'):
            who = '백일'
        elif lines[0] == '아직은요.' or lines[0].startswith('안심하세요'):
            who = '백일'
        else:
            who = '쪽지'
        # 한 줄 기울임표(*)는 지운다. 굵게(**)는 화면에서 처리한다
        body = '\n'.join(re.sub(r'(?<!\*)\*(?!\*)', '', l) for l in lines)
        out.append({'k': 'msg', 'who': who, 'text': body, **({'when': doc_tag} if doc_tag else {})})
    heroines = {'지수': 'jisu', '하린': 'harin', '윤아': 'yuna', '한지수': 'jisu', '소라': 'sora', '클레어': 'claire'}

    def when(tag):
        if tag.startswith('1화 선택'):
            return when_ep1(tag)
        if m := re.fullmatch(r'1위 (\S+)', tag):
            return {'top': m[1], 'c': meets}
        if m := re.fullmatch(r'(\S+?)[을를] 안 만남', tag):
            return {'skip': NAMES.index(m[1]), 'c': meets}
        value = tag.split(': ', 1)[-1].strip('"').rstrip('.')
        for i in range(len(out) - 1, -1, -1):
            if out[i]['k'] == 'choice':
                for n, option in enumerate(out[i]['options']):
                    if option.strip('"').rstrip('.') == value:
                        return [base + i, n]
        raise SystemExit(f'조건에 맞는 선택지가 없음: {tag}')

    pending = None  # '>' 묶음 바로 윗줄에 혼자 적은 조건
    for raw in (text if ep == 4 else text[text.index('## 장면'):]).splitlines():
        line = raw.strip()
        if ep >= 3 and line.startswith('>'):
            doc_tag, doc_start = pending or block, True
            doc.append(line[1:].strip())
            continue
        flush_doc()
        pending = None
        if not line or line == '---':
            continue
        if m := re.fullmatch(r'@block (\d) (\S+)', line):
            n = int(m[1])
            block = [meets[n - 1], NAMES.index(m[2])]
            look = {'지수': 'jisu', '하린': 'harin', '윤아': 'yuna'}[m[2]] + '-date'
            continue
        if line == '@end':
            block, look = None, None
            continue
        if m := re.fullmatch(r'`\[(.+?)\]`', line):
            pending = when(m[1])
            continue
        if m := re.fullmatch(r'\(그림: `(.+?)`\)', line):
            out.append({'k': 'art', 'name': m[1]})
            continue
        tag = None
        if m := re.match(r'^`\[(.+?)\]`\s*(.+)$', line):
            tag, line = when(m[1]), m[2]
        if line.startswith('>'):
            body = line[1:].strip()
            if body == '**2화 끝**':
                out.append({'k': 'cap', 'text': '2화 끝'})
            elif body == '**팀 단체방**':
                header = ' · 팀 단체방'
            elif m := re.match(r'^\*\*(박 팀장|하린|윤아|한지수)\*\*\s*(.+)$', body):
                out.append({'k': 'msg', 'who': m[1] + header, 'text': m[2]})
                header = ''
                if tag:
                    out[-1]['when'] = tag
            else:
                raise SystemExit(f'해석하지 못한 문자: {line}')
            continue
        if line.startswith('## '):
            item = {'k': 'scene', 'bg': next(bgs)}
        elif m := re.match(r'^\*\*선택([^*]*)\*\*', line):
            item = {'k': 'choice', 'options': []}
            if '누구를' in m[1] or '두 번째 만남' in m[1]:
                item['meet'] = True
                if meets:
                    item['not'] = meets[0]  # 첫 번째로 만난 사람은 뺀다
                meets.append(base + len(out))
            if '편의점' in m[1]:
                item['act'] = True  # 말이 아니라 행동을 고르는 선택
            if who := re.search(r'\((지수|하린|윤아)\)', m[1]):
                item.update(who=who[1], pts=[])
        elif line.startswith('- '):
            option = line[2:]
            if m := re.search(r'\s*\(\+(\d+)\)$', option):
                out[-1]['pts'].append(int(m[1]))
                option = option[:m.start()]
            out[-1]['options'].append(option)
            continue
        elif m := re.match(r'^\*\*(나\(속마음\)|나|지수|하린|윤아|소라|박 팀장|클레어)\*\*\s*(.+)$', line):
            item = {'k': 'say', 'who': m[1], 'text': m[2]}
        elif line.startswith('(') and line.endswith(')'):
            item = {'k': 'narr', 'text': line[1:-1]}
        else:
            raise SystemExit(f'해석하지 못한 줄: {line}')
        if tag or block:
            item['when'] = tag or block
        if look and item['k'] != 'scene':
            item['look'] = look
        out.append(item)
    flush_doc()

    for s in out:
        if s['k'] == 'choice':
            assert len(s['options']) == (2 if s.get('act') else 3), s
            assert 'pts' not in s or sorted(s['pts']) == [1, 3, 5], s

    # 서 있는 인물: 말하는 사람, 아래 표에 있는 줄에서는 정한 표정
    for key in faces:
        assert any(key in s.get('text', '') for s in out), f'대본에 없는 연출 위치: {key}'
    sprite, claire = None, 'claire-work'
    for n, s in enumerate(out):
        s['ep'] = ep
        if s['k'] == 'art':  # 바로 앞 줄(장면 전환)과 같은 빈 줄로 둔다
            sprite = s['name']
            if sprite.startswith('claire'):
                claire = sprite
            s.update(k='scene', bg=next(x['bg'] for x in reversed(out[:n]) if x['k'] == 'scene'), sp=None)
            continue
        if s['k'] == 'scene':
            sprite = None
        elif s.get('look'):
            sprite = s.pop('look')
        elif s['k'] == 'say':
            if s['who'] in heroines:
                name = heroines[s['who']]
                if not (sprite or '').startswith(name):
                    sprite = claire if name == 'claire' else name + '-normal'
            elif s['who'] == '박 팀장' and not (sprite or '').startswith('boss'):
                sprite = 'boss-smile'
        for key, face in faces.items():
            if key in s.get('text', ''):
                sprite = face
        s['sp'] = None if s['k'] in ('msg', 'cap') else sprite
    return out

FACES2 = {
    '불 꺼진 사무실': 'jisu-normal', '모니터 뒤로 숨긴다': 'jisu-surprised', '언제부터 보고': 'jisu-shy',
    '앉든가요': 'jisu-normal', '지수의 손이 멈춘다': 'jisu-surprised', '근거가 없어서': 'jisu-shy',
    '가방을 들고 나간다': None,
    '너 어제도': 'harin-smile', '수당 30만 원!': 'harin-smile', '나도 좀 급한데': 'harin-surprised',
    '오, 합격': 'harin-smile', '달력이 스친다': 'harin-normal', '월급날.': 'harin-sad',
    '어서 오세요': 'yuna-smile', '앱 광고를': 'yuna-normal', '두툼한 봉투': 'yuna-surprised',
    '오늘은 유자차로 드릴게요': 'yuna-smile', '없어질지도': 'yuna-tired',
    '하린이 따라 들어온다': 'harin-smile', '1분만요': 'jisu-normal', '시키지 않은 쿠키': 'yuna-smile',
    '연애에서 제일 싫은 거': 'harin-smile', '쿠키 접시를': 'yuna-tired', '괜찮은 척도': 'yuna-tired',
    '그거야 쉽지': 'harin-normal', '웃음이 멈춘다': 'harin-sad', '말하고 가면': 'harin-sad',
    '어려운 걸': 'yuna-normal', '왜 이래 다들': 'harin-surprised', '식은 커피를': 'jisu-normal', '명찰에는': 'sora-normal', '참치마요 말고': 'sora-smile',
    '안 묻는다는 말': 'harin-smile', '웃는 건 내가 책임질게': 'harin-smile', '팀장님한테는 내가': 'harin-normal',
    '사진 잘 나왔네': 'harin-smile', '창가 자리의 의자를': 'yuna-smile', '자주요?': 'yuna-smile', '컵 홀더에': 'yuna-smile',
}

FACES3 = {
    '화면: 「': None, '저는 빼 주세요': 'jisu-angry', '평가는 밖에서도': 'jisu-normal', '지수가 입을 다문다': 'jisu-sad',
    '셋 다요?': 'harin-surprised', '이분이 세 사람이랑요': 'yuna-surprised', '종이 네 장': None,
    '그 줄을 두 번': 'jisu-normal', '아무도 일어나지': 'boss-smile', '어느 쪽을 골라도': None,
    '팀장이 나가고': None, '조건 하나씩': 'harin-smile', '새끼손가락': 'harin-smile', '그거 깔끔하네': 'harin-sad',
    '잡기 전에 거둔다': 'harin-sad', '윤아가 손을 든다': 'yuna-normal', '하나 더 사 둘게요': 'yuna-smile',
    '지수는 마지막까지': 'jisu-normal', '회사에서는 티 내지': 'jisu-normal', '빤히 보지': 'jisu-shy',
    '삼 초': 'jisu-shy', '두근거리는 것도': 'jisu-shy', '먼지 쌓인': None, '전화를 받고': 'harin-normal',
    '언제 왔어': 'harin-surprised', '그거야, 그거': 'harin-smile', '영업 종료': None, '세 분의 체험이': None,
}

FACES4 = {
    '드디어 앱이 돌아가요': 'boss-smile', '해외 본사에서': 'boss-smile', '클레어가 내 책상': 'claire-jacket',
    '하린이 과자 봉지': 'harin-sad', '지수가 텀블러를': 'jisu-angry', '하린의 메시지다': 'harin-normal',
    '윤아가 생긋': 'yuna-smile', '내 잔에는 하트': 'yuna-smile',
    '퇴근길, 유리문': 'jisu-normal', '불 하나만 켠 가게에서': 'yuna-normal', '버스에서 내렸는데': None,
    '소라가 건넨': 'sora-normal', '답장을 치다가': 'sora-normal',
    '첫 데이트 상대를': None, '다음 상대를 골라': None,
}

story += parse_ep(2, '2화 「세 사람」',
                  ['bg-office-night', 'bg-store-night', 'bg-pantry', 'bg-cafe', 'bg-cafe', 'bg-office-night'], FACES2)
story += parse_ep(3, '3화 「셋 다요?」',
                  ['bg-meeting-d97', 'bg-corridor', 'bg-archive', 'bg-rooftop', 'bg-cafe-night', 'bg-room'], FACES3)
DATES = ['bg-bunsik', 'bg-arcade', 'bg-cafe-night']
story += parse_ep(4, '4화 「첫 데이트」',
                  ['bg-office', *DATES, 'bg-office-night', *DATES,
                   'bg-office-day-tall', 'bg-night-street', 'bg-rainy-street-tall', 'bg-store-night', 'bg-store-night'], FACES4)

# ---------- 5~11화 ----------
sys.path.insert(0, str(root / 'tools'))
from later import Later
meta = Later(root, story).build()

# ---------- 고른 답에 따라 바뀌는 배경 ----------
for text, bg in {'창가로 가서 창문을': 'bg-office-private-night-tall', '앉든가요': 'bg-office-night',
                 '팔을 잡아끌고 복도로': 'bg-corridor', '오, 합격': 'bg-pantry',
                 '해가 제일 잘 드는 자리': 'bg-cafe-day-tall',
                 '1층 카페까지 내려왔다': 'bg-cafe-day-tall', '불 하나만 켠 가게에서': 'bg-cafe-night',
                 }.items():
    find(text)['bg'] = bg
EXTRA_BG = ['bg-office-private-night-tall', 'bg-corridor', 'bg-cafe-day-tall',
            'bg-archive', 'bg-rooftop', 'bg-cafe-night', 'bg-room',
            'bg-bunsik', 'bg-arcade', 'bg-night-street', 'bg-rainy-street-tall', 'bg-office-day-tall']

# ---------- 감정 표시 (인물 머리 옆에 뜨는 아이콘) ----------
ICONS = ['exclaim', 'question', 'hearts', 'sweat', 'sparkle', 'anger', 'gloom', 'note']  # 시트의 왼쪽 위부터
for ep, marks in {
    1: {'돌려 말하지': 'exclaim', '연애 좋아하는구나': 'sparkle'},
    2: {'언제부터 보고': 'exclaim', '월급날.': 'sweat', '웃음이 멈춘다': 'gloom'},
    3: {'언제 왔어': 'exclaim', '세 명 왔네요': 'question'},
}.items():
    for text, icon in marks.items():
        hit = [s for s in story if s.get('ep', 1) == ep and s['k'] in ('say', 'narr') and text in s.get('text', '')]
        assert hit, f'대본에 없는 아이콘 위치: {text}'
        assert icon in ICONS
        hit[0]['emo'] = icon

# ---------- 히로인 그림 ----------
# 기본은 근무복 그림. art/img/jisu-work-smile.png 처럼 표정 그림을 넣으면 그 줄부터 자동으로 쓴다.
def heroine_art(key):
    if key.startswith(('boss', 'npc')):
        return key
    name, face = key.split('-', 1)
    if face not in ('normal', 'smile', 'shy', 'sad', 'angry', 'surprised', 'flutter', 'tired'):
        return key
    if name == 'claire' and face != 'normal' or face == 'date':
        return key
    face = {'tired': 'sad', 'flutter': 'shy'}.get(face, face)  # 근무복 그림에 없는 표정은 가까운 것으로
    return f'{name}-work-{face}' if (img_dir / f'{name}-work-{face}.png').exists() else f'{name}-work'

for s in story:
    if s.get('sp'):
        s['sp'] = heroine_art(s['sp'])

# 조연: 옆자리 선배 (다른 조연 그림 npc-*.png 는 3화 이후에 쓴다)
for text in ('펜을 떨어뜨린다', '차 할부'):
    find(text)['sp'] = 'npc-senior'

# ---------- 그림 ----------
def uri(im, quality):
    buf = io.BytesIO()
    im.save(buf, 'WEBP', quality=quality, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()

def load(name, height):
    im = Image.open(img_dir / f'{name}.png').convert('RGBA')
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)

def meeting(days):  # 회의실 화면에 남은 날짜를 적는다
    im = load('bg-meeting', 1200).convert('RGB')
    d = ImageDraw.Draw(im)
    bold = 'C:/Windows/Fonts/malgunbd.ttf'
    d.text((im.width / 2, 400), "커플 앱 '백일'", font=ImageFont.truetype(bold, 40), fill='#f5f3ee', anchor='mm')
    d.text((im.width / 2, 456), f'출시 D-{days}', font=ImageFont.truetype(bold, 58), fill='#ff8a80', anchor='mm')
    return uri(im, 76)

art = {}
for name in SCENE_BG + ['bg-office-night', 'cg-office-shadow']:
    art[name] = meeting(99) if name == 'bg-meeting' else uri(load(name, 1200).convert('RGB'), 76)
art['bg-meeting-d97'] = meeting(97)
for face in ('smile', 'serious', 'shy'):
    art['boss-' + face] = uri(load('boss-' + face, 1100), 84)
art['hero'] = uri(load('hero-m', 900), 84)
for name in sorted({s['sp'] for s in story if s.get('sp')}):
    im = load(name, 1100)
    if '-work' in name:  # 흰 배경을 지우고 남은 머리카락 둘레의 흰 테두리를 깎는다
        im.putalpha(im.getchannel('A').filter(ImageFilter.MinFilter(5)))
    art[name] = uri(im, 84)
# 아이콘 시트(흰 배경, 4칸×2줄)를 잘라 바깥 흰색을 투명하게 만든다
sheet = Image.open(img_dir / 'emotion-icons.png').convert('RGB')
cw, ch = sheet.width // 4, sheet.height // 2
for n, icon in enumerate(ICONS):
    cell = sheet.crop((n % 4 * cw, n // 4 * ch, (n % 4 + 1) * cw, (n // 4 + 1) * ch))
    mark = Image.new('RGB', (cw + 2, ch + 2), 'white')
    mark.paste(cell, (1, 1))
    ImageDraw.floodfill(mark, (0, 0), (255, 0, 255), thresh=24)
    mark = mark.convert('RGBA')
    mark.putdata([(0, 0, 0, 0) if p[:3] == (255, 0, 255) else p for p in mark.get_flattened_data()])
    mark = mark.crop(mark.getbbox())
    mark.thumbnail((200, 200), Image.LANCZOS)
    art['icon-' + icon] = uri(mark, 90)
for name in EXTRA_BG:
    art[name] = uri(load(name, 1200).convert('RGB'), 80)
art['bg-cafe'] = uri(load('bg-cafe', 1200).convert('RGB'), 76)
art['bg-store-night'] = uri(load('bg-store-night', 1200).convert('RGB'), 76)

# 5화부터 새로 쓰는 배경·장면 그림
for name in sorted({s['bg'] for s in story if s.get('bg') and s['bg'] not in art}):
    art[name] = uri(load(name, 1200).convert('RGB'), 72)

# ---------- 인물 소개 화면 ----------
art['cast-trio'] = uri(Image.open(img_dir / 'cg-trio-tall.png').convert('RGB'), 86)
for name, back in (('jisu', 'bg-office-day-tall'), ('harin', 'bg-riverside-tall'), ('yuna', 'bg-cafe-day-tall')):
    art['cast-bg-' + name] = uri(Image.open(img_dir / f'{back}.png').convert('RGB'), 82)
    im = load(f'{name}-full-work', 1100)
    im.putalpha(im.getchannel('A').filter(ImageFilter.MinFilter(3)))  # 흰 테두리 깎기
    art['cast-' + name] = uri(im, 86)

# 미니 캐릭터: 끝 화면과 LOG 이름 옆 얼굴
for name in ('jisu', 'harin', 'yuna', 'sora'):
    im = Image.open(img_dir / f'mini-{name}.png').convert('RGBA')
    art['mini-' + name] = uri(im, 90)
    side = min(im.width, round(im.height * .46))  # 얼굴 둘레 정사각형
    head = im.crop(((im.width - side) // 2, 0, (im.width + side) // 2, side))
    art['face-' + name] = uri(head.resize((72, 72), Image.LANCZOS), 90)

html = (root / 'tools/template.html').read_text(encoding='utf-8')
# 예전(v4) 저장의 줄 번호를 새 줄 번호로 옮기는 표
remap = root / 'tools/remap_v4.json'
remap = json.loads(remap.read_text(encoding='utf-8')) if remap.exists() else []
for mark, value in (('/*STORY*/', story), ('/*ART*/', art), ('/*META*/', meta), ('/*REMAP*/', remap)):
    assert mark in html
    html = html.replace(mark, json.dumps(value, ensure_ascii=False).replace('<', '\\u003c'))
(root / 'index.html').write_text(html, encoding='utf-8', newline='\n')
print(len(story), '줄,', len(art), '그림,', len(html.encode()) // 1024, 'KB')
