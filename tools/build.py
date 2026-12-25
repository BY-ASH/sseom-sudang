"""docs/story/ep01.md, ep02.md 대본과 art/img 그림으로 index.html 을 만든다. (Pillow 필요)"""
import base64, io, json, re, pathlib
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
def parse_ep2():
    text = (root / 'docs/story/ep02.md').read_text(encoding='utf-8')
    bgs = iter(['bg-office-night', 'bg-store-night', 'bg-pantry', 'bg-cafe', 'bg-cafe', 'bg-office-night'])
    base = len(story)
    out, header = [{'k': 'cap', 'text': '2화 「세 사람」'}], ''
    heroines = {'지수': 'jisu', '하린': 'harin', '윤아': 'yuna', '한지수': 'jisu', '소라': 'sora'}

    def when(tag):
        value = tag.split(': ', 1)[-1].strip('"').rstrip('.')
        for i in range(len(out) - 1, -1, -1):
            if out[i]['k'] == 'choice':
                for n, option in enumerate(out[i]['options']):
                    if option.strip('"').rstrip('.') == value:
                        return [base + i, n]
        raise SystemExit(f'조건에 맞는 선택지가 없음: {tag}')

    for raw in text[text.index('## 장면'):].splitlines():
        line = raw.strip()
        if not line or line == '---':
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
        elif m := re.match(r'^\*\*(나\(속마음\)|나|지수|하린|윤아|소라)\*\*\s*(.+)$', line):
            item = {'k': 'say', 'who': m[1], 'text': m[2]}
        elif line.startswith('(') and line.endswith(')'):
            item = {'k': 'narr', 'text': line[1:-1]}
        else:
            raise SystemExit(f'해석하지 못한 줄: {line}')
        if tag:
            item['when'] = tag
        out.append(item)

    for s in out:
        if s['k'] == 'choice':
            assert len(s['options']) == (2 if s.get('act') else 3), s
            assert 'pts' not in s or sorted(s['pts']) == [1, 3, 5], s

    # 서 있는 인물: 말하는 히로인, 아래 표에 있는 줄에서는 정한 표정
    faces = {
        '불 꺼진 사무실': 'jisu-normal', '모니터 뒤로 숨긴다': 'jisu-surprised', '언제부터 보고': 'jisu-shy',
        '앉든가요': 'jisu-normal', '지수의 손이 멈춘다': 'jisu-surprised', '근거가 없어서': 'jisu-shy',
        '가방을 들고 나간다': None,
        '너 어제도': 'harin-smile', '수당 30만 원!': 'harin-smile', '나도 좀 급한데': 'harin-surprised',
        '오, 합격': 'harin-smile', '달력이 스친다': 'harin-normal', '월급날.': 'harin-sad',
        '어서 오세요': 'yuna-smile', '앱 광고를': 'yuna-normal', '두툼한 봉투': 'yuna-surprised',
        '그럼 유자차요': 'yuna-smile', '없어질지도': 'yuna-tired',
        '하린이 따라 들어온다': 'harin-smile', '1분만요': 'jisu-normal', '시키지 않은 쿠키': 'yuna-smile',
        '연애에서 제일 싫은 거': 'harin-smile', '쿠키 접시를': 'yuna-tired', '괜찮은 척도': 'yuna-tired',
        '그거야 쉽지': 'harin-normal', '웃음이 멈춘다': 'harin-sad', '말하고 가면': 'harin-sad',
        '어려운 걸': 'yuna-normal', '왜 이래 다들': 'harin-surprised', '식은 커피를': 'jisu-normal', '명찰에는': 'sora-normal', '참치마요 말고': 'sora-smile',
    }
    for key in faces:
        assert any(key in s.get('text', '') for s in out), f'대본에 없는 연출 위치: {key}'
    sprite = None
    for s in out:
        s['ep'] = 2
        if s['k'] == 'scene':
            sprite = None
        elif s['k'] == 'say':
            if s['who'] in heroines:
                name = heroines[s['who']]
                if not (sprite or '').startswith(name):
                    sprite = name + '-normal'
        for key, face in faces.items():
            if key in s.get('text', ''):
                sprite = face
        s['sp'] = None if s['k'] in ('msg', 'cap') else sprite
    return out

story += parse_ep2()

# ---------- 고른 답에 따라 바뀌는 배경 ----------
for text, bg in {'창가로 가서 창문을': 'bg-office-private-night-tall', '앉든가요': 'bg-office-night',
                 '팔을 잡아끌고 복도로': 'bg-corridor', '오, 합격': 'bg-pantry',
                 '해가 제일 잘 드는 자리': 'bg-cafe-day-tall'}.items():
    find(text)['bg'] = bg
EXTRA_BG = ['bg-office-private-night-tall', 'bg-corridor', 'bg-cafe-day-tall']

# ---------- 감정 표시 (인물 머리 옆에 뜨는 아이콘) ----------
ICONS = ['exclaim', 'question', 'hearts', 'sweat', 'sparkle', 'anger', 'gloom', 'note']  # 시트의 왼쪽 위부터
for ep, marks in {
    1: {'돌려 말하지': 'exclaim', '연애 좋아하는구나': 'sparkle'},
    2: {'언제부터 보고': 'exclaim', '월급날.': 'sweat', '웃음이 멈춘다': 'gloom'},
}.items():
    for text, icon in marks.items():
        hit = [s for s in story if s.get('ep', 1) == ep and s['k'] in ('say', 'narr') and text in s.get('text', '')]
        assert hit, f'대본에 없는 아이콘 위치: {text}'
        assert icon in ICONS
        hit[0]['emo'] = icon

# ---------- 히로인 그림 ----------
# 기본은 근무복 그림. art/img/jisu-work-smile.png 처럼 표정 그림을 넣으면 그 줄부터 자동으로 쓴다.
def heroine_art(key):
    name, face = key.split('-', 1)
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

art = {}
for name in SCENE_BG + ['bg-office-night', 'cg-office-shadow']:
    im = load(name, 1200).convert('RGB')
    if name == 'bg-meeting':
        d = ImageDraw.Draw(im)
        bold = 'C:/Windows/Fonts/malgunbd.ttf'
        d.text((im.width / 2, 400), "커플 앱 '백일'", font=ImageFont.truetype(bold, 40), fill='#f5f3ee', anchor='mm')
        d.text((im.width / 2, 456), '출시 D-99', font=ImageFont.truetype(bold, 58), fill='#ff8a80', anchor='mm')
    art[name] = uri(im, 76)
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
for mark, value in (('/*STORY*/', story), ('/*ART*/', art)):
    assert mark in html
    html = html.replace(mark, json.dumps(value, ensure_ascii=False).replace('<', '\\u003c'))
(root / 'index.html').write_text(html, encoding='utf-8', newline='\n')
print(len(story), '줄,', len(art), '그림,', len(html.encode()) // 1024, 'KB')
