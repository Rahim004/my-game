"""30-секундный моушен-комикс по главе 1 манги «ШТОРМ».

Запуск из корня репозитория:  python3 manga/ch1/trailer/make_trailer.py
Нужны: Python 3 + Pillow + numpy, ffmpeg в PATH. Результат: manga/ch1/trailer/shtorm_ch1_trailer.mp4
Картинки: manga/ch1/panelNN.jpg. Звук и музыка синтезируются здесь же, без внешних файлов.
"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CH1 = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'shtorm_ch1_trailer.mp4')
W, H, FPS = 1280, 720, 30
SR = 44100

FONT_CANDIDATES = ['/usr/share/fonts/opentype/inter/Inter-Black.otf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
FONT = next(p for p in FONT_CANDIDATES if os.path.exists(p))
def font(size): return ImageFont.truetype(FONT, size)

# ---------- сценарий ----------
# каждая сцена: картинка, длительность, движение камеры (x0,y0,z0)->(x1,y1,z1) в долях кадра,
# реплики [(текст, кто, позиция, начало)], звуковые слова [(текст, x, y, начало, размер, угол)],
# эффекты: flash (вспышка в начале), shake (тряска с момента), sfx (звуки), переход in: cut/fade
TITLE_D, END_D = 1.6, 1.6
SCENES = [
 dict(img=1, d=2.2, cam=((.5,.55,1.0),(.5,.45,1.12)), tr='fade',
      lines=[('Сиохама. Город, где меня никто не знает.', 'cap', 'tl', .2)],
      words=[], sfx=[('sea', 0)]),
 dict(img=2, d=2.2, cam=((.6,.45,1.15),(.45,.5,1.0)), tr='fade',
      lines=[('Прощай, волейбол.', 'think', 'tr', .25)],
      words=[('БРЯК!', .2, .78, 1.1, 90, -10)], sfx=[('clang', 1.1)]),
 dict(img=3, d=2.0, cam=((.5,.12,1.0),(.5,.3,1.08)), tr='cut', flash=True,
      lines=[('…Мяч?', 'say', 'bl', 1.0)],
      words=[('БАМ!', .18, .2, .1, 80, -12), ('БАМ!', .8, .75, .5, 80, 10)],
      sfx=[('thump', .1), ('thump', .5)]),
 dict(img=4, d=2.4, cam=((.4,.4,1.04),(.6,.4,1.04)), tr='cut',
      lines=[('Кагэ: «Ещё очко, и ключ от вашего зала наш!»', 'dark', 'tr', .15)],
      words=[('ВЖУХ!', .4, .35, .9, 100, -8)], sfx=[('whoosh', .85), ('beat_on', 0)]),
 dict(img=5, d=2.0, cam=((.55,.4,1.12),(.5,.45,1.0)), tr='cut', flash=True, shake=0.0,
      lines=[('Арис: «Вдвоём против троих… не вытянуть».', 'say', 'tr', .5)],
      words=[('БАМ!', .15, .25, .0, 110, -10)], sfx=[('thump', 0)]),
 dict(img=6, d=2.0, cam=((.4,.45,1.0),(.45,.4,1.1)), tr='cut',
      lines=[('Кагэ: «Клуб из двух человек! Зал всё равно снесут».', 'dark', 'tl', .15)],
      words=[('ХА-ХА!', .8, .82, .6, 80, 8)], sfx=[]),
 dict(img=7, d=2.4, cam=((.5,.2,1.0),(.5,.8,1.0)), tr='cut',
      lines=[('Саки: «Эй, ты! Нам нужен третий!»', 'shout', 'tl', .1),
             ('Рэй: «Я больше не играю».', 'say', 'br', 1.3)],
      words=[], sfx=[]),
 dict(img=8, d=2.2, cam=((.55,.5,1.2),(.5,.5,1.05)), tr='cut', shake=.7,
      lines=[('Кагэ: «Тогда лови, турист!»', 'dark', 'tl', .0),
             ('Саки: «Идеальный приём?!»', 'say', 'br', 1.3)],
      words=[('ВЖУХ!', .35, .45, .3, 100, -12), ('ТУК.', .78, .22, .75, 70, 6)],
      sfx=[('whoosh', .25), ('tuk', .72)]),
 dict(img=9, d=2.2, cam=((.5,.42,1.1),(.5,.38,1.0)), tr='cut',
      lines=[('Рэй: «Одно очко. Только одно».', 'say', 'tl', .2),
             ('Арис: «Принимаем, пасуем, бьём!»', 'say', 'br', 1.1)],
      words=[], sfx=[]),
 dict(img=10, d=2.0, cam=((.5,.5,1.0),(.5,.25,1.04)), tr='cut',
      lines=[('Саки: «Я пасую, а ты бьёшь!»', 'shout', 'tl', .1)],
      words=[('ТОП-ТОП-ТОП', .5, .9, .6, 70, -5)], sfx=[('steps', .6), ('riser', .2)]),
 dict(img=11, d=2.6, cam=((.55,.22,1.2),(.5,.3,1.0)), tr='cut', flash=True, shake=0.0, big=True,
      lines=[('ГРОМ!', 'shout', 'tl', .05)],
      words=[('ГРОХ!!', .62, .78, .15, 170, -10)], sfx=[('thunder', 0), ('beat_off', .0)]),
 dict(img=12, d=2.6, cam=((.4,.5,1.0),(.6,.5,1.12)), tr='fade',
      lines=[('Рю: «Значит, ты всё ещё прыгаешь, Рэй».', 'dark', 'tl', .5)],
      words=[], sfx=[('sea', 0)]),
]
TOTAL = TITLE_D + sum(s['d'] for s in SCENES) + END_D

# ---------- картинки ----------
def load(i):
    return Image.open(os.path.join(CH1, f'panel{i:02d}.jpg')).convert('RGB')

def cover_crop(src, cx, cy, zoom):
    """Окно 16:9 внутри картинки: центр (cx,cy) в долях, zoom>=1 приближает."""
    sw, sh = src.size
    base_w = min(sw, sh * W / H)
    cw = base_w / zoom; ch = cw * H / W
    x = cx * sw - cw / 2; y = cy * sh - ch / 2
    x = max(0, min(sw - cw, x)); y = max(0, min(sh - ch, y))
    return src.resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))

def ease(t): return t * t * (3 - 2 * t)

# ---------- текст ----------
def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) > maxw and cur: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    return lines

def bubble(img, text, kind, pos, appear):
    """Пузырь реплики. appear 0..1 — печать по буквам и появление."""
    if appear <= 0: return
    d = ImageDraw.Draw(img)
    size = 54 if kind == 'shout' and len(text) < 8 else 30
    f = font(size)
    n = max(1, int(len(text) * min(1, appear * 1.6)))
    full = wrap(d, text, f, 520)
    shown, left = [], n
    for ln in full:
        shown.append(ln[:max(0, left)]); left -= len(ln) + 1
    lh = int(size * 1.25)
    bw = int(max(d.textlength(l, font=f) for l in full)) + 56
    bh = lh * len(full) + 36
    m = 34
    x = m if pos[1] == 'l' else W - m - bw
    y = m if pos[0] == 't' else H - m - bh
    sc = min(1, appear * 5)  # pop-in
    if sc < 1:
        y += int((1 - sc) * 20)
    dark = kind == 'dark'
    fill, ink = ((18, 18, 22), (255, 255, 255)) if dark else ((255, 255, 255), (12, 12, 14))
    border = (255, 255, 255) if dark else (12, 12, 14)
    r = 14 if kind in ('cap', 'shout') else bh // 2
    d.rounded_rectangle((x + 6, y + 6, x + bw + 6, y + bh + 6), r, fill=(0, 0, 0))
    d.rounded_rectangle((x, y, x + bw, y + bh), r, fill=fill, outline=border, width=4 if kind == 'shout' else 3)
    if kind == 'think':
        for k in range(3):
            cx = x + bw - 40 - k * 26; cy = y + bh + 14 + k * 12; rr = 9 - k * 2
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill, outline=border, width=3)
    for i, ln in enumerate(shown):
        d.text((x + 28, y + 18 + i * lh), ln, font=f, fill=ink)

def sfx_word(img, text, fx, fy, appear, size, angle):
    if appear <= 0: return
    s = size * (1.6 - 0.6 * min(1, appear * 4))  # удар: большое -> нормальное
    f = font(int(s))
    tmp = Image.new('RGBA', (int(s * len(text) * .9) + 80, int(s * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    sw = max(4, int(s / 12))
    d.text((40 + 7, 10 + 7), text, font=f, fill=(0, 0, 0, 255), stroke_width=sw, stroke_fill=(0, 0, 0, 255))
    d.text((40, 10), text, font=f, fill=(255, 255, 255, 255), stroke_width=sw, stroke_fill=(0, 0, 0, 255))
    tmp = tmp.rotate(angle, expand=True, resample=Image.BICUBIC)
    img.paste(tmp, (int(fx * W - tmp.width / 2), int(fy * H - tmp.height / 2)), tmp)

# ---------- титры ----------
def title_card(t, end=False):
    img = Image.new('RGB', (W, H), (10, 10, 14))
    d = ImageDraw.Draw(img)
    # лучи
    cx, cy = W / 2, H * .45
    for k in range(36):
        a = k / 36 * 2 * math.pi + t * .4
        if k % 2: continue
        d.polygon([(cx, cy), (cx + 1600 * math.cos(a), cy + 1600 * math.sin(a)),
                   (cx + 1600 * math.cos(a + .08), cy + 1600 * math.sin(a + .08))], fill=(26, 26, 34))
    k = ease(min(1, t / .5))
    f = font(int(190 - 40 * k))
    txt = 'ШТОРМ'
    tw = d.textlength(txt, font=f)
    d.text(((W - tw) / 2 + 10, H * .2 + 10), txt, font=f, fill=(56, 168, 255))
    d.text(((W - tw) / 2, H * .2), txt, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    sub = 'Продолжение следует…' if end else 'Глава 1 · Гром над морем'
    f2 = font(44)
    if t > .35:
        d.text(((W - d.textlength(sub, font=f2)) / 2, H * .66), sub, font=f2, fill=(255, 224, 102))
    if end and t > .7:
        f3 = font(30); s3 = 'аниме-волейбол на Unity'
        d.text(((W - d.textlength(s3, font=f3)) / 2, H * .78), s3, font=f3, fill=(200, 200, 210))
    # молния
    if not end and t < .25:
        img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 1 - t / .25)
    return img

# ---------- кадры ----------
def render_frames(pipe):
    srcs = {s['img']: load(s['img']) for s in SCENES}
    nframes = int(round(TOTAL * FPS))
    prev_last = None
    for fi in range(nframes):
        t = fi / FPS
        if t < TITLE_D:
            img = title_card(t)
        elif t >= TOTAL - END_D:
            img = title_card(t - (TOTAL - END_D), end=True)
            lt = t - (TOTAL - END_D)
            if lt < .25 and prev_last is not None:
                img = Image.blend(prev_last, img, lt / .25)
        else:
            acc = TITLE_D
            for si, s in enumerate(SCENES):
                if t < acc + s['d']: break
                acc += s['d']
            lt = t - acc; u = lt / s['d']
            (x0, y0, z0), (x1, y1, z1) = s['cam']
            e = ease(u)
            cx, cy, z = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e, z0 + (z1 - z0) * e
            img = cover_crop(srcs[s['img']], cx, cy, z)
            # тряска
            if 'shake' in s and lt >= s['shake'] and lt < s['shake'] + .5:
                a = (1 - (lt - s['shake']) / .5) * (26 if s.get('big') else 14)
                dx = int(a * math.sin(lt * 90)); dy = int(a * math.cos(lt * 71))
                img = img.transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), fillcolor=(255, 255, 255))
            # молнии вокруг «ГРОМ»
            if s.get('big'):
                d = ImageDraw.Draw(img)
                rng = np.random.default_rng(int(lt * 12))
                for _ in range(3):
                    px, py = rng.uniform(.2, .8) * W, 0
                    pts = [(px, py)]
                    while py < H * .9:
                        px += rng.uniform(-60, 60); py += rng.uniform(40, 90); pts.append((px, py))
                    d.line(pts, fill=(255, 255, 255), width=9)
                    d.line(pts, fill=(120, 200, 255), width=4)
            for (txt, kind, pos, st) in s['lines']:
                bubble(img, txt, kind, pos, (lt - st) / 1.2)
            for (txt, fx, fy, st, size, ang) in s['words']:
                sfx_word(img, txt, fx, fy, (lt - st), size, ang)
            # переходы
            if lt < .22:
                if s.get('flash'):
                    img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 1 - lt / .22)
                elif s['tr'] == 'fade' and prev_last is not None:
                    img = Image.blend(prev_last, img, lt / .22)
            if s['d'] - lt <= 1 / FPS + 1e-6:
                prev_last = img.copy()
            # рамка-поля как у манги
            d = ImageDraw.Draw(img)
            d.rectangle((0, 0, W - 1, H - 1), outline=(0, 0, 0), width=8)
        pipe.write(img.tobytes())
        if fi % 90 == 0: print(f'  кадр {fi}/{nframes}', flush=True)

# ---------- звук ----------
def audio():
    n = int(TOTAL * SR) + SR
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    def add(sig, t, gain=1.0):
        i = int(t * SR); j = min(n, i + len(sig)); out[i:j] += sig[:j - i] * gain
    def env(nn, a=.005, r=.3):
        tt = np.arange(nn) / SR
        return np.minimum(1, tt / a) * np.exp(-tt / r)
    def lowpass(x, k):
        y = np.convolve(x, np.ones(k) / k, mode='same'); return y
    tt = lambda d: np.arange(int(d * SR)) / SR

    # время начала сцен
    starts, acc = [], TITLE_D
    for s in SCENES: starts.append(acc); acc += s['d']
    end_t = acc

    # заставка: удар-молния
    add(lowpass(rng.normal(0, 1, int(1.2 * SR)), 30) * env(int(1.2 * SR), .002, .35), 0, .9)
    add(np.sin(2 * np.pi * 50 * tt(1.0)) * env(int(SR), .002, .4), 0, .8)

    # подложка: тёмный пэд ля-минор, всю дорогу
    pad_t = tt(TOTAL)
    pad = sum(np.sin(2 * np.pi * f * pad_t + ph) for f, ph in [(110, 0), (164.8, 1), (220, 2), (261.6, .5)])
    pad *= .05 * (0.6 + 0.4 * np.sin(2 * np.pi * .15 * pad_t))
    fade = np.clip(pad_t / 1.5, 0, 1) * np.clip((TOTAL - pad_t) / 1.2, 0, 1)
    add(pad * fade, 0)

    # бит 140 bpm от сцены 4 до сцены 11
    on = next(starts[i] + st for i, s in enumerate(SCENES) for (k, st) in s['sfx'] if k == 'beat_on')
    off = next(starts[i] for i, s in enumerate(SCENES) for (k, st) in s['sfx'] if k == 'beat_off')
    beat = 60 / 140
    kick = np.sin(2 * np.pi * (45 + 90 * np.exp(-tt(.3) * 25)) * tt(.3)) * env(int(.3 * SR), .002, .12)
    snare = lowpass(rng.normal(0, 1, int(.2 * SR)), 3) * env(int(.2 * SR), .001, .06)
    hat = (rng.normal(0, 1, int(.05 * SR)) - lowpass(rng.normal(0, 1, int(.05 * SR)), 6)) * env(int(.05 * SR), .001, .015)
    bass_notes = [55, 55, 65.4, 49]
    k = 0; t = on
    while t < off - .05:
        add(kick, t, .9 if k % 2 == 0 else .0)
        add(snare, t, .45 if k % 2 == 1 else 0)
        add(hat, t + beat / 2, .25); add(hat, t, .18)
        f = bass_notes[(k // 4) % 4]
        bt = tt(beat * .95)
        add(np.sign(np.sin(2 * np.pi * f * bt)) * .5 * env(len(bt), .005, .25), t, .12)
        # гитарный рифф (пила с перегрузом), каждый второй такт
        if (k // 8) % 2 == 1:
            g = sum(((bt * ff) % 1) * 2 - 1 for ff in (f * 2, f * 3)) * env(len(bt), .005, .18)
            add(np.tanh(g * 3) * .5, t, .1)
        k += 1; t += beat

    # звуковые эффекты сцен
    for i, s in enumerate(SCENES):
        for (kind, st) in s['sfx']:
            t0 = starts[i] + st
            if kind == 'sea':
                d = s['d'] + .4; x = lowpass(rng.normal(0, 1, int(d * SR)), 60)
                add(x * (.4 + .4 * np.sin(np.pi * tt(d) / d)) * 2.5, t0, .5)
            elif kind == 'clang':
                x = sum(np.sin(2 * np.pi * f * tt(1.0)) * a for f, a in [(523, 1), (1187, .6), (1912, .4), (2730, .25)])
                add(x * env(int(SR), .001, .25), t0, .25)
            elif kind == 'thump':
                x = np.sin(2 * np.pi * (60 + 140 * np.exp(-tt(.35) * 30)) * tt(.35)) * env(int(.35 * SR), .001, .1)
                add(x + lowpass(rng.normal(0, .5, int(.35 * SR)), 4) * env(int(.35 * SR), .001, .03), t0, .9)
            elif kind == 'whoosh':
                d = .45; x = rng.normal(0, 1, int(d * SR))
                x = x - lowpass(x, 3 + int(20 * (1)))
                add(x * np.sin(np.pi * tt(d) / d) ** 2, t0, .35)
            elif kind == 'tuk':
                add(np.sin(2 * np.pi * 900 * tt(.08)) * env(int(.08 * SR), .0005, .015), t0, .6)
            elif kind == 'steps':
                for q in range(3):
                    add(lowpass(rng.normal(0, 1, int(.12 * SR)), 8) * env(int(.12 * SR), .001, .03), t0 + q * .18, .5)
            elif kind == 'riser':
                d = 1.8; tr = tt(d)
                x = np.sin(2 * np.pi * (200 * tr + 300 * tr ** 2)) * (tr / d) ** 2
                add(x + rng.normal(0, .3, len(tr)) * (tr / d) ** 2, t0, .18)
            elif kind == 'thunder':
                d = 2.6; x = lowpass(rng.normal(0, 1, int(d * SR)), 40) * env(int(d * SR), .002, .9) * 3
                crack = rng.normal(0, 1, int(.25 * SR)) * env(int(.25 * SR), .0005, .05)
                boom = np.sin(2 * np.pi * (35 + 80 * np.exp(-tt(1.2) * 6)) * tt(1.2)) * env(int(1.2 * SR), .002, .5)
                add(x, t0, .7); add(crack, t0, .7); add(boom, t0, 1.0)
    # финальный удар
    add(np.sin(2 * np.pi * 45 * tt(1.5)) * env(int(1.5 * SR), .002, .5), end_t, .8)
    add(lowpass(rng.normal(0, 1, int(1.5 * SR)), 20) * env(int(1.5 * SR), .002, .4), end_t, .5)

    out = out[:int(TOTAL * SR)]
    out = np.tanh(out * 1.2) * .9
    path = os.path.join(HERE, '_audio.wav')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype('<i2').tobytes())
    return path

def main():
    print(f'Длительность: {TOTAL:.1f} c')
    wav = audio()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    render_frames(p.stdin)
    p.stdin.close(); p.wait()
    os.remove(wav)
    if p.returncode: sys.exit(p.returncode)
    print('Готово:', OUT)

if __name__ == '__main__':
    main()
