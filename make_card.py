# -*- coding: utf-8 -*-
"""名片印刷檔產生器（macOS）

成品 90x54 mm，四邊出血 3 mm（文件 96x60 mm），PDF 已設 TrimBox。
文字全部轉成外框（向量路徑），印刷廠不需要字型。

用法：
    python3 make_card.py              # 產生 people.json 裡所有人
    python3 make_card.py 王小明        # 只產生指定的人（people.json 的「檔名」）
    python3 make_card.py --config my.json --people my_people.json

輸出在 output/：
    名片_<檔名>.pdf    第 1 頁正面、第 2 頁背面（送印用）
    正面.svg、背面_<檔名>.svg（可用 Illustrator 修改）
    名片_預覽.jpg      正面＋所有人背面的預覽
"""
import os, sys, glob, json, argparse
from fontTools.ttLib import TTCollection, TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, B = 90.0, 54.0, 3.0          # 成品寬高、出血 (mm)
DW, DH = W + 2 * B, H + 2 * B      # 文件尺寸
PT = 25.4 / 72

# ---------------- 字型 ----------------
def _find_pingfang():
    # 蘋方是 macOS 下載式字型，每台 Mac 的資料夾編號不同，用搜尋的
    hits = sorted(glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*.asset/AssetData/PingFang.ttc'))
    return hits[-1] if hits else None

PINGFANG = _find_pingfang()
# key: (字型檔, TTC 裡第幾個字型)；可在 config.json 的 "fonts" 覆寫
FONTS = {
    'tc_reg':   (PINGFANG, 2),
    'tc_med':   (PINGFANG, 6),
    'tc_semi':  (PINGFANG, 10),
    'futura':   ('/System/Library/Fonts/Supplemental/Futura.ttc', 0),
    'av_light': ('/System/Library/Fonts/Avenir.ttc', 6),
    'av_book':  ('/System/Library/Fonts/Avenir.ttc', 0),
    'avn_demi': ('/System/Library/Fonts/Avenir Next.ttc', 2),
}
_cache = {}

def font(key):
    if key not in _cache:
        p, i = FONTS[key]
        if not p or not os.path.exists(p):
            if key.startswith('tc_') and not PINGFANG:
                sys.exit('找不到蘋方字型：請在「字體簿」搜尋 PingFang TC 並下載後再執行')
            sys.exit(f'找不到字型 {key}：{p}（可在 config.json 的 "fonts" 指定）')
        _cache[key] = TTCollection(p).fonts[i] if p.lower().endswith('.ttc') else TTFont(p)
    return _cache[key]

def text_path(s, x, y, size, fkey, track=0.0, mixed=None):
    """回傳 (SVG path d, 結尾 x)。x,y = 基線起點 (mm, 成品座標)；size = 字級 (mm)；
    track = 字距 (em)；mixed = 給 ASCII 用的另一個字型 key（中英混排）。"""
    ds, cx = [], x
    for ch in s:
        f = font(mixed if (mixed and ord(ch) < 128) else fkey)
        sc = size / f['head'].unitsPerEm
        gs, gname = f.getGlyphSet(), f.getBestCmap().get(ord(ch))
        if gname is None:
            continue
        if ch != ' ':
            pen = SVGPathPen(gs)
            gs[gname].draw(TransformPen(pen, (sc, 0, 0, -sc, cx + B, y + B)))
            if pen.getCommands():
                ds.append(pen.getCommands())
        cx += f['hmtx'][gname][0] * sc + track * size
    return ' '.join(ds), cx - track * size

def width(s, size, fkey, track=0.0, mixed=None):
    return text_path(s, 0, 0, size, fkey, track, mixed)[1]

# ---------------- 設定 ----------------
DEFAULT = {
    "front": {
        "title": "範例設計",
        "subtitles": ["範例營造有限公司", "範例建築師事務所", "範例室內裝修設計有限公司"],
        "brand": "EXAMPLE STUDIO",
        "brand_width_mm": 31.6,
        "base": ["#365ee1", "#b6c0ca"],
        "glows": [
            [25.39, 8.23, 80.0, 36.49, 15.6, "#fff8db", 0.897],
            [-8.99, 9.73, 42.07, 11.12, 41.4, "#7cbcb3", 0.738],
            [46.88, 21.5, 37.38, 21.2, -60.2, "#5346c8", 0.474],
            [67.08, 53.91, 25.34, 32.4, -71.9, "#e6e3e8", 1.0],
            [99.16, 41.14, 80.0, 12.1, 30.9, "#00adf2", 0.216],
            [106.46, 14.72, 36.19, 59.31, -82.7, "#42509d", 1.0],
            [-7.48, 36.7, 32.44, 22.3, 26.8, "#4b5c97", 1.0],
            [64.87, 35.38, 18.0, 28.91, -78.1, "#d8dadb", 0.552],
            [70.17, 11.53, 33.58, 16.69, 45.2, "#0033fa", 0.246]
        ],
        "veil": 0.6, "veil_end": 0.55, "veil_color": "#4b59ad",
        "grain": 0.045, "grain_size": 0.7,
        "grid_x": [4.4, 15.9, 60.1, 78.0, 80.4], "grid_y": [28.9], "grid_opacity": 0.45,
        "text_color": "#ffffff", "subtitle_font": "tc_semi"
    },
    "back": {
        "address": "台北市 範例區 範例路 1 號",
        "website": "example.com",
        "text_color": "#595757"
    },
    "chrome": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
}

def load_config(path):
    cfg = json.loads(json.dumps(DEFAULT))
    if path and os.path.exists(path):
        user = json.load(open(path, encoding='utf-8'))
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    for k, v in cfg.get('fonts', {}).items():
        FONTS[k] = tuple(v)
    return cfg

# ---------------- 正面 ----------------
def gaussian_filter(a, sigma):
    """可分離的高斯模糊（邊界反射），免裝 scipy。"""
    import numpy as np
    r = max(1, int(4 * sigma + 0.5))
    x = np.arange(-r, r + 1); k = np.exp(-x * x / (2 * sigma * sigma)); k /= k.sum()
    for ax in (0, 1):
        pad = [(0, 0), (0, 0)]; pad[ax] = (r, r)
        b = np.pad(a, pad, mode='symmetric')
        a = np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), ax, b)
    return a

