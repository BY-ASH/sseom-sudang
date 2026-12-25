"""체크무늬가 칠해진 3인 시트를 한 명씩 자르고 무늬를 투명하게 만든다.
사용: python tools/uncheck.py 시트 이름1 이름2 이름3  (Pillow 필요)"""
import sys
from PIL import Image

def checker(p):  # 무늬 색: 채도 없는 회색 55~90
    return max(p) - min(p) <= 7 and 45 <= p[1] <= 100

def clear(im):
    w, h = im.size
    px = list(im.get_flattened_data())
    hit = [checker(p) for p in px]
    near = lambda i: [j for j in (i - 1 if i % w else -1, i + 1 if i % w < w - 1 else -1, i - w, i + w) if 0 <= j < w * h]
    seen, bg = bytearray(w * h), bytearray(w * h)
    for s in range(w * h):
        if seen[s] or not hit[s]:
            continue
        seen[s] = 1
        part = [s]
        for i in part:
            for j in near(i):
                if hit[j] and not seen[j]:
                    seen[j] = 1
                    part.append(j)
        edge = any(i < w or i % w in (0, w - 1) for i in part)  # 아래 테두리는 옷이 닿으므로 제외
        both = sum(px[i][1] < 65 for i in part) > 8 and sum(px[i][1] > 80 for i in part) > 8
        if edge or both:  # 갇힌 곳은 두 가지 회색이 다 있어야 무늬
            for i in part:
                bg[i] = 1
    for _ in range(3):  # 머리카락 둘레의 흰 테두리 (위쪽만)
        rim = [i for i in range(w * int(h * 0.45)) if not bg[i] and min(px[i]) > 175 and any(bg[j] for j in near(i))]
        for i in rim:
            bg[i] = 1
    out = im.convert('RGBA')
    out.putalpha(Image.frombytes('L', (w, h), bytes(0 if b else 255 for b in bg)))
    return out

sheet = Image.open(sys.argv[1]).convert('RGB')
third = sheet.width // 3
for k, name in enumerate(sys.argv[2:5]):
    clear(sheet.crop((k * third, 0, (k + 1) * third, sheet.height))).save(name, optimize=True)
    print(name)
