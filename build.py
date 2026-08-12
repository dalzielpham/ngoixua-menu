#!/usr/bin/env python3
"""
Build menu tinh Com Nieu Ngoi Xua: anh goc -> WebP responsive + index.html

Nhan ca hai loai nguon:
  - Thu muc anh (PNG/JPG), sap xep theo ten file
  - File PDF

Cach dung:
    python3 build.py                 # dung thu muc source/
    python3 build.py source/menu.pdf # hoac chi ra file PDF

Yeu cau:
    pip install Pillow
    sudo apt install poppler-utils   # chi can neu nguon la PDF
"""

import base64
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "source")
PAGES_DIR = os.path.join(ROOT, "pages")
SECTIONS_FILE = os.path.join(ROOT, "sections.json")
OUT_HTML = os.path.join(ROOT, "index.html")

# --- Trang KHONG dua len web ---------------------------------------------
# Ten file (khong phan biet hoa thuong), hoac so thu tu neu nguon la PDF.
# CNNX.png    : trung voi CNNX-01 nhung chi nua do phan giai
# CNNX-02.png : mat trong bia, de trong
# CNNX-23.png : trang trong truoc bia sau
SKIP_NAMES = {"cnnx.png", "cnnx-02.png", "cnnx-23.png"}
SKIP_INDEXES = []          # dung khi nguon la PDF, vi du [37]
CROP_BOTTOM_PX = 1         # cat 1px day: hang pixel cuoi bi ban trong suot khi export

# --- Cau hinh chat luong -------------------------------------------------
RENDER_DPI = 150
WIDTHS = [800, 1400]
QUALITY = {800: 72, 1400: 76}
LQIP_WIDTH = 20

# --- Thong tin nha hang --------------------------------------------------
BRAND = "Cơm Niêu Ngói Xưa"
BRAND_SUB = "Đượm đà mạ nấu"
PHONE_DISPLAY = "0913 597 236"
PHONE_TEL = "+84913597236"
MESSENGER = "https://m.me/363600883502992"
ADDRESS = "LK 01-02, Lô 07 Hồng Tiến, Long Biên, Hà Nội"
HOURS = "10:00 – 22:00 (Thứ Hai – Chủ Nhật)"
SITE_TITLE = "Thực đơn — Cơm Niêu Ngói Xưa Hồng Tiến"
SITE_DESC = (
    "Thực đơn Cơm Niêu Ngói Xưa — cơm niêu, canh quê, lươn, ếch, "
    "đặc sản đồng quê tại Hồng Tiến, Long Biên, Hà Nội."
)

IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff")


def collect_sources(src, workdir):
    """Tra ve danh sach duong dan anh da loc, dung thu tu."""
    if os.path.isdir(src):
        files = sorted(
            f for f in glob.glob(os.path.join(src, "*"))
            if f.lower().endswith(IMG_EXT)
        )
        if not files:
            sys.exit(f"Không thấy ảnh nào trong {src}")
        print(f"→ Nguồn: thư mục ảnh, {len(files)} file.")
        kept = [f for f in files if os.path.basename(f).lower() not in SKIP_NAMES]
        dropped = len(files) - len(kept)
        if dropped:
            print(f"  Bỏ qua {dropped} file theo SKIP_NAMES → còn {len(kept)} trang.")
        return kept

    if src.lower().endswith(".pdf"):
        print(f"→ Nguồn: PDF, raster hoá ở {RENDER_DPI} DPI …")
        subprocess.run(
            ["pdftoppm", "-png", "-r", str(RENDER_DPI), src, os.path.join(workdir, "p")],
            check=True,
        )
        files = sorted(glob.glob(os.path.join(workdir, "p-*.png")))
        print(f"  {len(files)} trang trong PDF.")
        if SKIP_INDEXES:
            files = [f for i, f in enumerate(files, 1) if i not in SKIP_INDEXES]
            print(f"  Bỏ trang {SKIP_INDEXES} → còn {len(files)} trang.")
        return files

    sys.exit(f"Nguồn không hợp lệ: {src}")


