"""docs/story/ep01.md 대본과 art/img 그림으로 index.html 을 만든다. (Pillow 필요)"""
import base64, io, json, re, pathlib
from PIL import Image, ImageDraw, ImageFont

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

for raw in md[md.index('## 장면'):].splitlines():
    line = raw.strip()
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
    elif m := re.match(r'^\*\*(나\(속마음\)|나|박 팀장|직원들|\?\?\?)\*\*\s*(.+)$', line):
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

html = (root / 'tools/template.html').read_text(encoding='utf-8')
for mark, value in (('/*STORY*/', story), ('/*ART*/', art)):
    assert mark in html
    html = html.replace(mark, json.dumps(value, ensure_ascii=False).replace('<', '\\u003c'))
(root / 'index.html').write_text(html, encoding='utf-8', newline='\n')
print(len(story), '줄,', len(art), '그림,', len(html.encode()) // 1024, 'KB')