def grain_image(k, size, dpi=300, seed=2311):
    import numpy as np, base64, io
    from PIL import Image
    w, h = round(DW / 25.4 * dpi), round(DH / 25.4 * dpi)
    n = gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), size)
    n /= n.std()
    a = np.clip(np.abs(n) * k * np.where(n > 0, 1.0, 0.8), 0, 1)
    lum = np.where(n > 0, 255, 20).astype('uint8')  # 正值＝白點，負值＝深點
    im = Image.fromarray(np.dstack([lum, (a * 255).astype('uint8')]), 'LA')
    buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
    return (f'<image x="0" y="0" width="{DW}" height="{DH}" preserveAspectRatio="none" '
            f'style="image-rendering:pixelated" href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>')

def front(c):
    els = []
    # 底色對角漸層＋多個橢圓放射漸層光暈：(中心x, 中心y, 半徑x, 半徑y, 旋轉角, 顏色, 不透明度)，mm
    PROFILE = [(0, 1.0), (0.35, 0.78), (0.7, 0.32), (1, 0.0)]
    def blob(gid, cx, cy, rx, ry, rot, color, a):
        st = ''.join(f'<stop offset="{o}" stop-color="{color}" stop-opacity="{round(a * k, 4)}"/>' for o, k in PROFILE)
        return (f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" '
                f'gradientTransform="translate({cx + B:.2f} {cy + B:.2f}) rotate({rot}) scale({rx} {ry})">{st}</radialGradient>')
    layers = [(f'g{i}', *g) for i, g in enumerate(c['glows'])]
    defs = (f'<linearGradient id="base" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1" y2="1" '
            f'gradientTransform="translate({B} {B}) scale({W} {H})">'
            f'<stop offset="0" stop-color="{c["base"][0]}"/><stop offset="1" stop-color="{c["base"][1]}"/></linearGradient>'
            + ''.join(blob(*l) for l in layers))
    for g in ['base'] + [l[0] for l in layers]:
        els.append(f'<rect x="0" y="0" width="{DW}" height="{DH}" fill="url(#{g})"/>')
    if c['veil'] > 0:  # 上緣暗角，讓上方白字清楚
        v, vc = c['veil'], c['veil_color']
        defs += (f'<linearGradient id="veil" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{B + H * c["veil_end"]:.2f}">'
                 f'<stop offset="0" stop-color="{vc}" stop-opacity="{v:.3f}"/>'
                 f'<stop offset="0.45" stop-color="{vc}" stop-opacity="{v * 0.75:.3f}"/>'
                 f'<stop offset="1" stop-color="{vc}" stop-opacity="0"/></linearGradient>')
        els.append(f'<rect x="0" y="0" width="{DW}" height="{DH}" fill="url(#veil)"/>')
    if c['grain'] > 0:  # 點狀顆粒（唯一的點陣圖層）
        els.append(grain_image(c['grain'], c['grain_size']))
    grid = [f'M{x + B:.2f} 0 V{DH:.2f}' for x in c['grid_x']] + [f'M0 {y + B:.2f} H{DW:.2f}' for y in c['grid_y']]
    if grid:
        els.append(f'<path d="{" ".join(grid)}" stroke="#ffffff" stroke-opacity="{c["grid_opacity"]}" stroke-width="0.12" fill="none"/>')
    col = c['text_color']
    if c.get('title'):
        els.append(f'<path d="{text_path(c["title"], 4.7, 8.2, 2.85, "tc_semi")[0]}" fill="{col}"/>')
    for i, s in enumerate(c.get('subtitles', [])):
        els.append(f'<path d="{text_path(s, 19.4, 8.0 + i * 3.32, 2.2, c["subtitle_font"])[0]}" fill="{col}"/>')
    if c.get('brand'):
        sz = 4.25 * c['brand_width_mm'] / width(c['brand'], 4.25, 'futura')
        els.append(f'<path d="{text_path(c["brand"], 48.6, 28.8, sz, "futura")[0]}" fill="{col}"/>')
    return defs, els