def flatten(path):
    """Mo anh, bo kenh alpha, cat vien loi export."""
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if CROP_BOTTOM_PX:
        im = im.crop((0, 0, im.width, im.height - CROP_BOTTOM_PX))
    return im


def lqip(im):
    w = LQIP_WIDTH
    t = im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    t.save(buf, "WEBP", quality=35)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def build_images(files):
    if os.path.isdir(PAGES_DIR):
        shutil.rmtree(PAGES_DIR)
    for w in WIDTHS:
        os.makedirs(os.path.join(PAGES_DIR, f"w{w}"), exist_ok=True)

    meta, total = [], {w: 0 for w in WIDTHS}
    for i, f in enumerate(files, start=1):
        num = f"{i:02d}"
        im = flatten(f)
        for w in WIDTHS:
            h = round(im.height * w / im.width)
            out = os.path.join(PAGES_DIR, f"w{w}", f"{num}.webp")
            im.resize((w, h), Image.LANCZOS).save(out, "WEBP", quality=QUALITY[w], method=6)
            total[w] += os.path.getsize(out)
        meta.append({
            "n": num,
            "w": WIDTHS[-1],
            "h": round(im.height * WIDTHS[-1] / im.width),
            "lqip": lqip(im),
        })
        print(f"  trang {num} ✓", end="\r")

    print("\n→ Dung lượng bộ ảnh:")
    for w in WIDTHS:
        print(f"   w{w}: {total[w]/1024/1024:.2f} MB "
              f"(trung bình {total[w]/len(files)/1024:.0f} KB/trang)")
    return meta


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


def build_html(meta, sections):
    srcset = lambda n: f"pages/w800/{n}.webp 800w, pages/w1400/{n}.webp 1400w"
    sizes = "(max-width: 940px) 100vw, 900px"

    figures = []
    for i, p in enumerate(meta, start=1):
        n = p["n"]
        anchor = f' id="s{i}"' if str(i) in sections else ""
        eager = i <= 2
        attrs = ('loading="eager" fetchpriority="high" decoding="sync"' if eager
                 else 'loading="lazy" decoding="async"')
        figures.append(
            f'<figure class="pg"{anchor} data-page="{i}" '
            f'style="background-image:url({p["lqip"]})">'
            f'<img src="pages/w800/{n}.webp" srcset="{srcset(n)}" sizes="{sizes}" '
            f'width="{p["w"]}" height="{p["h"]}" {attrs} '
            f'alt="Thực đơn Cơm Niêu Ngói Xưa — trang {i}"></figure>'
        )

    nav = "".join(f'<a href="#s{i}">{esc(lb)}</a>'
                  for i, lb in sorted((int(k), v) for k, v in sections.items()))

    first = meta[0]["n"]
    return TEMPLATE.format(
        title=esc(SITE_TITLE), desc=esc(SITE_DESC), brand=esc(BRAND),
        brand_sub=esc(BRAND_SUB), phone_display=esc(PHONE_DISPLAY),
        phone_tel=PHONE_TEL, messenger=MESSENGER, address=esc(ADDRESS),
        hours=esc(HOURS), total=len(meta), first=first,
        srcset_first=srcset(first), sizes=sizes,
        figures="\n".join(figures), nav=nav,
    )


TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#4A2418">
<meta property="og:type" content="restaurant.menu">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="pages/w1400/{first}.webp">
<link rel="preload" as="image" href="pages/w800/{first}.webp"
      imagesrcset="{srcset_first}" imagesizes="{sizes}" fetchpriority="high">
