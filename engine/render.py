"""Render a talking-head video with Biscuit Edit Kit effects.

usage: python3 engine/render.py timeline.json            # full render
       python3 engine/render.py timeline.json --stills 1.5,6,12   # preview frames -> preview.jpg

Works at 2160x3840 (vertical 4K). Other sizes are scaled to that first.
Your own videos/images go in `clips_dir`; nothing is downloaded.
"""
import sys, os, json, glob, html, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))
import effects as fx
from effects import W, H, PAD, put, cw, ch, card_img, cover, ease
from matte import Matte

FPS = 30
FL = 'accurate_rnd+full_chroma_int+full_chroma_inp+bitexact'
DEC_VF = f'scale={W}:{H}:in_color_matrix=bt709:in_range=tv:out_color_matrix=bt709:out_range=pc:flags={FL},format=bgr24'
ENC_VF = f'scale=in_color_matrix=bt709:in_range=pc:out_color_matrix=bt709:out_range=tv:flags={FL},format=yuv420p'
HERE = os.path.dirname(os.path.abspath(__file__))
CSS = open(os.path.join(HERE, 'sprites.css')).read().replace('{FONTS}', 'file://' + os.path.join(HERE, 'fonts'))
E = html.escape

# ------------------------------------------------------------ sprites (HTML -> transparent PNG at 2x)
class Sprites:
    def __init__(self, cache):
        from playwright.sync_api import sync_playwright
        self.cache = cache; os.makedirs(cache, exist_ok=True)
        self.p = sync_playwright().start(); self.b = self.p.chromium.launch()
        self.pg = self.b.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=2)
        self.pg.set_content(f'<html><head><style>{CSS}</style></head><body><div id="s"></div></body></html>')
    def make(self, name, inner):
        path = os.path.join(self.cache, name + '.png')
        self.pg.evaluate('h => document.getElementById("s").innerHTML = h', inner)
        self.pg.evaluate('document.fonts.ready'); self.pg.locator('#s').screenshot(path=path, omit_background=True)
        return cv2.imread(path, cv2.IMREAD_UNCHANGED)
    def close(self): self.b.close(); self.p.stop()

def load_clips(d):
    out = []
    for p in sorted(glob.glob(os.path.join(d, '*'))):
        if p.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')): im = cv2.imread(p)
        elif p.lower().endswith(('.mp4', '.mov', '.m4v')):
            b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '3', '-i', p, '-frames:v', '1', '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
            im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR) if b else None
        else: im = None
        if im is not None: out.append(im)
    return out

def grid_wall(clips, cols, rows, tw, th, gap, slot=None):
    wall = np.full((H, W, 3), 13, np.uint8); k = 0; rect = None
    x0 = (W - (cols * tw + (cols - 1) * gap)) // 2; y0 = (H - (rows * th + (rows - 1) * gap)) // 2
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * (tw + gap), y0 + r * (th + gap)
            if slot == (c, r): rect = (x, y, tw, th); continue
            im = cover(clips[k % len(clips)], tw, th); k += 1
            m = fx.rrect_mask(tw, th, 24).astype(np.float32)[..., None] / 255
            wall[y:y + th, x:x + tw] = (im * m + wall[y:y + th, x:x + tw] * (1 - m)).astype(np.uint8)
    return wall, rect

