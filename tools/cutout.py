"""흰 배경 그림의 바깥쪽 배경을 투명하게 만든다. 사용: python tools/cutout.py 파일... (Pillow 필요)"""
import sys
from PIL import Image

HARD = 248  # 이 값 이상이면 배경 (테두리에서 이어진 곳만)
SOFT = 225  # 경계의 옅은 픽셀은 반투명 처리
HOLE_SIZE = 40
HOLE_MEAN = 252.5

def cutout(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    low = [min(p) for p in im.get_flattened_data()]
    bg = bytearray(w * h)
    stack = [i for i in range(w * h)
             if (i < w or i >= w * (h - 1) or i % w in (0, w - 1)) and low[i] >= HARD]
    for i in stack:
        bg[i] = 1
    while stack:
        i = stack.pop()
        x = i % w
        for j in (i - 1 if x else -1, i + 1 if x < w - 1 else -1, i - w, i + w):
            if 0 <= j < w * h and not bg[j] and low[j] >= HARD:
                bg[j] = 1
                stack.append(j)
    # 팔과 몸 사이, 머리카락 사이에 갇힌 새하얀 부분 (흰 옷은 명암이 있어 평균이 낮다)
    seen = bytearray(bg)
    for start in range(w * h):
        if seen[start] or low[start] < HARD:
            continue
        seen[start] = 1
        part = [start]
        for i in part:
            x = i % w
            for j in (i - 1 if x else -1, i + 1 if x < w - 1 else -1, i - w, i + w):
                if 0 <= j < w * h and not seen[j] and low[j] >= HARD:
                    seen[j] = 1
                    part.append(j)
        mean = sum(low[i] for i in part) / len(part)
        # 머리카락 틈: 위쪽에 있고 바깥 배경 바로 옆인 작은 흰 조각 (눈, 귀걸이는 바깥에서 멀다)
        hair = part[0] < w * int(h * 0.45) and len(part) >= 6 and mean >= 249 and any(
            0 <= i + d * step < w * h and bg[i + d * step]
            for i in part for d in (1, -1, w, -w, w + 1, w - 1, -w + 1, -w - 1) for step in range(1, 15))
        if hair or (len(part) >= HOLE_SIZE and mean >= HOLE_MEAN):
            for i in part:
                bg[i] = 1
    alpha = bytearray(0 if b else 255 for b in bg)
    for i in range(w * h):
        if not bg[i] and low[i] > SOFT:
            x = i % w
            if any(0 <= j < w * h and bg[j] for j in (i - 1 if x else -1, i + 1 if x < w - 1 else -1, i - w, i + w)):
                alpha[i] = int(255 * (HARD - low[i]) / (HARD - SOFT)) if low[i] < HARD else 0
    out = im.convert('RGBA')
    out.putalpha(Image.frombytes('L', (w, h), bytes(alpha)))
    out.save(path, optimize=True)
    return sum(bg) * 100 // (w * h)

for p in sys.argv[1:]:
    print(p, cutout(p), '% 투명')