<style>
*,*::before,*::after{{box-sizing:border-box}}
:root{{
  --ink:#3A1B12; --ink-2:#4A2418; --paper:#F6E4C4;
  --ochre:#DD9F40; --ochre-hi:#EBB258; --brick:#8C3A22;
  --line:rgba(246,228,196,.16);
  --sans:"Segoe UI",Roboto,-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;
}}
html{{scroll-behavior:smooth;scroll-padding-top:52px;-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--ink);color:var(--paper);font-family:var(--sans);
  -webkit-font-smoothing:antialiased;overflow-x:hidden}}
a{{color:inherit;text-decoration:none}}
:focus-visible{{outline:2px solid var(--ochre-hi);outline-offset:3px}}

#bar{{position:fixed;inset:0 auto auto 0;height:2px;width:0;background:var(--ochre);
  z-index:60;transition:width .1s linear}}

header{{position:sticky;top:0;z-index:50;display:flex;align-items:center;gap:12px;
  padding:10px 16px;background:rgba(58,27,18,.86);
  -webkit-backdrop-filter:saturate(160%) blur(12px);backdrop-filter:saturate(160%) blur(12px);
  border-bottom:1px solid var(--line)}}
.mark{{font-size:14px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;
  white-space:nowrap;color:var(--ochre-hi)}}
.mark span{{display:block;font-size:9px;letter-spacing:.2em;opacity:.6;font-weight:400;
  margin-top:2px;color:var(--paper);text-transform:none}}
#count{{margin-left:auto;font-variant-numeric:tabular-nums;font-size:12px;letter-spacing:.08em;
  opacity:.6;white-space:nowrap}}

nav{{position:sticky;top:52px;z-index:49;display:flex;gap:6px;overflow-x:auto;
  padding:8px 16px;background:rgba(58,27,18,.86);
  -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
  border-bottom:1px solid var(--line);scrollbar-width:none;-webkit-overflow-scrolling:touch}}
nav::-webkit-scrollbar{{display:none}}
nav a{{flex:0 0 auto;font-size:12px;letter-spacing:.03em;padding:6px 12px;border-radius:999px;
  border:1px solid var(--line);opacity:.75;transition:opacity .2s,border-color .2s,background .2s}}
nav a:hover,nav a:focus-visible{{opacity:1;border-color:var(--ochre);
  background:rgba(221,159,64,.18)}}

main{{max-width:900px;margin:0 auto;padding:0 0 calc(56px + env(safe-area-inset-bottom) + 24px)}}
.pg{{margin:0;background-size:cover;background-position:center;background-color:var(--ink-2)}}
.pg + .pg{{margin-top:10px}}
.pg img{{display:block;width:100%;height:auto;opacity:0;transition:opacity .45s ease}}
.pg img.on{{opacity:1}}
@media (min-width:940px){{
  main{{padding:20px 0 40px}}
  .pg{{border-radius:3px;overflow:hidden}}
  .pg + .pg{{margin-top:20px}}
}}

footer{{max-width:900px;margin:0 auto;padding:26px 20px 8px;text-align:center;
  font-size:12.5px;line-height:1.85;opacity:.62}}
footer strong{{display:block;font-size:13px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--ochre-hi);opacity:.9;margin-bottom:6px}}

.cta{{position:fixed;left:0;right:0;bottom:0;z-index:55;display:flex;gap:10px;
  padding:8px 14px calc(8px + env(safe-area-inset-bottom));
  background:rgba(58,27,18,.93);
  -webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);
  border-top:1px solid var(--line)}}
.cta a{{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:44px;
  border-radius:999px;font-size:14.5px;font-weight:600;letter-spacing:.02em;
  transition:transform .15s ease,background .2s ease}}
