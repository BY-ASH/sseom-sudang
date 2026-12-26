"""5~11화와 특별화·공통 엔딩. build.py 가 1~4화 뒤에 이어 붙인다.
조건은 {'x': 식} 으로 적고 template.html 의 ev() 가 읽는다."""
import re

NAMES = ['지수', '하린', '윤아']
EN = {'지수': 'jisu', '한지수': 'jisu', '하린': 'harin', '윤아': 'yuna', '소라': 'sora', '클레어': 'claire'}
NPC = {'박 팀장': 'boss-smile', '회사 임원': 'npc-director', '임원': 'npc-director', '이모님': 'npc-bunsik',
       '분식집 이모님': 'npc-bunsik', '점장': 'npc-manager', '편의점 점장': 'npc-manager', '옆자리 선배': 'npc-senior',
       '카페 건물주': 'npc-landlord', '건물주': 'npc-landlord', '원두 가게 사장': 'npc-roaster'}
SAYERS = sorted([*EN, *NPC, '나(속마음)', '나', '???', '동료'], key=len, reverse=True)
SAY = re.compile(r'^\*\*(' + '|'.join(map(re.escape, SAYERS)) + r')\*\*\s*(.*)$')

def P(i, n): return ['p', i, n]
def ANY(*a): return ['any', *a]
def ALL(*a):
    a = [x for x in a if x]
    return a[0] if len(a) == 1 else ['all', *a] if a else None
def NOT(a): return ['not', a]
def TOP(n): return ['top', n]
def SC(n, v): return ['sc', n, v]
def clean(t): return t.strip().strip('"').rstrip('.').strip()