# ---------------- 背面 ----------------
def back(p, c):
    """p：people.json 裡的一個人。"""
    gray = c['text_color']
    els = [f'<rect x="0" y="0" width="{DW}" height="{DH}" fill="#ffffff"/>']
    X = 10.6
    def add(d): els.append(f'<path d="{d}" fill="{gray}"/>')
    d, x = text_path(p['姓'], X, 22.0, 3.75, 'tc_semi'); add(d)          # 姓、名中間空一格
    d, x = text_path(p['名'], x + 2.35, 22.0, 3.75, 'tc_semi', track=0.02); add(d)
    if p.get('英文名'):
        add(text_path(p['英文名'], x + 4.2, 22.0, 3.9, 'avn_demi', track=0.04)[0])
    add(text_path(p['職稱'], X, 26.35, 2.55, 'avn_demi', track=0.09)[0])
    add(text_path(p['email'], X, 33.5, 2.35, 'av_light', track=0.07)[0])
    add(text_path(p['電話'], X, 37.6, 2.35, 'av_light', track=0.07)[0])
    add(text_path(c['address'], X, 41.85, 2.35, 'tc_med', track=0.07, mixed='av_light')[0])
    add(text_path(c['website'], X, 47.7, 2.35, 'av_light', track=0.07)[0])
    return '', els