.cta a:active{{transform:scale(.975)}}
.book{{background:var(--brick);color:#FFF4E2}}
.book:hover{{background:#A34428}}
.msg{{border:1px solid rgba(246,228,196,.45);color:var(--paper)}}
.msg:hover{{background:rgba(246,228,196,.12)}}
.cta svg{{width:17px;height:17px;flex:0 0 auto;fill:currentColor}}
@media (min-width:940px){{
  .cta{{left:auto;right:24px;bottom:24px;width:auto;flex-direction:column;padding:0;
    background:none;backdrop-filter:none;border:0}}
  .cta a{{width:176px;height:46px;box-shadow:0 6px 24px rgba(0,0,0,.45)}}
  .msg{{background:rgba(58,27,18,.94)}}
  main{{padding-bottom:40px}}
}}
@media (prefers-reduced-motion:reduce){{
  html{{scroll-behavior:auto}}
  *{{transition-duration:.01ms !important}}
}}
</style>
</head>
<body>
<div id="bar"></div>

<header>
  <div class="mark">{brand}<span>{brand_sub}</span></div>
  <div id="count">01 / {total}</div>
</header>

<nav aria-label="Chương mục thực đơn">{nav}</nav>

<main id="menu">
{figures}
</main>

<footer>
  <strong>{brand}</strong>
  {address}<br>
  Giờ đón khách: {hours}<br>
  Hotline: <a href="tel:{phone_tel}">{phone_display}</a>
</footer>

<div class="cta">
  <a class="book" href="tel:{phone_tel}" aria-label="Gọi đặt bàn {phone_display}">
    <svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.4.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.4 0 .7-.2 1l-2.3 2.2z"/></svg>
    Đặt bàn
  </a>
  <a class="msg" href="{messenger}" target="_blank" rel="noopener" aria-label="Nhắn tin qua Messenger">
    <svg viewBox="0 0 24 24"><path d="M12 2C6.3 2 2 6.2 2 11.8c0 3 1.3 5.6 3.5 7.4v3.6l3.2-1.8c.9.3 1.8.4 2.8.4 5.7 0 10-4.2 10-9.8S17.7 2 12 2zm1 13.2-2.6-2.7-5 2.7 5.5-5.8 2.6 2.7 4.9-2.7-5.4 5.8z"/></svg>
    Nhắn tin
  </a>
</div>

<script>
(function(){{
  var bar=document.getElementById('bar'),count=document.getElementById('count'),
      total={total},pages=document.querySelectorAll('.pg'),cur=0,tick=false;

  document.querySelectorAll('.pg img').forEach(function(img){{
    if(img.complete) img.classList.add('on');
    else img.addEventListener('load',function(){{img.classList.add('on')}},{{once:true}});
  }});

  if('IntersectionObserver' in window){{
    var io=new IntersectionObserver(function(es){{
      es.forEach(function(e){{
        if(e.isIntersecting){{
          var n=+e.target.dataset.page;
          if(n!==cur){{cur=n;count.textContent=String(n).padStart(2,'0')+' / '+total;}}
        }}
      }});
    }},{{rootMargin:'-45% 0px -45% 0px'}});
    pages.forEach(function(p){{io.observe(p)}});
  }}

  function draw(){{
    var h=document.documentElement.scrollHeight-window.innerHeight;
    bar.style.width=(h>0?(window.scrollY/h)*100:0)+'%';
    tick=false;
  }}
  addEventListener('scroll',function(){{
    if(!tick){{requestAnimationFrame(draw);tick=true;}}
  }},{{passive:true}});
  draw();
}})();
</script>
</body>
</html>
"""


def main():
    if not os.path.exists(SRC):
        sys.exit(f"Không thấy nguồn: {SRC}")
    with tempfile.TemporaryDirectory() as wd:
        files = collect_sources(SRC, wd)
        meta = build_images(files)
    sections = {}
    if os.path.exists(SECTIONS_FILE):
        with open(SECTIONS_FILE, encoding="utf-8") as fh:
            sections = json.load(fh)
    with open(OUT_HTML, "w", encoding="utf-8") as fh:
        fh.write(build_html(meta, sections))
    print(f"→ Đã ghi {OUT_HTML} ({len(meta)} trang, {len(sections)} chương)")


if __name__ == "__main__":
    main()