class Later:
    def __init__(self, root, story):
        self.root, self.story = root, story
        self.meet = {4: [i for i, s in enumerate(story) if s.get('meet')], 5: [], 7: []}
        self.people = {i: NAMES for i in self.meet[4]}
        self.talk = [i for i, s in enumerate(story) if s['k'] == 'choice' and s['options'][0] == '말을 건다']
        self.named = {}   # 선택 이름 -> 줄 번호
        self.fine = []
        for i, s in enumerate(story):  # 3화 팀장 질문, 4화 커피
            if s['k'] == 'choice' and s.get('ep') == 3 and '괜찮' in s['options'][0]:
                s['fine'] = [0, 1, 2]
            if s['k'] == 'choice' and s.get('ep') == 4 and '괜찮' in s['options'][0]:
                s['fine'] = [0, 1]

    # ---------- 조건 ----------
    def met(self, ep, name):
        return ANY(*[P(c, self.people[c].index(name)) for c in self.meet[ep]])
    def dates(self, name):
        return [self.met(e, name) for e in (4, 5, 7)]
    def find_pick(self, value, start=0, end=None):
        v = clean(value)
        for i in range((end or len(self.story)) - 1, start - 1, -1):
            s = self.story[i]
            if s['k'] == 'choice':
                for n, o in enumerate(s['options']):
                    if clean(o) == v:
                        return P(i, n)
        raise SystemExit(f'선택지를 찾지 못함: {value}')

    def cond(self, tag, f):
        who, route = f.get('who'), f.get('route')
        if m := re.fullmatch(r'(?:1화|2화) 선택 \w: (.+)', tag):
            return self.find_pick(m[1], 0, f['start'])
        if m := re.fullmatch(r'선택 (\S+?): (.+)', tag):
            name = m[1]
            if (name, f['id']) in self.named:
                i = self.named[name, f['id']]
                opts = [clean(o) for o in self.story[i]['options']]
                return P(i, opts.index(clean(m[2])))
            return self.find_pick(m[2], f['start'])
        if tag in ('말을 건다', '지수와 모래 위에 일정 짜기', '하린과 파도 앞에서 버티기', '윤아와 도시락 나르기'):
            return self.find_pick(tag, f['start'])
        if tag in ('+10', '0', '−10', '좋음', '보통', '아쉬움'):
            return P(f['q'], {'+10': 0, '0': 1, '−10': 2, '좋음': 0, '보통': 1, '아쉬움': 2}[tag])
        if m := re.fullmatch(r'에필로그(?: · (\S+))?', tag):
            if not m[1]:
                return None
            a, b = self.end_ab(route)
            return {'공개': a, '장거리': a, '둘만': b, '같은 도시': b}.get(m[1], NOT(ANY(a, b)))
        if ' · ' in tag:
            return ALL(*[self.cond(t, f) for t in tag.split(' · ')])
        if tag == '얼버무림':
            return P(self.shrug, 1)
        if tag == '9화가 아쉬움이 아니고 고백 선택':
            return ALL(NOT(P(f['q9'], 2)), ANY(P(f['q10'], 0), P(f['q10'], 1)))
        if tag == '그 밖의 경우':
            return None
        if tag == '9화 좋음·보통 + 단골':
            return ALL(NOT(P(f['q9'], 2)), P(f['q10'], 2))
        if tag == '9화 아쉬움 + 고백':
            return ALL(P(f['q9'], 2), ANY(P(f['q10'], 0), P(f['q10'], 1)))
        if tag == '9화 아쉬움 + 단골':
            return ALL(P(f['q9'], 2), P(f['q10'], 2))
        if ' + ' in tag:
            return ALL(*[self.cond(t, f) for t in tag.split(' + ')])
        pick10 = {'공개': 0, '장거리': 0, '둘만': 1, '같은 도시': 1}
        if tag in pick10:
            return P(f['q10'], pick10[tag])
        if tag in ('동료 선택', '단골 선택'):
            return P(f['q10'], 2)
        if tag in ('동료 엔딩', '단골 엔딩'):
            a, b = self.end_ab(route)
            return NOT(ANY(a, b))
        if m := re.fullmatch(r'소라 설렘 (\d+) 이상', tag):
            return SC('소라', int(m[1]))
        if m := re.fullmatch(r'설렘 70 (이상|미만)', tag):
            c = ['at', 'T', SC(who, 70)]
            return c if m[1] == '이상' else NOT(c)
        if m := re.fullmatch(r'1위 (\S+)', tag):
            return TOP(m[1])
        if m := re.fullmatch(r'(\d+) 이상', tag):
            return ['anytop', int(m[1])]
        if m := re.fullmatch(r'셋 다 (\d+) 미만', tag):
            return NOT(ANY(*[SC(n, int(m[1])) for n in NAMES]))
        if m := re.fullmatch(r'소라에게 말 건 횟수 (\d)번 이상', tag):
            return ['talk', int(m[1])]
        if tag == '소라에게 말 건 적 있음':
            return ['talk', 1]
        if m := re.fullmatch(r'괜찮아요 (\d)번 (이상|이하)', tag):
            return ['fine', 5] if m[2] == '이상' else NOT(['fine', 5])
        if tag.startswith('수당 반납'):
            back = P(self.named['수당', route], 1)
            return NOT(back) if '안 함' in tag else back
        if m := re.fullmatch(r'(\d)화에서 (\S+?)[와과] 데이트함', tag):
            return self.met(int(m[1]), m[2])
        if m := re.fullmatch(r'(\d)화에서 만나지 않음', tag):
            return NOT(self.met(int(m[1]), who))
        if m := re.fullmatch(r'6화에서 지수 옆( 아님|이 아님)?', tag):
            c = P(self.seat, 0)
            return NOT(c) if m[1] else c
        if m := re.fullmatch(r'(\S+) 옆(이 아님)?', tag):
            c = P(self.seat, NAMES.index(m[1]))
            return NOT(c) if m[2] else c
        if tag == '윤아 끝자리':
            return P(self.seat, 2)
        if m := re.fullmatch(r'(\S+?)와 걷지 않음|(\S+?)과 걷지 않음', tag):
            return NOT(P(self.walk, NAMES.index(m[1] or m[2])))
        if m := re.fullmatch(r'(\S+?)[을를] (안 )?만남', tag):
            c = self.met(f['ep'], m[1])
            return NOT(c) if m[2] else c
        if m := re.fullmatch(r'(\S+?)[와과] 데이트함', tag):
            return ANY(*self.dates(m[1]))
        if m := re.fullmatch(r'(\S+?)를 만난 적 없음', tag):
            return NOT(ANY(*self.dates(m[1])))
        if m := re.fullmatch(r'윤아와 데이트 (\d)번 (이상|이하)', tag):
            c = ['cnt', 2, *self.dates('윤아')]
            return c if m[2] == '이상' else NOT(c)
        mats = self.dates('윤아')
        if m := re.fullmatch(r'재료: (.+)', tag):
            return mats[['가게 사진', '새 메뉴', '단골 명단'].index(m[1])]
        if tag in ('가게 사진', '새 메뉴', '단골 명단'):
            return mats[['가게 사진', '새 메뉴', '단골 명단'].index(tag)]
        if tag in ('재료 2개 이상', '가게를 지킴'):
            return ['cnt', 2, *mats]
        if tag in ('재료 1개 이하', '작게 옮김'):
            return NOT(['cnt', 2, *mats])
        if tag == '공개 연애':
            return P(f['q10'], 0)
        if tag == '둘만의 1일':
            return P(f['q10'], 1)
        if tag == '10화에서 이름으로 그려 달라고 함':
            return P(f['q10'], 1)
        raise SystemExit(f"알 수 없는 조건: {tag} ({f['id']})")

    def end_ab(self, route):
        q = self.q10[route]
        if route == 'sora':
            lover = ALL(NOT(P(self.q9['sora'], 2)), ANY(P(q, 0), P(q, 1)))
            return ALL(lover, P(q, 0)), ALL(lover, P(q, 1))
        name = {'jisu': '지수', 'harin': '하린', 'yuna': '윤아'}[route]
        high = ['at', 'T', SC(name, 70)]
        return ALL(high, P(q, 0)), ALL(high, P(q, 1))

    # ---------- 한 파일 ----------
    def parse(self, text, f):
        story, out_bg = self.story, f['bg']
        f['start'] = len(story)
        base, sec, block, heroine, tagblock = f.get('base'), None, None, f.get('who'), None
        doc, doc_cond = [], None
        pending_art = []
        claire = 'claire-jacket'
        sprite, outfit, quiet = None, f.get('outfit'), False

        def emit(item, extra=None, raw_hint=None):
            nonlocal sprite
            c = ALL(base, extra)
            if c:
                item['when'] = {'x': c}
            item['ep'] = f['ep']
            if quiet:
                item['quiet'] = True
            if item['k'] in ('msg', 'cap'):
                item['sp'] = None
            else:
                item['sp'] = sprite
            while pending_art:
                name = pending_art.pop(0)
                if name.startswith(('bg-', 'cg-')):
                    item['bg'] = name
                    if name.startswith('cg-'):
                        sprite = item['sp'] = None
                        item['cg'] = True
            story.append(item)

        def flush():
            nonlocal doc, doc_cond
            if not doc:
                return
            lines, doc = doc, []
            head = lines[0]
            if re.fullmatch(r'\*\*(.*끝)\*\*', head):
                emit({'k': 'cap', 'text': head.strip('*')}, doc_cond)
                return
            if head == '**백일**':
                who, lines = '백일', lines[1:]
            elif m := re.match(r'^\*\*(박 팀장|한지수|하린|윤아|클레어|지수)\*\*\s*(.*)$', head):
                who, lines[0] = m[1], m[2]
            elif head.startswith(('[입금', '*[', '*D-')):
                who = '알림'
            else:
                who = '백일'
            body = '\n'.join(re.sub(r'(?<!\*)\*(?!\*)', '', l) for l in lines)
            emit({'k': 'msg', 'who': who, 'text': body}, doc_cond)

        def set_sprite(item_who, body, hint):
            nonlocal sprite
            name = None
            if item_who in EN:
                name = EN[item_who]
            elif item_who in NPC:
                sprite = NPC[item_who]
                return
            elif item_who is None:  # 지문: 먼저 나오는 인물, 없으면 그 갈래의 히로인
                found = sorted((body.find(n), n) for n in ('지수', '하린', '윤아', '소라', '클레어') if n in body)
                if found:
                    name = EN[found[0][1]]
                elif hint and sprite and sprite.split('-')[0] in EN.values() and not sprite.startswith(EN[hint]):
                    name = EN[hint]
            elif item_who == '???':
                sprite = None
                return
            if not name:
                return
            if name == 'claire':
                sprite = claire
                return
            if outfit and name in outfit:
                sprite = outfit[name]
                return
            face = 'normal'
            for f_name, words in (('sad', '운다|울[었면 ]|눈물|코를|갈라진|훌쩍'), ('shy', '빨개|귀가|속삭|입을 맞'),
                                  ('surprised', '놀라|멈춘다|굳'), ('smile', '웃')):
                if re.search(words, body):
                    face = f_name
                    break
            sprite = f'{name}-{face}'

        for raw in text.replace('\r\n', '\n').split('\n'):
            line = raw.strip()
            if f.get('begin') is None:
                if not line.startswith('## 장면'):
                    continue
                f['begin'] = True
            if line.startswith('## 분기'):
                break
            if line.startswith('>') and not line[1:].strip().startswith('`['):
                body = line[1:].strip()
                if body.startswith(('출시', '끝', '**끝')) or re.fullmatch(r'\*\*.*끝\*\*', body):
                    if body.startswith('출시'):
                        flush()
                        tagblock = None
                        story_c = ALL(sec)
                        doc_cond = story_c
                        doc.append(body)
                        flush()
                        continue
                    flush()
                    sec = tagblock = None
                    doc_cond = None
                    doc.append(body)
                    flush()
                    continue
                if doc and body.startswith('**') and not body.startswith('**D') and not doc[0].startswith('**백일'):
                    flush()
                if not doc:
                    doc_cond = ALL(sec, tagblock) if doc_cond is None else doc_cond
                    doc_cond = doc_cond if doc_cond else block
                doc.append(body)
                continue
            flush()
            doc_cond = None
            if not line or line == '---':
                continue
            if line.startswith('## '):
                head = line[3:]
                sec = tagblock = block = None
                heroine, quiet = f.get('who'), False
                if head.startswith('엔딩'):
                    a, b = self.end_ab(f['route'])
                    sec = {'A': ANY(a, b) if f['route'] == 'sora' else a, 'B': NOT(ANY(a, b)) if f['route'] == 'sora' else b,
                           'C': NOT(ANY(a, b))}[head.split()[1].rstrip('.')]
                    continue
                num = re.match(r'장면 ([\d\-가-힣]+)', head)[1]
                for key, c in f.get('blocks', {}).items():
                    if num == key:
                        block, heroine = c
                if '소매 끝' in head or '가방 끈' in head or '문 앞 (며칠' in head or '내러 가는' in head:
                    quiet = True
                sprite, pending_art[:] = None, []
                emit({'k': 'scene', 'bg': out_bg(head)}, block)
                continue
            tag = None
            if line == '`[공통]`':
                tagblock = None
                continue
            if m := re.fullmatch(r'`\[(.+?)\]`', line):
                tagblock = self.cond(m[1], f)
                if m[1] in ('장거리', '같은 도시'):
                    tagblock = self.cond(m[1], f)
                continue
            if line.startswith('>'):  # "> `[조건]` **이름** 말"
                line = line[1:].strip()
                m = re.match(r'^`\[(.+?)\]`\s*\*\*(.+?)\*\*\s*(.+)$', line)
                emit({'k': 'msg', 'who': m[2], 'text': m[3]}, ALL(sec, block, self.cond(m[1], f)))
                continue
            hint = None
            if m := re.match(r'^`\[(.+?)\]`\s*(.+)$', line):
                t, line = m[1], m[2]
                if t == '갈림길':
                    continue
                if t.startswith(('첫 번째 ', '두 번째 ')):
                    order, name = t.rsplit(' ', 1)
                    if order == '첫 번째':
                        if name != f['first']:
                            continue
                        tag = None
                    elif name != f['second']:
                        continue
                    else:
                        tag = self.met(7, name)
                    hint = name
                else:
                    tag = self.cond(t, f)
                    if h := re.search(r'지수|하린|윤아', t):
                        hint = h[0]
                    if t.startswith('에필로그'):
                        tag = ALL(tag) or ['true']
                        sec = None
                tagged = True
            else:
                tagged = False
            extra = ALL(sec, block, tag if tagged else tagblock)
            if line.startswith('>'):
                body = line[1:].strip()
                if m := re.match(r'^\*\*(박 팀장|한지수|하린|윤아|클레어)\*\*\s*(.+)$', body):
                    emit({'k': 'msg', 'who': m[1], 'text': m[2]}, extra)
                else:
                    doc_cond = extra
                    doc.append(body)
                continue
            # 그림 지정
            if arts := re.findall(r'\(그림:[^)]*\)', line):
                for name in re.findall(r'`([\w\-]+)`', ' '.join(arts)):
                    if name.startswith(('bg-', 'cg-')):
                        pending_art.append(name)
                    else:
                        sprite = name
                        if name.startswith('claire'):
                            claire = name
                line = re.sub(r'\s*\(그림:[^)]*\)', '', line).strip()
                if not line:
                    continue
            if m := re.match(r'^\*\*선택([^*]*)\*\*(.*)$', line):
                label = m[1].strip(' :')
                item = {'k': 'choice', 'options': []}
                who = re.match(r'\w \((지수|하린|윤아|소라)', label)
                if who:
                    item.update(who=who[1], pts=[])
                if label == '' and f.get('qkind') == 9:
                    if f['route'] != 'sora':
                        item.update(who=f['who'], pts=[])
                emit(item, extra)
                i = len(story) - 1
                if label == '' and f.get('qkind') == 9:
                    f['q'] = f['q9'] = self.q9[f['route']] = i
                elif label == '' and f.get('qkind') == 10:
                    f['q10'] = self.q10[f['route']] = i
                elif label in ('매달림', '야근', '보고서', '주말'):
                    item['fine'] = [1] if label == '매달림' else [0]
                self.named[label.split(' ')[-1] if label.startswith('A') else label, f['id']] = i
                self.named[label.split(' ')[0], f['id']] = i
                if label == '수당':
                    self.named['수당', f['route']] = i
                if label.startswith('누구를 만날까') or label in ('두 번째 만남',):
                    item['meet'] = True
                    if self.meet[f['ep']]:
                        item['not'] = self.meet[f['ep']][0]
                    self.meet[f['ep']].append(i)
                    self.people[i] = NAMES
                elif label.endswith('번째 사람'):
                    item['meet'] = True
                    if self.meet[7]:
                        item['not'] = self.meet[7][0]
                    self.meet[7].append(i)
                    self.people[i] = ['지수', '윤아', '하린']
                elif label == '누구 옆에 앉을까':
                    self.seat = i
                    item['meet'] = True
                elif label == '누구를 따라 걸을까':
                    self.walk = i
                    item['meet'] = True
                elif label.startswith('E'):
                    self.sora = i
                    item['when'] = {'x': ALL(base, ['sc', '소라', 40])}
                continue
            if line.startswith('- '):
                item = story[-1]
                option = line[2:].strip()
                ow = None
                if m2 := re.match(r'^`\[(.+?)\]`\s*(.+)$', option):
                    ow, option = self.cond(m2[1], f), m2[2]
                if m2 := re.search(r'\s*\(\+(\d+)\)$', option):
                    item['pts'].append(int(m2[1]))
                    option = option[:m2.start()]
                if m2 := re.match(r'^\((\+10|0|−10)\)\s*(.+)$', option):
                    if 'pts' in item:
                        item['pts'].append({'+10': 10, '0': 0, '−10': -10}[m2[1]])
                    option = m2[2]
                option = re.sub(r'^\((공개|둘만|동료|단골|장거리|같은 도시|고백|좋음|보통|아쉬움)\)\s*', '', option)
                item['options'].append(option)
                item.setdefault('ow', []).append(ow)
                if option == '말을 건다':
                    self.talk.append(len(story) - 1)
                if not option.startswith('"') and not option.startswith('('):
                    item['act'] = True
                continue
            if m := SAY.match(line):
                set_sprite(m[1], m[2], heroine)
                emit({'k': 'say', 'who': m[1], 'text': m[2]}, extra)
            elif line.startswith('(') and line.endswith(')'):
                set_sprite(None, line[1:-1], hint or heroine)
                item = {'k': 'narr', 'text': line[1:-1]}
                if '한 글자씩 찍힌다' in line:
                    item['fx'] = 'shatter'
                emit(item, extra)
            else:
                raise SystemExit(f"해석하지 못한 줄 ({f['id']}): {line}")
        flush()

    # ---------- 전체 ----------
    def build(self):
        story = self.story
        read = lambda n: (self.root / f'docs/story/{n}.md').read_text(encoding='utf-8')
        self.q9, self.q10 = {}, {}

        def bgs(*table, default):
            def pick(head):
                for key, bg in table:
                    if key in head:
                        return bg
                return default
            return pick

        def cap(title, ep, c=None):
            item = {'k': 'cap', 'text': title, 'ep': ep, 'sp': None}
            if c:
                item['when'] = {'x': c}
            story.append(item)

        def split(text):
            parts = re.split(r'(?m)^(?=## )', text)
            return parts[0], {re.match(r'## (?:장면 )?([\d\-가-힣]+)', p)[1]: p for p in parts[1:]}

        def run(text, **f):
            f.setdefault('id', f"ep{f['ep']}")
            self.parse(text, f)

        date = {'지수': 'jisu-date', '하린': 'harin-date', '윤아': 'yuna-date'}

        # 5화: 4화처럼 데이트 장면을 두 번 펼친다
        _, p = split(read('ep05'))
        cap('5화 「퇴근 후의 얼굴」', 5)
        bg5 = bgs(('임원실', 'bg-ceo-office'), ('회의실', 'bg-meeting-alt'), ('분식집', 'bg-bunsik'), ('축제', 'bg-festival'),
                  ('카페, 계산대', 'bg-cafe-night'), ('두 번째', 'bg-office-night'), ('기록', 'bg-office-night'),
                  ('스치는', 'bg-night-street'), ('루프톱', 'bg-rooftop-bar-tall'), ('사무실 (밤)', 'bg-office-night'),
                  ('편의점', 'bg-store-night'), default='bg-office')
        f5 = dict(ep=5, bg=bg5, id='ep5')
        def two_dates(f, ep, pre, sections, second_head, outfit_of):
            run(''.join(pre), **dict(f, id=f'ep{ep}a'))
            first = self.meet[ep][0]
            for n, name in enumerate(NAMES):
                run(sections[f'2-{name}'], **dict(f, id=f'ep{ep}b{name}', who=name, base=P(first, n), outfit={EN[name]: outfit_of[name]}))
            run(second_head + '**선택: 누구를 만날까**\n- 지수\n- 하린\n- 윤아\n', **dict(f, id=f'ep{ep}c'))
            second = self.meet[ep][1]
            for n, name in enumerate(NAMES):
                run(sections[f'2-{name}'], **dict(f, id=f'ep{ep}d{name}', who=name, base=P(second, n), outfit={EN[name]: outfit_of[name]}))
        two_dates(f5, 5, [p['0'], p['1']], p, '## 장면 3. 두 번째 만남\n\n', date)
        run(p['3-2'] + p['4'] + p['4-2'].replace('`[1위', '`[1위') + p['5'] + p['6'], **dict(f5, id='ep5e'))

        # 6화
        _, p = split(read('ep06'))
        cap('6화 「회식」', 6)
        bg6 = bgs(('사무실', 'bg-office'), ('가게 앞', 'bg-night-street'), default='bg-cafe-night')
        run(p['0'] + p['1'], ep=6, bg=bg6, id='ep6a')
        for n, name in enumerate(NAMES):
            run(p[f'2-{name}'], ep=6, bg=bg6, id=f'ep6b{name}', who=name, base=P(self.seat, n))
        run(p['3'] + p['3-2'] + p['4'], ep=6, bg=bg6, id='ep6c')

        # 7화: 두 사람을 고르고 아침(지수) → 낮(윤아) → 밤(하린)
        _, p = split(read('ep07'))
        cap('7화 「미션 없는 토요일」', 7)
        bg7 = bgs(('금요일 저녁', 'bg-office-night'), ('복도', 'bg-corridor'), ('토요일 아침', 'bg-riverside-tall'), ('시장', 'bg-market'),
                  ('토요일 밤', 'bg-riverside-tall'), ('두 약속', 'bg-night-street'), ('마주침', 'bg-night-street'),
                  ('불청객', 'bg-lounge-tall'), ('스치는', 'bg-room'), ('분식집과', 'bg-bunsik'), ('편의점', 'bg-store-night'),
                  ('내 방', 'bg-room'), default='bg-office')
        run(p['1'] + p['1-2'], ep=7, bg=bg7, id='ep7a')
        order = ['지수', '윤아', '하린']
        for k, name in enumerate(order):
            date_args = dict(ep=7, bg=bg7, id=f'ep7b{name}', who=name, outfit={EN[name]: date[name]})
            lines = p[f'2-{name}'].replace('\r\n', '\n').split('\n')
            cut = next(n for n, x in enumerate(lines) if x.startswith(('**', '(')) and not x.startswith('**선택')) + 1
            run('\n'.join(lines[:cut]), base=self.met(7, name), **date_args)
            for x in order[:k]:  # 앞서 만난 사람이 있으면 그 흔적을 달고 간다
                before = ALL(self.met(7, x), *[NOT(self.met(7, y)) for y in order[:order.index(x)]])
                seen = p['2-들킴'].split('\n', 1)[1]
                run(seen, ep=7, bg=bg7, id=f'ep7d{x}{name}', begin=True, who=name, first=x, second=name,
                    base=ALL(before, self.met(7, name), ['many', 30]), outfit={EN[name]: date[name]})
            run('\n'.join(lines[cut:]), base=self.met(7, name), begin=True, **date_args)
            if k < 2:  # 첫 번째 약속 뒤에만
                only_first = ALL(self.met(7, name), *[NOT(self.met(7, x)) for x in order[:k]])
                run(p['2-사이'], ep=7, bg=bg7, id=f'ep7s{name}', base=only_first, first=name)
        run(p['2-불청객'] + p['3'] + p['3-2'] + p['3-3'] + p['4'], ep=7, bg=bg7, id='ep7e')

        # 특별화: 바다 워크숍 (7화에 이어서)
        _, p = split(read('ep07-5-beach'))
        cap('특별화 「바다 워크숍」', 7)
        bgb = bgs(('회사 앞', 'bg-office-day-tall'), ('(낮)', 'bg-beach-day-tall'), ('돌아가는', 'bg-night-street'), default='bg-beach-sunset-tall')
        swim = {'jisu': 'jisu-swim', 'harin': 'harin-swim', 'yuna': 'yuna-beach'}
        run(p['1'], ep=7, bg=bgb, id='sea-a')
        run(p['2'] + p['3'], ep=7, bg=bgb, id='sea-b', outfit=swim)
        for n, name in enumerate(NAMES):
            run(p[f'3-{name}'], ep=7, bg=bgb, id=f'sea-{name}', who=name, base=P(self.walk, n), outfit=swim)
        run(p['4'], ep=7, bg=bgb, id='sea-c', outfit=swim)
        run(p['5'], ep=7, bg=bgb, id='sea-d')

        # 특별화: 퇴근한 알바생 (말 걸기 2번 이상)
        cap('특별화 「퇴근한 알바생」', 7, ['talk', 2])
        bgs7 = bgs(('편의점', 'bg-store-night'), ('오락실', 'bg-arcade'), ('강변', 'bg-riverside-tall'), default='bg-store-night')
        sora_part = read('ep07-7-sora')
        a, b = sora_part.split('## 장면 4.')
        run(a, ep=7, bg=bgs7, id='sora-a', who='소라', base=['talk', 2], outfit={'sora': 'sora-afterwork'})
        run('## 장면 4.' + b, ep=7, bg=bgs7, id='sora-b', who='소라', base=['talk', 2])

        # 8화
        cap('8화 「누가 진짜예요?」', 8)
        bg8 = bgs(('대회의실', 'bg-meeting-alt'), ('세 사람', 'bg-meeting-alt'), ('누가 내 옆', 'bg-meeting-alt'), ('팀장 자리', 'bg-office-night'),
                  ('로비', 'bg-corridor'), ('내 방', 'bg-room'), default='bg-office')
        self.sora = None
        run(read('ep08'), ep=8, bg=bg8, id='ep8')

        # 갈림길
        S = P(self.sora, 0)
        route = {r: ['at', 'R', ALL(NOT(S), TOP(n), SC(n, 50))] for r, n in zip(('jisu', 'harin', 'yuna'), NAMES)}
        route['sora'] = S
        common = ['at', 'R', ALL(NOT(S), NOT(ANY(*[SC(n, 50) for n in NAMES])))]
        R = len(story)
        kor = {'jisu': '지수', 'harin': '하린', 'yuna': '윤아', 'sora': '소라'}
        titles9 = {'jisu': '작성자 한지수', 'harin': 'D-20', 'yuna': '마지막 100일', 'sora': '버리는 날'}
        titles10 = {'jisu': '안 괜찮아요', 'harin': '울기 없기', 'yuna': '문 여는 시간', 'sora': '마지막 화'}
        bg9 = bgs(('61일째', 'bg-office'), ('월급날', 'bg-office-night'), ('내 방', 'bg-room'), ('옆 팀 자리', 'bg-office-night'),
                  ('회식', 'bg-bunsik'), ('옥상', 'bg-rooftop'), ('팀장 자리', 'bg-office'), ('1층 카페', 'bg-cafe-night'),
                  ('편의점 창가', 'bg-store-night'), ('편의점', 'bg-store-night'), ('소매', 'bg-rainy-street-tall'),
                  ('가방 끈', 'bg-rainy-street-tall'), ('문 앞', 'bg-cafe-night'), default='bg-office')
        for r in ('jisu', 'harin', 'yuna', 'sora'):
            cap(f'9화 「{titles9[r]}」', 9, route[r])
            run(read(f'ep09-{r}'), ep=9, bg=bg9, id=f'ep9{r}', route=r, who=kor[r], base=route[r], qkind=9)

        T = len(story)
        bg10 = bgs(('회의실', 'bg-meeting-alt'), ('정류장', 'bg-rainy-street-tall'), ('스치는', 'bg-corridor'), ('카페', 'bg-cafe-night'),
                   ('사무실', 'bg-office-night'), default='bg-office')
        for r in ('jisu', 'harin', 'yuna', 'sora'):
            cap(f'10화 「{titles10[r]}」', 10, route[r])
            text = read(f'ep10-{r}')
            if r == 'sora':
                text = text.replace('(그림: `cg-sora-end`, 엔딩 마지막에 한 장)\n', '')
            cling = self.named['매달림', f'ep9{r}']
            text = text.replace('`[선택 매달림: "괜찮아요, 걱정 마세요"]`', '`[얼버무림]`')
            self.shrug = cling
            start = len(story)
            f = dict(ep=10, bg=bg10, id=f'ep10{r}', route=r, who=kor[r], base=route[r], qkind=10, q9=self.q9[r], q=self.q9[r])
            run(text, **f)
            a, b = self.end_ab(r)
            lover = ANY(a, b)
            if r == 'sora':
                hidden = ALL(lover, ['talk', 4], P(self.q9[r], 0))
            else:
                hidden = ALL(lover, ANY(['at', 'T', SC(kor[r], 90)], P(self.named['수당', r], 1)))
            # 연인 엔딩 그림: 엔딩의 마지막 '출시' 알림 (소라는 연인 엔딩 첫머리)
            for s in story[start:]:
                if s.get('text', '').startswith('출시 성공') and r != 'sora':
                    pass
            end_cap = story.pop()
            last_line = {'jisu': '우산 속의 두 사람.', 'harin': '캐리어를 옆에 둔 하린이 눈가가 빨간 채 웃는다.',
                         'yuna': '불 켜진 가게 앞에서 윤아가 손을 내민다.', 'sora': '편의점 앞, 캔 음료를 든 소라가 웃는다.'}[r]
            story.append({'k': 'narr', 'text': '행복한 100일이었다. 그런데 앱 한구석에 작은 글씨가 남았다. \'마음이 조금 모자랐어요.\'',
                          'ep': 10, 'sp': None, 'bg': f'cg-{r}-end', 'cg': True, 'when': {'x': ALL(route[r], lover, NOT(hidden))}})
            story.append({'k': 'narr', 'text': last_line + ' 101일째가 기다리고 있다.', 'ep': 10, 'sp': None,
                          'bg': f'cg-{r}-end', 'cg': True, 'when': {'x': ALL(route[r], hidden)}})
            story.append(end_cap)
            self.hidden = getattr(self, 'hidden', {})
            self.hidden[r] = ALL(route[r], hidden)

        cap('공통 엔딩 「97%」', 10, common)
        run(read('ending-97'), ep=10, bg=bgs(('정류장', 'bg-rainy-street-tall'), ('스치는', 'bg-corridor'), default='bg-office-night'),
            id='end97', base=common)
        last = story.pop()
        story.append({'k': 'narr', 'text': '100일째의 빗속. 아직 끝이라고 적지는 않았다.', 'ep': 10, 'sp': None,
                      'bg': 'cg-end-97', 'cg': True, 'when': {'x': common}})
        story.append(last)

        bg11 = bgs(('분식집', 'bg-bunsik'), ('벤치', 'bg-riverside-tall'), ('서랍', 'bg-room'), ('부산', 'bg-festival-alt'),
                   ('천막', 'bg-festival'), ('비 오는', 'bg-rainy-street-tall'), ('첫차까지', 'bg-beach-sunset-tall'),
                   ('편의점 창가', 'bg-store'), ('회사 앞', 'bg-office-day-tall'), ('다음 화', 'bg-livingroom-tall'),
                   ('가게 앞', 'bg-cafe-day-tall'), ('가게 안', 'bg-cafe'), ('문 닫는', 'bg-rainy-street-tall'),
                   ('불 하나', 'bg-cafe-night'), default='bg-room')
        for r in ('jisu', 'harin', 'yuna', 'sora'):
            c = self.hidden[r]
            cap('히든 11화 「이름」' if r == 'sora' else '히든 11화 「101일째」', 11, c)
            if r != 'sora':
                story.append({'k': 'narr', 'text': '101일째. 하린이 내 손을 잡아끈다. 축제의 전구가 하나씩 켜진다.' if r == 'harin' else '101일째의 아침이 밝았다.', 'ep': 11, 'sp': None,
                              'bg': f'cg-{r}-101', 'cg': True, 'when': {'x': c}})
            run(read(f'ep11-{r}'), ep=11, bg=bg11, id=f'ep11{r}', route=r, who=kor[r], base=c, q9=self.q9[r], q10=self.q10[r])

        # 지문에 맞춰 배경·인물을 바로잡는 곳 (줄 첫머리, 배경, 인물: ''이면 감춤)
        fixes = [('편의점. 소라가 내 휴대폰을', 'bg-store-night', None), ('야간 알바 그 친구요', 'bg-store-night', None),
                 ('퇴근길, 편의점에서 소라가', 'bg-store-night', None), ('편의점 안. 하린이 어묵', 'bg-store-night', None),
                 ('다리 위. 하린이 멈춰서', 'bg-riverside-tall', None), ('난간에 기댄 하린은', 'bg-rooftop', None),
                 ('카페 불이 다시 켜진다', 'bg-cafe-night', None), ('아침 8시. 지수에게서', None, ''),
                 ('낮의 사진 한 장', None, ''), ('밤 11시. **하린**', None, ''), ('그건 또 어떻게 알아', None, ''),
                 ('카페로 돌아간다. 윤아가 잔을', 'bg-cafe-night', None), ('간판 불을 끄고 안쪽', 'bg-cafe-night', None),
                 ('한 달 뒤.', 'bg-office', ''), ('회의 중에 지수가 내 컵', 'bg-office', None), ('회사 메신저에는', 'bg-office', None),
                 ('내 자리에 컵떡볶이', 'bg-office', ''), ('일주일 뒤. 부산에서', 'bg-room', ''), ('금요일 밤 10시마다', 'bg-room', ''),
                 ('퇴근길 옥상. 하린이', 'bg-rooftop', None), ('탕비실에 종이비행기', 'bg-office', ''),
                 ('다음 날. 주문하기 전에', 'bg-cafe-day-tall', None), ('손님들이 주문하면서', 'bg-cafe-day-tall', None),
                 ('영업 끝. 불 하나', 'bg-cafe-night', None), ('도장 카드 열 칸', 'bg-cafe-night', None),
                 ('며칠 뒤. 편의점 앞', 'bg-store', None),
                 ('하린의 책상이 비어', None, ''), ('불이 하나만 켜져 있다. 오늘은 문이', None, ''),
                 ('클레어에게서 엽서', None, ''), ('택시 세 대가', None, ''), ('다들 인사는 했다', None, '')]
        first = next(i for i, x in enumerate(story) if x.get('ep') == 5)
        for key, bg, sp in fixes:
            hit = [x for x in story[first:] if key in x.get('text', '')]
            assert hit, key
            for x in hit:
                if bg:
                    x['bg'] = bg
                if sp is not None:
                    x['sp'] = sp or None

        # 장면 그림(cg)은 같은 조건의 줄에서만 유지하고, 다른 갈래로 넘어가면 원래 배경으로 되돌린다
        scene_bg, shown, shown_when = None, None, None
        for x in story[first:]:
            if x['k'] == 'scene':
                scene_bg, shown = x['bg'], None
                continue
            if x.get('cg'):
                shown, shown_when = x['bg'], x.get('when')
                x['sp'] = None
            elif x.get('bg'):
                scene_bg, shown = x['bg'], None
            elif shown:
                if x.get('when') == shown_when and x['k'] != 'cap':
                    x['bg'], x['cg'], x['sp'] = shown, True, None
                else:
                    x['bg'] = scene_bg

        # 8화 팀장: 폴더가 열리면 당황한 얼굴, 사과할 때는 진지한 얼굴
        face = None
        for x in story[first:]:
            if x.get('ep') != 8:
                continue
            t = x.get('text', '')
            if '팀장이 다음 장을 누른다' in t:
                face = 'boss-shy'
            elif '팀장이 자리에서 일어선다' in t:
                face = 'boss-serious'
            elif x['k'] == 'scene' or '그 말 처음 듣네' in t:
                face = None
            if face and x.get('sp') == 'boss-smile':
                x['sp'] = face

        # 앱 알림이 아닌 글은 보낸 사람을 바로잡고, '출시 성공'은 지문으로
        sender = {'회사에서 티 안 내는 건 그대로.': '쪽지', '퇴근 후에는 연락해도 돼요.': '쪽지', '확률은 보여 주지 말 것.': '바인더 메모',
                  '대신 물어볼 것.': '바인더 메모', '"오늘부터예요."': '말풍선'}
        for x in story[first:]:
            if x['k'] == 'msg':
                t = x['text'].replace('*', '')
                if t in sender:
                    x['who'] = sender[t]
                elif t.startswith('출시 성공'):
                    x['k'] = 'narr'
                    del x['who']

        # 8화 답장: 고르는 동안 받은 사람의 메시지를 띄운다
        replies = [x for x in story if x.get('ep') == 8]
        for x in replies:
            if x['k'] == 'choice' and x.get('who') in ('지수', '하린', '윤아'):
                sent = '한지수' if x['who'] == '지수' else x['who']
                x['ask'] = [n for n, m in enumerate(story) if m.get('ep') == 8 and m['k'] == 'msg' and m.get('who') == sent]
                assert x['ask'], x

        # 편의점에서 말 걸기도 소라의 설렘이 된다
        for i in set(self.talk):
            story[i].update(who='소라', pts=[5, 0])

        # 자리표시 R(9화 시작), T(10화 시작)를 줄 번호로
        def fill(c):
            if not isinstance(c, list):
                return c
            if c and c[0] == 'at':
                return ['at', {'R': R, 'T': T}.get(c[1], c[1]), fill(c[2])]
            return [fill(x) for x in c]
        for s in story:
            if isinstance(s.get('when'), dict) and 'x' in s['when']:
                s['when'] = {'x': fill(s['when']['x'])}
            if 'ow' in s:
                if any(s['ow']):
                    s['ow'] = [fill(x) for x in s['ow']]
                else:
                    del s['ow']
            if s['k'] == 'choice':
                assert len(s['options']) >= 2, s
                assert 'pts' not in s or len(s['pts']) == len(s['options']), s
        return {'talk': sorted(set(self.talk)), 'ties': self.meet[7][::-1] + self.meet[4][:1],
                'people': {str(i): self.people[i] for i in self.meet[7] + self.meet[4][:1]},
                'R': R, 'T': T, 'route': {r: fill(c) for r, c in route.items()}, 'hidden': {r: fill(c) for r, c in self.hidden.items()}, 'q10': self.q10,
                'allow': {r: self.named['수당', r] for r in ('jisu', 'harin', 'yuna')}}