def svg(defs, els):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{DW}mm" height="{DH}mm" viewBox="0 0 {DW} {DH}">\n'
            f'<defs>{defs}</defs>\n' + '\n'.join(els) + '\n</svg>\n')

def main():
    import subprocess, tempfile, pymupdf
    from PIL import Image
    ap = argparse.ArgumentParser(description='名片印刷檔產生器')
    ap.add_argument('only', nargs='*', help='只產生這些人（people.json 的「檔名」）')
    ap.add_argument('--config', default=os.path.join(HERE, 'config.json'))
    ap.add_argument('--people', default=os.path.join(HERE, 'people.json'))
    ap.add_argument('--out', default=os.path.join(HERE, 'output'))
    a = ap.parse_args()
    cfg = load_config(a.config)
    people = json.load(open(a.people, encoding='utf-8'))
    if a.only:
        people = [p for p in people if p['檔名'] in a.only]
    if not people:
        sys.exit('people.json 裡沒有要產生的人')
    os.makedirs(a.out, exist_ok=True)
    fd, fe = front(cfg['front']); front_svg = svg(fd, fe)
    open(os.path.join(a.out, '正面.svg'), 'w', encoding='utf-8').write(front_svg)
    backs = []
    for p in people:
        bs = svg(*back(p, cfg['back'])); backs.append(bs)
        open(os.path.join(a.out, f"背面_{p['檔名']}.svg"), 'w', encoding='utf-8').write(bs)
    # SVG -> PDF：用 Chrome 列印，漸層保留為向量（第 1 頁正面，其後各人背面）
    html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            f'@page{{size:{DW}mm {DH}mm;margin:0}}html,body{{margin:0;padding:0}}'
            f'svg{{display:block;width:{DW}mm;height:{DH}mm;page-break-after:always}}'
            '</style></head><body>' + front_svg + ''.join(backs) + '</body></html>')
    tmp = tempfile.mkdtemp()
    hp, raw = os.path.join(tmp, 'card.html'), os.path.join(tmp, 'raw.pdf')
    open(hp, 'w', encoding='utf-8').write(html)
    chrome = os.environ.get('CHROME', cfg['chrome'])
    if not os.path.exists(chrome):
        sys.exit(f'找不到 Google Chrome：{chrome}（可用環境變數 CHROME 或 config.json 的 "chrome" 指定）')
    subprocess.run([chrome, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={raw}', 'file://' + hp], check=True, capture_output=True, timeout=180)
    src = pymupdf.open(raw)
    mm = 72 / 25.4
    trim = pymupdf.Rect(B * mm, B * mm, (B + W) * mm, (B + H) * mm)
    shots = []
    for i, p in enumerate(people):
        pdf = pymupdf.open()
        pdf.insert_pdf(src, from_page=0, to_page=0)
        pdf.insert_pdf(src, from_page=i + 1, to_page=i + 1)
        for pg in pdf:
            pg.set_trimbox(trim)  # TrimBox = 成品 90x54
        pdf.save(os.path.join(a.out, f"名片_{p['檔名']}.pdf"), garbage=3, deflate=True)
        pm = pdf[1].get_pixmap(dpi=200, clip=pdf[1].trimbox)
        shots.append(Image.frombytes('RGB', (pm.width, pm.height), pm.samples))
    pm = src[0].get_pixmap(dpi=200, clip=trim)
    shots.insert(0, Image.frombytes('RGB', (pm.width, pm.height), pm.samples))
    w, h = shots[0].size; g = 40; cols = 2; rows = (len(shots) + 1) // 2
    canvas = Image.new('RGB', (w * cols + g * (cols + 1), h * rows + g * (rows + 1)), '#d9d9d9')
    for k, im in enumerate(shots):
        canvas.paste(im, (g + (k % cols) * (w + g), g + (k // cols) * (h + g)))
    canvas.save(os.path.join(a.out, '名片_預覽.jpg'), quality=88)
    print('ok:', ', '.join(p['檔名'] for p in people))

if __name__ == '__main__':
    main()
