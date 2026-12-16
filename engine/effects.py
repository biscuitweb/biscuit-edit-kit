"""Biscuit Edit Kit: 15 effects on talking-head footage (4K, BGR uint8).
Every effect: fx_name(f, M, t, d, ctx) -> frame
  f = current frame (already lightly background-blurred), M = person matte (H,W float 0..1),
  t = seconds since the effect started, d = effect duration, ctx = dict of assets/helpers."""
import numpy as np, cv2, glob, math
W, H = 2160, 3840
PAD = 80

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_io(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def back(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def put(base, img, x, y, alpha=1.0, scale=1.0, pad=PAD):
    """paste BGRA sprite; (x,y)=top-left of content (sprite padding removed); scale about centre"""
    if img is None or alpha <= .003: return base
    h0, w0 = img.shape[:2]
    if abs(scale - 1) > 1e-3:
        nw, nh = max(2, int(w0 * scale)), max(2, int(h0 * scale))
        im = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        cx, cy = x - pad + w0 / 2, y - pad + h0 / 2; X, Y = int(cx - nw / 2), int(cy - nh / 2)
    else:
        im = img; X, Y = int(x - pad), int(y - pad); nw, nh = w0, h0
    BH, BW = base.shape[:2]
    X0, Y0, X1, Y1 = max(X, 0), max(Y, 0), min(X + nw, BW), min(Y + nh, BH)
    if X1 <= X0 or Y1 <= Y0: return base
    s = im[Y0 - Y:Y1 - Y, X0 - X:X1 - X]
    if s.shape[2] == 3: s = np.dstack([s, np.full(s.shape[:2], 255, np.uint8)])
    a = s[..., 3:4].astype(np.float32) / 255 * alpha
    r = base[Y0:Y1, X0:X1, :3].astype(np.float32)
    base[Y0:Y1, X0:X1, :3] = (s[..., :3] * a + r * (1 - a) + .5).astype(np.uint8)
    if base.shape[2] == 4: base[Y0:Y1, X0:X1, 3] = np.maximum(base[Y0:Y1, X0:X1, 3], (a[..., 0] * 255).astype(np.uint8))
    return base

def cw(img): return img.shape[1] - 2 * PAD
def ch(img): return img.shape[0] - 2 * PAD

def rrect_mask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for c in [(r, r), (w - r, r), (r, h - r), (w - r, h - r)]: cv2.circle(m, c, r, 255, -1, cv2.LINE_AA)
    return m

def card_img(img, w, h, r=40, border=10, shadow=True):
    """image -> BGRA rounded card (with white border + soft shadow) incl. PAD padding"""
    ih, iw = img.shape[:2]; s = max(w / iw, h / ih)
    im = cv2.resize(img, (int(iw * s + 1), int(ih * s + 1)), interpolation=cv2.INTER_AREA)
    y0 = (im.shape[0] - h) // 2; x0 = (im.shape[1] - w) // 2; im = im[y0:y0 + h, x0:x0 + w]
    if border: im = cv2.copyMakeBorder(im, border, border, border, border, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    hh, ww = im.shape[:2]; m = rrect_mask(ww, hh, r)
    out = np.zeros((hh + 2 * PAD, ww + 2 * PAD, 4), np.uint8)
    if shadow:
        sh = np.zeros(out.shape[:2], np.float32); sh[PAD + 24:PAD + 24 + hh, PAD:PAD + ww] = m / 255.
        out[..., 3] = (cv2.GaussianBlur(sh, (0, 0), 26) * 110).astype(np.uint8)
    a = m / 255.
    reg = out[PAD:PAD + hh, PAD:PAD + ww]
    reg[..., :3] = (im * a[..., None]).astype(np.uint8)
    reg[..., 3] = np.maximum(reg[..., 3], m)
    # un-premultiply shadow-only area colour (black) is fine
    return out

def paste_rect(base, img, x, y, w, h, r=40, alpha=1.0):
    """paste a BGR image into rounded rect (no border)"""
    im = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    m = rrect_mask(w, h, r).astype(np.float32)[..., None] / 255 * alpha
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if X1 <= X0 or Y1 <= Y0: return base
    s = im[Y0 - y:Y1 - y, X0 - x:X1 - x]; mm = m[Y0 - y:Y1 - y, X0 - x:X1 - x]
    base[Y0:Y1, X0:X1] = (s * mm + base[Y0:Y1, X0:X1] * (1 - mm)).astype(np.uint8)
    return base

def over_person(bg, f, M, desk_y=None, feather=160):
    """person (matte) on top of bg; below desk_y keep the original frame (desk, laptop)"""
    A = M.copy()
    if desk_y is not None:
        g = np.clip((np.arange(H, dtype=np.float32) - desk_y) / feather, 0, 1)[:, None]
        A = np.maximum(A, g)
    A3 = A[..., None]
    return (f * A3 + bg * (1 - A3)).astype(np.uint8)

def cover(img, w=W, h=H):
    ih, iw = img.shape[:2]; s = max(w / iw, h / ih)
    im = cv2.resize(img, (int(iw * s + 1), int(ih * s + 1)), interpolation=cv2.INTER_LINEAR)
    y0 = (im.shape[0] - h) // 2; x0 = (im.shape[1] - w) // 2
    return im[y0:y0 + h, x0:x0 + w]

PAPER = (231, 237, 241)  # BGR of #F1EDE7

# ---------------------------------------------------------------- effects
def fx_bubbles(f, M, t, d, c):
    pos = [(80, 100), (1200, 300), (1480, 860), (180, 3000), (1040, 3320), (120, 600)]
    for i in range(c.get('n', 5)):
        x, y = pos[i % len(pos)]
        k = (t - .12 - i * .3) / .25; a = min(1, max(0, k)) * min(1, (d - t) / .2)
        im = c['sp'][f'bub{i}']; x = min(x, W - cw(im) - 150)
        if a > 0: put(f, im, x, y, a, .8 + .2 * back(k))
    return f

def fx_storycards(f, M, t, d, c):
    cards = c['cards']
    xs = [130, 760, 1390][:len(cards)]
    for i, im in enumerate(cards):
        k = ease((t - i * .15) / .35); out = ease((t - (d - .3)) / .3)
        y = 170 - 400 * (1 - k) - 500 * out
        put(f, im, xs[i], y, min(1, k * 1.5) * (1 - out), c.get('scale', 1.0))
    return f

def fx_zoomwall(f, M, t, d, c):
    wall = c['wall']; R = c['wall_slot']  # x,y,w,h
    if t < .5: e = ease_io(t / .5)
    elif t > d - .45: e = 1 - ease_io((t - (d - .45)) / .45)
    else: e = 1.0
    world = wall.copy()
    x, y, w, h = R; world[y:y + h, x:x + w] = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
    cv2.rectangle(world, (x - 6, y - 6), (x + w + 6, y + h + 6), (255, 230, 158), 12)
    s0 = W / w  # zoom when slot fills screen
    s = math.exp(math.log(s0) * (1 - e))
    cx, cy = x + w / 2, y + h / 2
    M_ = np.float32([[s, 0, W / 2 - s * cx * (1 - e) - s * (W / 2) * e / s * 0 - (s * cx - W / 2) * (1 - e) * 0], [0, s, 0]])
    # camera: interpolate centre from slot centre (zoomed in) to screen centre (zoomed out)
    ccx = cx * (1 - e) + W / 2 * e; ccy = cy * (1 - e) + H / 2 * e
    A = np.float32([[s, 0, W / 2 - s * ccx], [0, s, H / 2 - s * ccy]])
    out = cv2.warpAffine(world, A, (W, H), flags=cv2.INTER_LINEAR, borderValue=(13, 13, 13))
    if e > .9 and 'oneof' in c['sp']: put(out, c['sp']['oneof'], (W - cw(c['sp']['oneof'])) / 2, 1500, (e - .9) * 10)
    return out

def fx_popout(f, M, t, d, c):
    k = ease(t / .35); ko = ease((t - (d - .25)) / .25); k = k * (1 - ko)
    x0, y0, x1, y1 = 180, 1240, 1980, 3600
    X0, Y0, X1, Y1 = int(x0 * k), int(y0 * k), int(W - (W - x1) * k), int(H - (H - y1) * k)
    out = np.empty_like(f); out[:] = PAPER
    r = int(100 * k) + 1
    m = np.zeros((H, W), np.float32); mm = rrect_mask(X1 - X0, Y1 - Y0, r).astype(np.float32) / 255
    m[Y0:Y1, X0:X1] = mm
    # head breaks the frame: person above the window top
    pm = M.copy(); pm[Y0:, :] = 0; pm[:, :X0] *= 0; m = np.maximum(m, pm * (k > .05))
    m3 = m[..., None]; out = (f * m3 + out * (1 - m3)).astype(np.uint8)
    put(out, c['sp']['pp_title'], (W - cw(c['sp']['pp_title'])) / 2, 150 - 300 * (1 - k), k)
    return out

def split(f, off, color=PAPER):
    off = int(off); out = np.empty_like(f); out[:] = color
    if off < H: out[off:] = f[:H - off]
    g = 200; y0, y1 = off, min(off + g, H)
    if y1 > y0:
        a = np.linspace(0, 1, y1 - y0)[:, None, None]
        out[y0:y1] = (np.array(color, np.float32) * (1 - a) + out[y0:y1] * a).astype(np.uint8)
    return out

def fx_splitview(f, M, t, d, c):
    k = ease(t / .35) * (1 - ease((t - (d - .25)) / .25))
    out = split(f, 1400 * k)
    n = int(min(c['cl_n'], max(0, (t - .3) / 1.0 * c['cl_n'])))
    keys = c.get('cl_keys') or [k for k in range(0, c['cl_n'] + 1, 2)]
    n = max(k for k in keys if k <= n) if any(k <= n for k in keys) else keys[0]
    im = c['sp'][f'cl{n:03d}']
    put(out, im, (W - cw(im)) / 2, 170 - 1500 * (1 - k), 1)
    return out

def fx_behindyou(f, M, t, d, c):
    k = ease(t / .3) * (1 - ease((t - (d - .2)) / .2))
    wall = c['wall2']
    bg = (wall * k + f * (1 - k)).astype(np.uint8)
    out = over_person(bg, f, M, desk_y=2440)
    kk = back((t - .35) / .3)
    if t > .35 and 'foryou' in c['sp']: put(out, c['sp']['foryou'], (W - cw(c['sp']['foryou'])) / 2, 1850, min(1, (t - .35) / .15) * (1 - ease((t - (d - .2)) / .2)), .7 + .3 * kk)
    return out

def fx_paperpage(f, M, t, d, c):
    k = ease(t / .35) * (1 - ease((t - (d - .25)) / .25))
    out = np.empty_like(f); out[:] = PAPER
    # window: frame scaled .82 inside rounded rect
    x0, y0, w, h = 180, 1480, 1800, 2160
    s = .9; fw, fh = int(W * s), int(H * s)
    small = cv2.resize(f, (fw, fh), interpolation=cv2.INTER_AREA)
    ox, oy = (fw - w) // 2, 300
    crop = small[oy:oy + h, ox:ox + w]
    # interpolate from full frame to window
    X0 = int(x0 * k); Y0 = int(y0 * k); X1 = int(W - (W - (x0 + w)) * k); Y1 = int(H - (H - (y0 + h)) * k)
    if k < .999:
        full = f; win = cv2.resize(crop, (X1 - X0, Y1 - Y0))
        blend = cv2.resize(full[int(oy / s * k):, :], (X1 - X0, Y1 - Y0)) if False else win
        out = paste_rect(out, crop, X0, Y0, X1 - X0, Y1 - Y0, max(2, int(90 * k)))
    else:
        out = paste_rect(out, crop, x0, y0, w, h, 90)
    hl = c.get('highlights', [2.4, 3.6]); st = sum(1 for h in hl if t >= h)
    im = c['sp'][f'script{st}']; put(out, im, 180, 180 - 300 * (1 - k), k)
    return out

def fx_coverflow(f, M, t, d, c):
    k = ease(t / .4) * (1 - ease((t - (d - .3)) / .3))
    slide = 700 * (1 - ease_io(t / 1.3))
    bg = f.copy()
    cards = c['sbcards']
    base_x = [-260, 300, 1080, 1860, 2420]
    for i in [0, 4, 1, 3, 2]:
        cx = base_x[i] + slide; dist = (cx - W / 2) / 800
        w = int(600 * (1 - .12 * abs(dist))); h = int(w * 16 / 9)
        im = cards[i]; im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        im = cv2.copyMakeBorder(im, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        hh, ww = im.shape[:2]; sk = .1 * max(-1, min(1, dist))
        src = np.float32([[0, 0], [ww, 0], [ww, hh], [0, hh]])
        top = 430 + abs(dist) * 40
        L = cx - ww / 2; Rr = cx + ww / 2
        dst = np.float32([[L, top + (hh * sk if sk > 0 else 0)], [Rr, top + (-hh * sk if sk < 0 else 0)], [Rr, top + hh - (-hh * sk if sk < 0 else 0)], [L, top + hh - (hh * sk if sk > 0 else 0)]])
        P = cv2.getPerspectiveTransform(src, dst)
        warped = cv2.warpPerspective(im, P, (W, H)); mask = cv2.warpPerspective(np.full((hh, ww), 255, np.uint8), P, (W, H)).astype(np.float32)[..., None] / 255 * k
        bg = (warped * mask + bg * (1 - mask)).astype(np.uint8)
    return over_person(bg, f, M, desk_y=2500)

def fx_circlecut(f, M, t, d, c):
    k = ease(t / .35) * (1 - ease((t - (d - .25)) / .25))
    out = split(f, 1400 * k, (76, 201, 242))
    yo = -1500 * (1 - k)
    cx, cy, R = W // 2, int(640 + yo), 400
    cv2.circle(out, (cx, cy), R + 28, (34, 34, 34), -1, cv2.LINE_AA); cv2.circle(out, (cx, cy), R, (17, 17, 17), -1, cv2.LINE_AA)
    pulse = .5 + .5 * math.sin(t * 9) if t > .44 else 0
    cv2.circle(out, (cx, cy), int(190 + 30 * pulse), (255, 255, 255), 8, cv2.LINE_AA) if t > .44 else None
    cv2.circle(out, (cx, cy), 175, (77, 72, 229), -1, cv2.LINE_AA)
    put(out, c['sp']['cc_title'], 120, 120 + yo, k)
    return out

def fx_deck(f, M, t, d, c):
    out = f
    cards = c['capcards']
    e = ease((t - c.get('pick_at', .3)) / .45)
    a = min(1, t / .2) * (1 - ease((t - (d - .25)) / .25))
    # positions (x,y,w,h) before -> after pick
    pre = [(760, 220, 380, 600), (1170, 220, 380, 600), (1580, 220, 380, 600)]
    post = [(720, 420, 320, 500), (1080, 120, 540, 840), (1660, 420, 320, 500)]
    for i in [0, 2, 1]:
        x = pre[i][0] + (post[i][0] - pre[i][0]) * e; y = pre[i][1] + (post[i][1] - pre[i][1]) * e
        w = int(pre[i][2] + (post[i][2] - pre[i][2]) * e); h = int(pre[i][3] + (post[i][3] - pre[i][3]) * e)
        im = card_img(cards[i], w, h, 34, 8)
        if i == 1 and e > .5:
            cv2.rectangle(im, (PAD - 4, PAD - 4), (PAD + w + 20, PAD + h + 20), (255, 230, 158, 255), 10)
        put(out, im, x, y, a)
    return out

def fx_backdrop(f, M, t, d, c):
    rooms = c['rooms']; beats = c.get('beats', [0, .7, .96])[:len(rooms)]
    j = max(i for i, b in enumerate(beats) if t >= b)
    bg = rooms[j]
    k = ease(t / .2) * (1 - ease((t - (d - .15)) / .15))
    bg = (bg * k + f * (1 - k)).astype(np.uint8)
    return over_person(bg, f, M, desk_y=2440)

def fx_droppile(f, M, t, d, c):
    out = f
    for i, (x, y) in enumerate([(300, 2900), (860, 2840), (1400, 2920)][:len(c['pilecards'])]):
        tt = t - i * .2
        if tt <= 0: continue
        k = min(1, tt / .28); yy = y - 1800 * (1 - k * k) + (25 * math.sin(min(1, (tt - .28) / .15) * math.pi) if tt > .28 else 0)
        a = 1 - ease((t - (d - .15)) / .15)
        put(out, c['pilecards'][i], x, yy, a)
    return out

def frost(f, x, y, w, h, r=60):
    w = min(w, W - x); h = min(h, H - y)
    if w < 16 or h < 16: return f
    q = cv2.resize(f[y:y + h, x:x + w], (w // 8, h // 8)); q = cv2.GaussianBlur(q, (0, 0), 4)
    q = cv2.resize(q, (w, h)); q = cv2.addWeighted(q, .82, np.full_like(q, 255), .18, 0)
    m = rrect_mask(w, h, r).astype(np.float32)[..., None] / 255
    f[y:y + h, x:x + w] = (q * m + f[y:y + h, x:x + w] * (1 - m)).astype(np.uint8)
    return f

def fx_glasspanels(f, M, t, d, c):
    k = ease(t / .3) * (1 - ease((t - (d - .2)) / .2))
    out = f
    if k > .02:
        x, y, w, h = 1300, 560, 800, 1040
        x = int(x + 300 * (1 - k))
        g = out.copy(); g = frost(g, x, y, w, h)
        out = cv2.addWeighted(g, k, out, 1 - k, 0)
        put(out, c['sp']['glass1' if t > c.get('reply_at', .48) else 'glass0'], x, y, k)
    return out

def fx_threecuts(f, M, t, d, c):
    out = f.copy()
    small = None
    beats = c.get('beats', [.88, 1.84, 2.56])
    for i in range(3):
        if t < beats[i] - .1: continue
        k = back((t - beats[i] + .1) / .3); a = min(1, (t - beats[i] + .1) / .12) * (1 - ease((t - (d - .2)) / .2))
        x, y, w, h = 150 + i * 640, 2640, 580, 1030
        im = card_img(f[0:H, :], w - 20, h - 20, 40, 10)
        im = put(im, c['sp'][f'tc{i}'], (im.shape[1] - cw(c['sp'][f'tc{i}'])) / 2, im.shape[0] - PAD - 260, 1, .9)
        put(out, im, x, y, a, .85 + .15 * k)
    return out

def fx_tierlist(f, M, t, d, c):
    a = ease(t / .25) * (1 - ease((t - (d - .2)) / .2))
    out = f
    put(out, c['sp']['tier'], 220, 2600, a)
    rows = [2600 + 25 + i * 264 for i in range(4)]
    for name, r, t0 in c['items']:
        if t < t0: continue
        k = ease((t - t0) / .3)
        put(out, c['sp'][name], 560, rows[r] + 50 - 300 * (1 - k), a * min(1, (t - t0) / .1))
    return out

def fx_orbit(f, M, t, d, c):
    a = ease(t / .4)
    thumbs = c['orbit']; n = len(thumbs)
    cx, cy, rx, ry = W / 2, 1050, 900, 170
    front = f.copy(); behind = f.copy()
    items = []
    for i in range(n):
        ang = t * 1.1 + i * 2 * math.pi / n
        z = math.sin(ang); x = cx + rx * math.cos(ang); y = cy + ry * z
        sc = .75 + .25 * (z + 1) / 2
        items.append((z, x, y, sc, i))
    for z, x, y, sc, i in sorted(items):
        w = int(300 * sc); h = int(w * 16 / 9)
        im = thumbs[i]
        tgt = behind if z < 0 else front
        put(tgt, im, x - w / 2, y - h / 2, a, sc * 300 / cw(im))
    out = over_person(behind, f, M)
    # front ones over person
    diff = np.any(front != f, axis=2)
    out[diff] = front[diff]
    if 'skill' in c['sp']: put(out, c['sp']['skill'], (W - cw(c['sp']['skill'])) / 2, 2900, ease((t - .6) / .3))
    return out


# ---- v2 effects (word-matched, from the DMs video)
def fx_pickone(f, M, t, d, c):
    out = f; cards = c['six']; pick = c.get('pick', 2)
    a = min(1, t / .25) * (1 - ease((t - (d - .25)) / .25))
    e = ease((t - c.get('pick_at', .3)) / .45)
    for i in [j for j in range(len(cards)) if j != pick] + [pick]:
        x0, y0, w0, h0 = 105 + i * 330, 90, 300, 440
        if i == pick: x1, y1, w1, h1 = 1420, 300, 600, 880; al = a
        else: x1, y1, w1, h1 = x0, y0 - 60, w0, h0; al = a * (1 - .75 * e)
        x = x0 + (x1 - x0) * e; y = y0 + (y1 - y0) * e; w = int(w0 + (w1 - w0) * e); h = int(h0 + (h1 - h0) * e)
        im = card_img(cards[i], w, h, 26, 6)
        if i == pick and e > .5: cv2.rectangle(im, (PAD - 4, PAD - 4), (PAD + w + 16, PAD + h + 16), (255, 230, 158, 255), 10)
        put(out, im, x, y, al)
    return out

def fx_take(f, M, t, d, c):
    a = min(1, t / .2) * (1 - ease((t - (d - .2)) / .2))
    blink = 1 if int(t * 3) % 2 == 0 else .55
    put(f, c['sp']['rec'], 140, 240, a * blink)
    k = back(t / .3)
    sl = c['sp']['slate1' if t > c.get('tick_at', .96) else 'slate0']; put(f, sl, W - cw(sl) + PAD - 150, 220, a, .8 + .2 * k)
    return f

def fx_sendclip(f, M, t, d, c):
    a = min(1, t / .15) * (1 - ease((t - (d - .15)) / .15))
    chat = c['sp']['chat1' if t > .5 else 'chat0']
    put(f, chat, (W - cw(chat)) / 2, 2900, a)
    if t < .55:
        k = min(1, t / .45); y = 1300 + 1600 * k * k
        put(f, c['clipcard'], 860, y, a * (1 - max(0, (t - .42) / .13)), 1 - .5 * k)
    return f

def fx_layers(f, M, t, d, c):
    beats = c.get('beats', [.88, 1.84, 2.56])
    for i in range(3):
        if t < beats[i] - .1: continue
        k = back((t - beats[i] + .1) / .3); a = min(1, (t - beats[i] + .1) / .12) * (1 - ease((t - (d - .2)) / .2))
        im = c['sp'][f'lay{i}']; s = .58
        put(f, im, 150 + i * 640 - cw(im) * (1 - s) / 2, 2700 - ch(im) * (1 - s) / 2, a, s * (.85 + .15 * k))
    return f

def fx_feedback(f, M, t, d, c):
    a = min(1, (t - .4) / .15) * (1 - ease((t - (d - .2)) / .2))
    ra = c.get('reply_at', 1.6)
    if t > .4: put(f, c['sp']['fb1' if t > ra else 'fb0'], (W - cw(c['sp']['fb0'])) / 2, 2860, a)
    return f

def fx_skillcard(f, M, t, d, c):
    k = sum(t >= x for x in c.get('ticks', [.5, .9, 1.3]))
    im = c['sp'][f'sk{k}']; a = ease(t / .3)
    put(f, im, (W - cw(im)) / 2, 2820, a, .9 + .1 * back(t / .35))
    return f