def build(effect, clips, S, i):
    """per-effect assets from params"""
    n, p = effect['name'].replace('-', ''), effect.get('params', {}); c = {'sp': {}}
    key = lambda s: f'e{i:02d}_{s}'
    imgs = lambda k, default: [cv2.imread(x) for x in p[k]] if k in p else default
    if n == 'bubbles':
        qs = p.get('questions', ['how do you edit like this?', 'what app do you use?', 'can you share your setup?'])
        for j, q in enumerate(qs[:6]): c['sp'][f'bub{j}'] = S.make(key(f'b{j}'), f'<div class="bub">{E(q)}</div>')
        c['n'] = min(6, len(qs))
    elif n == 'storycards':
        cards = []
        for j, card in enumerate(p.get('cards', [{'title': 'TIME', 'value': '30', 'unit': 'min'}, {'clip': 0}, {'title': 'Replies', 'lines': ['how?!', 'need this']}])):
            if 'clip' in card: cards.append(card_img(clips[card['clip'] % len(clips)], 520, 480, 40, 12)); continue
            if 'dm' in card:
                cards.append(S.make(key(f'dm{j}'), f'<div class="card q"><div class="h"><b></b>{E(card.get("header", "New message"))}</div><div class="t">{E(card["dm"])}</div></div>')); c['scale'] = .88; continue
            body = f'<div style="font:800 96px Inter;color:#111">{E(card["value"])}<span style="font-size:44px">{E(card.get("unit", ""))}</span></div>' if 'value' in card else \
                   '<div style="font:500 28px Inter;line-height:1.75">' + '<br>'.join(E(l) for l in card.get('lines', [])) + '</div>'
            cards.append(S.make(key(f'sc{j}'), f'<div class="card sc">{E(card.get("title", ""))}{body}</div>'))
        c['cards'] = cards
    elif n == 'zoomwall':
        c['wall'], c['wall_slot'] = grid_wall(clips, 4, 5, 486, 720, 30, slot=(1, 2))
        if p.get('label'): c['sp']['oneof'] = S.make(key('label'), f'<div class="big">{E(p["label"])}</div>')
    elif n == 'popout':
        c['sp']['pp_title'] = S.make(key('t'), f'<div class="paper-title">{p.get("title_html", "Before <i>after</i>")}</div>')
    elif n == 'splitview':
        txt = p.get('prompt', 'edit this in my style'); reply = p.get('reply', 'On it.')
        step = max(1, len(txt) // 40)
        for k in range(0, len(txt) + step, step):
            t = E(txt[:k]).replace('\n', '<br>'); done = k >= len(txt)
            c['sp'][f'cl{k:03d}'] = S.make(key(f'cl{k:03d}'), f'<div class="win"><div class="bar">● ● ●&nbsp;&nbsp;{E(p.get("app", "Claude"))}</div><div class="body"><div class="msg">{t}<span class="caret"></span></div>{f"<div class=reply>✳ {E(reply)}</div>" if done else ""}</div></div>')
        ks = sorted(int(k[2:]) for k in c['sp']); c['cl_keys'] = ks; c['cl_n'] = ks[-1]
    elif n == 'behindyou':
        c['wall2'], _ = grid_wall(clips[::-1], 3, 4, 680, 900, 24)
        if p.get('text'): c['sp']['foryou'] = S.make(key('t'), f'<div class="poster">{E(p["text"])}</div>')
    elif n == 'paperpage':
        lines = p.get('lines', [{'text': 'HOOK 1', 'mark': True}, {'text': 'step one · step two'}, {'text': 'HOOK 2', 'mark': True}])
        marks = [j for j, l in enumerate(lines) if l.get('mark')]
        for st in range(len(marks) + 1):
            on = set(marks[:st])
            body = '<br>'.join(f'<span class="{"hl" if j in on else ("dim" if not l.get("mark") else "")}">{E(l["text"])}</span>' for j, l in enumerate(lines))
            c['sp'][f'script{st}'] = S.make(key(f's{st}'), f'<div class="scr"><div class="kicker">{E(p.get("title", "SCRIPT"))}</div>{body}</div>')
        c['highlights'] = p.get('highlights', [1.0 + j for j in range(len(marks))])
    elif n == 'coverflow':
        c['sbcards'] = (imgs('images', clips) * 5)[:5]
    elif n == 'circlecut':
        c['sp']['cc_title'] = S.make(key('t'), f'<div class="kicker2">{E(p.get("label", "BEFORE I PRESS"))}</div>')
    elif n == 'deck':
        c['capcards'] = (imgs('images', clips) * 3)[:3]; c['pick_at'] = p.get('pick_at', .3)
    elif n == 'backdrop':
        rooms = imgs('rooms', clips[:3]); c['rooms'] = [cv2.GaussianBlur(cover(r), (0, 0), 5) for r in rooms]
        c['beats'] = p.get('beats', [0, .6, 1.0])
    elif n == 'droppile':
        c['pilecards'] = [card_img(im, 480, 850, 36, 12) for im in (imgs('images', clips) * 3)[:3]]
    elif n == 'glasspanels':
        t1, t2 = E(p.get('title', '✳ Claude')), E(p.get('text', 'Your video is ready.')).replace('\n', '<br>')
        c['sp']['glass0'] = S.make(key('g0'), f'<div class="glass">{t1}<div class="gt">{t2}</div></div>')
        c['sp']['glass1'] = S.make(key('g1'), f'<div class="glass">{t1}<div class="gt">{t2}</div><div class="gy"><span>{E(p.get("reply", "yes"))}</span></div></div>')
        c['reply_at'] = p.get('reply_at', .5)
    elif n == 'threecuts':
        styles = ["font:900 56px Inter;letter-spacing:-1px;color:#FFE14D;text-transform:uppercase", 'font:600 42px Inter;color:#fff', "font:400 italic 58px IS;color:#fff"]
        for j, l in enumerate(p.get('labels', ['BIG TITLE', 'plain', 'soft serif'])[:3]):
            c['sp'][f'tc{j}'] = S.make(key(f'tc{j}'), f'<div class="tclabel" style="{styles[j]}">{E(l)}</div>')
        c['beats'] = p.get('beats', [.3, .9, 1.5])
    elif n == 'tierlist':
        c['sp']['tier'] = S.make(key('tier'), '<div class="tier">' + ''.join(f'<div class="tl" style="top:{25 + j * 132}px;background:{col}">{t}</div>' for j, (t, col) in enumerate([('S', '#FF6B6B'), ('A', '#FFA94D'), ('B', '#FFD43B'), ('C', '#69DB7C')])) + '</div>')
        items = []
        for j, it in enumerate(p.get('items', [{'text': 'item', 'tier': 'S', 'at': .5}])):
            c['sp'][f'it{j}'] = S.make(key(f'it{j}'), f'<div class="chip">{E(it["text"])}</div>')
            items.append((f'it{j}', 'SABC'.index(it['tier']), it.get('at', .5 + j * .5)))
        c['items'] = items
    elif n == 'orbit':
        c['orbit'] = [card_img(im, 300, 533, 28, 8) for im in clips[:6]]
        if p.get('card'): c['sp']['skill'] = S.make(key('card'), f'<div class="card pill">{p["card"]}</div>')
    elif n == 'pickone':
        six = imgs('images', clips)[:6]; c['six'] = six; c['pick'] = p.get('pick', min(2, len(six) - 1)); c['pick_at'] = p.get('pick_at', .3)
    elif n == 'take':
        c['sp']['rec'] = S.make(key('rec'), f'<div class="rec"><i></i>{E(p.get("rec", "REC"))}</div>')
        lab, num, done = E(p.get('label', 'TAKE')), E(str(p.get('take', 1))), E(p.get('done', 'one take'))
        c['sp']['slate0'] = S.make(key('s0'), f'<div class="card slate"><small>{lab}</small>{num}</div>')
        c['sp']['slate1'] = S.make(key('s1'), f'<div class="card slate"><small>{lab}</small>{num} <span style="color:#1E8A4C">✓ {done}</span></div>')
        c['tick_at'] = p.get('tick_at', .96)
    elif n == 'sendclip':
        app, file, msg = E(p.get('app', '✳ Claude')), E(p.get('file', '🎬 clip.mp4')), E(p.get('message', 'edit this in my style'))
        hd = f'<div style="font:600 30px Inter;color:#d97757;margin-bottom:16px">{app}</div>'
        c['sp']['chat0'] = S.make(key('c0'), f'<div class="card chat">{hd}<div class="in"><span>{E(p.get("placeholder", "Drop your clip here"))}</span><span>↑</span></div></div>')
        c['sp']['chat1'] = S.make(key('c1'), f'<div class="card chat">{hd}<div class="file">{file}</div><div class="in"><span>{msg}</span><span style="color:#d97757">↑</span></div></div>')
        src = imgs('images', clips)[0]; c['clipcard'] = card_img(src, 420, 746, 34, 10)
    elif n == 'layers':
        import math, base64
        labels = p.get('labels', ['GRAPHICS', 'SOUND', 'CUTS']); notes = p.get('notes', ['', 'pop · whoosh · chime', 'pauses removed'])
        shot = imgs('images', clips)[0]; ok, buf = cv2.imencode('.jpg', shot); uri = 'data:image/jpeg;base64,' + base64.b64encode(buf).decode()
        bars = ''.join(f'<div style="display:inline-block;width:12px;margin:0 3px;height:{int(30 + 200 * abs(math.sin(i * .7) * math.sin(i * .23)))}px;background:#9EE6FF;border-radius:6px;vertical-align:middle"></div>' for i in range(30))
        clipsrow = ''.join(f'<div style="display:inline-block;width:{w}px;height:90px;margin-right:8px;border-radius:12px;background:{col}"></div>' for w, col in [(130, '#F4B38A'), (90, '#9EE6FF'), (150, '#C9A7FF'), (60, '#F4B38A')])
        bodies = [f'<img src="{uri}" style="width:464px;height:520px;object-fit:cover;margin-top:18px;border-radius:16px">',
                  f'<div style="height:420px;display:flex;align-items:center;margin-top:20px">{bars}</div>',
                  f'<div style="margin-top:120px;white-space:nowrap">{clipsrow}</div><div style="font:800 110px Inter;margin-top:60px">✂</div>']
        for j in range(3):
            note = f'<div style="font:500 30px Inter;color:#ccc">{E(notes[j])}</div>' if notes[j] else ''
            c['sp'][f'lay{j}'] = S.make(key(f'l{j}'), f'<div class="lay"><div class="k">{E(labels[j])}</div>{bodies[j]}{note}</div>')
        c['beats'] = p.get('beats', [.88, 1.84, 2.56])
    elif n == 'feedback':
        me = f'<div style="text-align:right"><span class="me">{E(p.get("message", "less blur, my arms look blurry"))}</span></div>'
        c['sp']['fb0'] = S.make(key('f0'), f'<div class="card chat">{me}</div>')
        c['sp']['fb1'] = S.make(key('f1'), f'<div class="card chat">{me}<div><span class="cl">✳ {E(p.get("reply", "Fixed. Your arms stay sharp now."))}</span></div></div>')
        c['reply_at'] = p.get('reply_at', 1.6)
    elif n == 'skillcard':
        rows = p.get('rows', ['light blur ✓', 'arms stay sharp ✓', 'saved for next time ✓'])
        for k in range(len(rows) + 1):
            c['sp'][f'sk{k}'] = S.make(key(f'k{k}'), '<div class="card sk"><span style="background:#222;color:#fff;border-radius:12px;padding:6px 14px;font:800 28px Inter;margin-right:14px">SKILL</span>' + E(p.get('skill', 'my-video-skill')) + '<span style="color:#1E8A4C;margin-left:12px">● updated</span>' + ''.join(f'<div class="row">{E(x)}</div>' for x in rows[:k]) + '</div>')
        c['ticks'] = p.get('ticks', [.5 + .4 * i for i in range(len(rows))])
    return c

def main():
    tl = json.load(open(sys.argv[1])); base = os.path.dirname(os.path.abspath(sys.argv[1]))
    os.chdir(base)
    clips = load_clips(tl.get('clips_dir', 'clips'))
    if not clips: sys.exit('put a few of your own videos or screenshots in clips_dir first')
    S = Sprites(tl.get('cache', '.kit_cache'))
    eff = sorted(tl['effects'], key=lambda e: e['start'])
    ctxs = [build(e, clips, S, i) for i, e in enumerate(eff)]
    caps = []
    for i, cp in enumerate(tl.get('captions', [])):
        inner = f'<div class="cap"><span class="sm">{E(cp["small"])}</span><span class="bg">{E(cp["text"])}</span></div>' if cp.get('small') else f'<div class="cap">{E(cp["text"])}</div>'
        caps.append((cp['start'], cp['end'], S.make(f'cap{i:02d}', inner), cp.get('y')))
    S.close()
    cap_y = tl.get('caption_y', 2600)
    matte = Matte()

    def frame(f, t, state):
        m_small, M = matte(f, state)
        e = matte.soft_background(f, m_small) if tl.get('background_blur', True) else f.copy()
        o = e
        for ef, c in zip(eff, ctxs):
            if ef['start'] <= t < ef['end']:
                o = getattr(fx, 'fx_' + ef['name'].replace('-', ''))(e, M, t - ef['start'], ef['end'] - ef['start'], c); break
        for t0, t1, im, y in caps:
            if t0 - .02 <= t < t1:
                k = ease((t - t0 + .02) / .14)
                put(o, im, (W - cw(im)) / 2, (y or cap_y) + 24 * (1 - k), k, min(1, 1800 / cw(im)))
        return o

    src = tl['video']
    if '--stills' in sys.argv:
        ims = []
        for t in map(float, sys.argv[sys.argv.index('--stills') + 1].split(',')):
            b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', DEC_VF, '-f', 'rawvideo', '-'], capture_output=True).stdout
            o = frame(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(), t, {})
            ims.append(cv2.resize(o, (360, 640)))
        cv2.imwrite('preview.jpg', np.hstack(ims)); print('preview.jpg'); return
    out = tl.get('out', 'out.mp4'); tmp = out + '.video.mp4'
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', DEC_VF, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', ENC_VF,
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', tmp], stdin=subprocess.PIPE)
    state = {}; i = 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        enc.stdin.write(np.ascontiguousarray(frame(np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(), i / FPS, state)).tobytes()); i += 1
        if i % 60 == 0: print(f'{i / FPS:.1f}s', flush=True)
    enc.stdin.close(); enc.wait(); dec.wait()
    audio = ['-i', tl['sfx'], '-filter_complex', '[1:a]aresample=48000[a0];[a0][2:a]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]', '-map', '0:v', '-map', '[a]'] if tl.get('sfx') else ['-map', '0:v', '-map', '1:a?']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-i', src] + audio + ['-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], check=True)
    os.remove(tmp); print('done ->', out)

if __name__ == '__main__': main()
