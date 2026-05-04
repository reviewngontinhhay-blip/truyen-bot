"""
Bot tạo landing page truyện — hỗ trợ 2 page:
  /congchua  → theme hồng hoa đào 🌸
  /phuthuy   → theme tối huyền bí 🔮

Mỗi lần gửi tạo 1 file mới trên GitHub Pages, link cũ không mất.
"""

import logging, os, re, base64, requests, secrets, random, json
from io import BytesIO
from datetime import datetime
from urllib.parse import urlparse
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# ── Cấu hình (set qua Railway Environment Variables) ───────────────────────
BOT_TOKEN     = os.environ.get("BOT_TOKEN",     "")
GITHUB_TOKEN  = os.environ.get("GITHUB_TOKEN",  "")
GITHUB_OWNER  = os.environ.get("GITHUB_OWNER",  "")
GITHUB_REPO   = os.environ.get("GITHUB_REPO",   "")
GITHUB_BRANCH = os.environ.get("GITHUB_BRANCH", "gh-pages")
# ──────────────────────────────────────────────────────────────────────────────

# ── Config từng page ──────────────────────────────────────────────────────────
PAGES = {
    "congchua": {
        "title":       "Truyện Hay Công Chúa Đề Cử",
        "title_accent": "Công Chúa",
        "subtitle":    "curated with love 🌸",
        "desc":        "Công chúa có nhận nạp hộ full bộ các truyện ở <strong>TruyenHD</strong> nhaaaa 💕",
        "footer":      "Follow Công Chúa để nhận nhiều list truyện hay nha 🌸",
        "divider_sym": "✿",
        "prefix":      "cong-chua",
        "theme":       "congchua",
    },
    "phuthuy": {
        "title":       "Truyện Hay Phù Thuỷ Đề Cử",
        "title_accent": "Phù Thuỷ",
        "subtitle":    "curated with magic 🔮",
        "desc":        "Phù thuỷ có nhận nạp hộ full bộ các truyện ở <strong>TruyenHD</strong> nhaaaa 💕",
        "footer":      "Follow Phù Thuỷ để nhận nhiều list truyện hay nha 🔮",
        "divider_sym": "✧",
        "prefix":      "phu-thuy",
        "theme":       "phuthuy",
    },
}

# trạng thái chờ: user_id → page key
pending: dict[int, str] = {}
# ──────────────────────────────────────────────────────────────────────────────


def new_filename(prefix: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    token = secrets.token_hex(3)
    return f"{prefix}-{stamp}-{token}.html"


def parse_link(line: str):
    line = line.strip()
    if not line:
        return None
    if "|" in line:
        parts = line.split("|", 1)
        title, url = parts[0].strip(), parts[1].strip()
        if url.startswith("http"):
            return {"title": title, "url": url}
    if line.startswith("http"):
        try:
            u = urlparse(line)
            segs = [s for s in u.path.split("/") if s]
            raw  = segs[-1] if segs else u.netloc
            raw  = re.sub(r"\.(html?|php)$", "", raw)
            title = raw.replace("-", " ").replace("_", " ").title() or u.netloc
            return {"title": title, "url": line}
        except Exception:
            pass
    return None


# ── HTML builders ─────────────────────────────────────────────────────────────

def build_rows(links: list) -> str:
    rows = ""
    for i, item in enumerate(links):
        try:
            domain = urlparse(item["url"]).netloc.replace("www.", "")
        except Exception:
            domain = ""
        rows += (
            f'    <a class="story-link" href="{item["url"]}" target="_blank">\n'
            f'      <span class="link-num">{str(i+1).zfill(2)}</span>\n'
            f'      <div class="link-body">\n'
            f'        <div class="link-name">{item["title"]}</div>\n'
            + (f'        <div class="link-url">{domain}</div>\n' if domain else "")
            + f'      </div>\n'
            f'      <span class="link-arrow">&#8594;</span>\n'
            f'    </a>\n'
        )
    return rows


def build_congchua(cfg: dict, links: list) -> str:
    rows    = build_rows(links)
    updated = datetime.now().strftime("%d/%m/%Y %H:%M")

    PETAL_COLORS = [
        ("#f9c8d8","#f0a0bc"), ("#fadadd","#f5b8c8"),
        ("#fce4ec","#f8c0d0"), ("#f7b8cb","#f090b0"),
        ("#fff0f3","#fcd5df"),
    ]
    petals = []
    for _ in range(22):
        c1, c2 = random.choice(PETAL_COLORS)
        petals.append({
            "l": round(random.random()*100, 1),
            "sz": round(10+random.random()*14, 1),
            "dur": round(6+random.random()*8, 1),
            "del": round(random.random()*12, 1),
            "sw": round(20+random.random()*40),
            "sp": round(4+random.random()*8, 1),
            "op": round(0.55+random.random()*0.4, 2),
            "c1": c1, "c2": c2,
        })
    petals_json = json.dumps(petals)

    sym = cfg["divider_sym"]
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{cfg["title"]}</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,400;1,500&family=Be+Vietnam+Pro:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Be Vietnam Pro',sans-serif;background:#fff8f9;min-height:100vh;overflow-x:hidden}}
body::before{{content:'';position:fixed;inset:0;z-index:0;background-image:radial-gradient(circle,rgba(220,150,165,.16) 1px,transparent 1px);background-size:28px 28px;pointer-events:none}}
.blob{{position:fixed;border-radius:50%;filter:blur(70px);pointer-events:none;z-index:0}}
.b1{{width:350px;height:350px;background:rgba(220,155,168,.16);top:-80px;left:-100px}}
.b2{{width:280px;height:280px;background:rgba(235,185,165,.13);top:35%;right:-70px}}
.b3{{width:220px;height:220px;background:rgba(210,148,168,.11);bottom:8%;left:15%}}
.petal{{position:fixed;top:-40px;pointer-events:none;z-index:10;will-change:transform,opacity;animation:fall linear infinite}}
@keyframes fall{{0%{{transform:translateY(0) translateX(0)}}25%{{transform:translateY(25vh) translateX(var(--sw))}}50%{{transform:translateY(50vh) translateX(0)}}75%{{transform:translateY(75vh) translateX(calc(var(--sw)*-1))}}100%{{transform:translateY(110vh) translateX(0);opacity:0}}}}
@keyframes spin{{from{{transform:rotate(0deg)}}to{{transform:rotate(360deg)}}}}
.page{{position:relative;z-index:1;max-width:640px;margin:0 auto;padding:3rem 1.8rem 4rem}}
.header{{text-align:center;margin-bottom:2.8rem}}
.deco-top{{font-size:11px;letter-spacing:5px;color:rgba(200,130,145,.5);margin-bottom:18px;display:block;font-weight:300}}
.title-main{{font-family:'Playfair Display',serif;font-size:32px;font-weight:700;color:#2e1018;line-height:1.2;margin-bottom:4px}}
.title-main span{{color:#c0607a}}
.title-sub{{font-family:'Playfair Display',serif;font-size:15px;font-style:italic;color:#c8849a;margin-bottom:22px;display:block}}
.desc{{font-size:13.5px;font-weight:300;color:#7a4050;line-height:1.8;background:rgba(255,240,244,.7);border:1px solid rgba(220,160,175,.22);border-radius:14px;padding:13px 18px}}
.desc strong{{font-weight:500;color:#b05068}}
.divider{{display:flex;align-items:center;gap:12px;margin:2rem 0 1.6rem}}
.divider-line{{flex:1;height:.5px;background:linear-gradient(90deg,transparent,rgba(200,140,155,.3),transparent)}}
.divider-text{{font-family:'Playfair Display',serif;font-style:italic;font-size:13px;color:rgba(200,140,155,.6);white-space:nowrap}}
.list{{display:flex;flex-direction:column;gap:10px}}
.story-link{{display:flex;align-items:center;gap:14px;background:#fff;border:.5px solid rgba(220,165,178,.25);border-radius:14px;padding:13px 16px;text-decoration:none;transition:transform .18s,box-shadow .18s,border-color .18s;box-shadow:0 2px 8px rgba(200,130,145,.06)}}
.story-link:hover{{transform:translateX(5px);box-shadow:0 4px 16px rgba(200,110,130,.12);border-color:rgba(200,130,150,.45)}}
.link-num{{font-family:'Playfair Display',serif;font-size:18px;font-style:italic;color:rgba(200,140,155,.38);min-width:28px;text-align:center;flex-shrink:0}}
.link-body{{flex:1;min-width:0}}
.link-name{{font-size:14px;font-weight:500;color:#2e1018;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.link-url{{font-size:11px;color:rgba(180,110,130,.4);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.link-arrow{{font-size:13px;color:rgba(200,140,155,.38);flex-shrink:0;transition:color .18s,transform .18s}}
.story-link:hover .link-arrow{{color:#c0607a;transform:translateX(3px)}}
.footer{{text-align:center;margin-top:3rem;font-family:'Playfair Display',serif;font-style:italic;font-size:13px;color:rgba(200,140,155,.55)}}
</style>
</head>
<body>
<div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div>
<div id="petals"></div>
<div class="page">
  <div class="header">
    <span class="deco-top">&#10022; &nbsp; {sym} &nbsp; &#10022;</span>
    <h1 class="title-main">Truy&#7879;n Hay<br><span>{cfg["title_accent"]}</span> &#272;&#234; C&#7917;</h1>
    <span class="title-sub">&#8212; {cfg["subtitle"]} &#8212;</span>
    <p class="desc">{cfg["desc"]}</p>
  </div>
  <div class="divider">
    <span class="divider-line"></span>
    <span class="divider-text">{sym} Danh s&#225;ch truy&#7879;n {sym}</span>
    <span class="divider-line"></span>
  </div>
  <div class="list">
{rows}  </div>
  <div class="footer">{cfg["footer"]}</div>
</div>
<script>
const P={petals_json};
const w=document.getElementById('petals');
P.forEach(p=>{{const e=document.createElement('div');e.className='petal';e.style.cssText=`left:${{p.l}}vw;width:${{p.sz}}px;height:${{p.sz}}px;--sw:${{p.sw}}px;animation-duration:${{p.dur}}s;animation-delay:-${{p.del}}s;opacity:${{p.op}}`;e.innerHTML=`<div style="animation:spin ${{p.sp}}s linear infinite"><svg width="18" height="16" viewBox="0 0 18 16" fill="none"><ellipse cx="9" cy="8" rx="5" ry="8" fill="${{p.c1}}" transform="rotate(-20 9 8)"/><ellipse cx="9" cy="8" rx="3" ry="6" fill="${{p.c2}}" opacity=".5" transform="rotate(-20 9 8)"/></svg></div>`;w.appendChild(e);}});
</script>
</body></html>"""


def build_phuthuy(cfg: dict, links: list) -> str:
    rows    = build_rows(links)
    updated = datetime.now().strftime("%d/%m/%Y %H:%M")
    sym     = cfg["divider_sym"]

    GLYPHS = ["✦","✧","⋆","·","✺","✵"]
    sparks = []
    for _ in range(18):
        sway = (1 if random.random() > 0.5 else -1) * (20 + random.random()*40)
        sparks.append({
            "l":   round(random.random()*100, 1),
            "sz":  round(8+random.random()*10, 1),
            "dur": round(5+random.random()*7, 1),
            "del": round(random.random()*10, 1),
            "sw":  round(sway),
            "op":  round(0.4+random.random()*0.5, 2),
            "g":   random.choice(GLYPHS),
        })
    sparks_json = json.dumps(sparks)

    stars = [{"t": round(random.random()*100,1), "l": round(random.random()*100,1),
              "s": round(random.random()*2+0.4,1), "d": round(random.random()*3+1,1)}
             for _ in range(70)]
    stars_json = json.dumps(stars)

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{cfg["title"]}</title>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,400;1,500&family=Be+Vietnam+Pro:wght@300;400;500&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Be Vietnam Pro',sans-serif;background:#080612;min-height:100vh;overflow-x:hidden}}
body::before{{content:'';position:fixed;inset:0;z-index:0;background-image:radial-gradient(circle,rgba(140,80,200,.12) 1px,transparent 1px);background-size:28px 28px;pointer-events:none}}
.blob{{position:fixed;border-radius:50%;filter:blur(80px);pointer-events:none;z-index:0}}
.b1{{width:380px;height:380px;background:rgba(100,40,160,.18);top:-100px;left:-120px}}
.b2{{width:300px;height:300px;background:rgba(60,20,120,.15);bottom:10%;right:-80px}}
.star-p{{position:fixed;border-radius:50%;background:#fff;pointer-events:none;z-index:2;animation:tw var(--d) ease-in-out infinite alternate}}
@keyframes tw{{0%{{opacity:.05;transform:scale(.6)}}100%{{opacity:.7;transform:scale(1.2)}}}}
.sparkle{{position:fixed;top:-20px;pointer-events:none;z-index:10;animation:fsp linear infinite;color:#c8a0ff;font-size:var(--sz)px;will-change:transform,opacity}}
@keyframes fsp{{0%{{transform:translateY(0) translateX(0) rotate(0deg);opacity:0}}10%{{opacity:1}}50%{{transform:translateY(50vh) translateX(var(--sw)px) rotate(180deg);opacity:.8}}90%{{opacity:.4}}100%{{transform:translateY(110vh) translateX(0) rotate(360deg);opacity:0}}}}
.page{{position:relative;z-index:1;max-width:640px;margin:0 auto;padding:3rem 1.8rem 4rem}}
.header{{text-align:center;margin-bottom:2.8rem}}
.deco-top{{font-size:11px;letter-spacing:5px;color:rgba(180,140,240,.45);margin-bottom:18px;display:block;font-weight:300}}
.title-main{{font-family:'Playfair Display',serif;font-size:32px;font-weight:700;color:#e8e0f5;line-height:1.2;margin-bottom:4px;text-shadow:0 0 30px rgba(160,100,255,.25)}}
.title-main span{{color:#b87fff;text-shadow:0 0 20px rgba(180,120,255,.4)}}
.title-sub{{font-family:'Playfair Display',serif;font-size:15px;font-style:italic;color:rgba(180,140,240,.6);margin-bottom:22px;display:block}}
.desc{{font-size:13.5px;font-weight:300;color:rgba(200,180,240,.7);line-height:1.8;background:rgba(100,60,160,.15);border:1px solid rgba(160,100,255,.2);border-radius:14px;padding:13px 18px}}
.desc strong{{font-weight:500;color:#c8a0ff}}
.divider{{display:flex;align-items:center;gap:12px;margin:2rem 0 1.6rem}}
.divider-line{{flex:1;height:.5px;background:linear-gradient(90deg,transparent,rgba(160,100,255,.3),transparent)}}
.divider-text{{font-family:'Playfair Display',serif;font-style:italic;font-size:13px;color:rgba(180,140,240,.5);white-space:nowrap}}
.list{{display:flex;flex-direction:column;gap:10px}}
.story-link{{display:flex;align-items:center;gap:14px;background:rgba(30,15,55,.7);border:.5px solid rgba(160,100,255,.18);border-radius:14px;padding:13px 16px;text-decoration:none;transition:transform .18s,box-shadow .18s,border-color .18s;box-shadow:0 2px 12px rgba(0,0,0,.3);backdrop-filter:blur(4px)}}
.story-link:hover{{transform:translateX(5px);box-shadow:0 4px 20px rgba(140,80,255,.2);border-color:rgba(180,120,255,.4)}}
.link-num{{font-family:'Playfair Display',serif;font-size:18px;font-style:italic;color:rgba(180,140,240,.3);min-width:28px;text-align:center;flex-shrink:0}}
.link-body{{flex:1;min-width:0}}
.link-name{{font-size:14px;font-weight:500;color:rgba(235,220,255,.88);margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.link-url{{font-size:11px;color:rgba(160,120,220,.35);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.link-arrow{{font-size:13px;color:rgba(180,140,240,.3);flex-shrink:0;transition:color .18s,transform .18s}}
.story-link:hover .link-arrow{{color:#b87fff;transform:translateX(3px)}}
.footer{{text-align:center;margin-top:3rem;font-family:'Playfair Display',serif;font-style:italic;font-size:13px;color:rgba(180,140,240,.45)}}
</style>
</head>
<body>
<div class="blob b1"></div><div class="blob b2"></div>
<div id="stars"></div><div id="sparkles"></div>
<div class="page">
  <div class="header">
    <span class="deco-top">&#10022; &nbsp; {sym} &nbsp; &#10022;</span>
    <h1 class="title-main">Truy&#7879;n Hay<br><span>{cfg["title_accent"]}</span> &#272;&#234; C&#7917;</h1>
    <span class="title-sub">&#8212; {cfg["subtitle"]} &#8212;</span>
    <p class="desc">{cfg["desc"]}</p>
  </div>
  <div class="divider">
    <span class="divider-line"></span>
    <span class="divider-text">{sym} Danh s&#225;ch truy&#7879;n {sym}</span>
    <span class="divider-line"></span>
  </div>
  <div class="list">
{rows}  </div>
  <div class="footer">{cfg["footer"]}</div>
</div>
<script>
const ST={stars_json};
const sw=document.getElementById('stars');
ST.forEach(s=>{{const e=document.createElement('div');e.className='star-p';e.style.cssText=`width:${{s.s}}px;height:${{s.s}}px;top:${{s.t}}%;left:${{s.l}}%;--d:${{s.d}}s`;sw.appendChild(e);}});
const SP={sparks_json};
const sp=document.getElementById('sparkles');
SP.forEach(p=>{{const e=document.createElement('div');e.className='sparkle';e.style.cssText=`left:${{p.l}}vw;--sz:${{p.sz}};--sw:${{p.sw}}px;animation-duration:${{p.dur}}s;animation-delay:-${{p.del}}s;opacity:${{p.op}}`;e.textContent=p.g;sp.appendChild(e);}});
</script>
</body></html>"""


# ── GitHub Pages ──────────────────────────────────────────────────────────────

def push_to_github(html: str, filename: str) -> str | None:
    if not all([GITHUB_TOKEN, GITHUB_OWNER, GITHUB_REPO]):
        return None
    api  = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/{filename}"
    hdrs = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        body = {
            "message": f"add {filename}",
            "content": base64.b64encode(html.encode()).decode(),
            "branch":  GITHUB_BRANCH,
        }
        requests.put(api, headers=hdrs, json=body, timeout=15).raise_for_status()
        return f"https://{GITHUB_OWNER}.github.io/{GITHUB_REPO}/{filename}"
    except Exception as e:
        logger.error(f"GitHub lỗi: {e}")
        return None


# ── Handlers ──────────────────────────────────────────────────────────────────

KEYBOARD = ReplyKeyboardMarkup(
    [[KeyboardButton("🌸 Công Chúa"), KeyboardButton("🔮 Phù Thuỷ")]],
    resize_keyboard=True,
)

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Chọn page rồi gửi list link:\n\n"
        "🌸 *Công Chúa* — theme hồng hoa đào\n"
        "🔮 *Phù Thuỷ* — theme tối huyền bí\n\n"
        "Dùng lệnh `/congchua` hoặc `/phuthuy`\n"
        "rồi paste link vào tin nhắn tiếp theo.\n\n"
        "Mỗi dòng 1 link:\n"
        "```\nTên truyện | https://...\nhttps://...\n```",
        parse_mode="Markdown",
        reply_markup=KEYBOARD,
    )

async def cmd_congchua(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pending[update.effective_user.id] = "congchua"
    await update.message.reply_text(
        "🌸 Sẵn sàng! Paste list link vào đây nhé.\nMỗi dòng 1 link, có thể dùng dạng `Tên | https://...`",
        parse_mode="Markdown",
    )

async def cmd_phuthuy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pending[update.effective_user.id] = "phuthuy"
    await update.message.reply_text(
        "🔮 Sẵn sàng! Paste list link vào đây nhé.\nMỗi dòng 1 link, có thể dùng dạng `Tên | https://...`",
        parse_mode="Markdown",
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    text = update.message.text.strip()

    # Xử lý nút bàn phím
    if "Công Chúa" in text:
        pending[uid] = "congchua"
        await update.message.reply_text("🌸 Sẵn sàng! Paste list link vào đây nhé.")
        return
    if "Phù Thuỷ" in text:
        pending[uid] = "phuthuy"
        await update.message.reply_text("🔮 Sẵn sàng! Paste list link vào đây nhé.")
        return

    # Kiểm tra đã chọn page chưa
    page_key = pending.get(uid)
    if not page_key:
        await update.message.reply_text(
            "Chọn page trước nhé:\n/congchua 🌸  hoặc  /phuthuy 🔮",
        )
        return

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    links = [x for x in (parse_link(l) for l in lines) if x]

    if not links:
        await update.message.reply_text(
            "⚠️ Không tìm thấy link nào.\nGửi mỗi dòng 1 link bắt đầu bằng https://",
        )
        return

    cfg = PAGES[page_key]
    icon = "🌸" if page_key == "congchua" else "🔮"
    msg  = await update.message.reply_text(f"{icon} Đang tạo trang với {len(links)} truyện...")

    filename = new_filename(cfg["prefix"])
    html     = build_congchua(cfg, links) if page_key == "congchua" else build_phuthuy(cfg, links)
    url      = push_to_github(html, filename)

    caption  = f"{icon} *{cfg['title']}* — {len(links)} truyện\n\n"
    caption += f"🌐 {url}" if url else "📁 Mở file HTML đính kèm bằng trình duyệt."

    await update.message.reply_document(
        document=BytesIO(html.encode("utf-8")),
        filename=filename,
        caption=caption,
        parse_mode="Markdown",
        reply_markup=KEYBOARD,
    )
    await msg.delete()
    # Reset sau khi dùng xong (tuỳ chọn — bỏ dòng này nếu muốn giữ page cũ)
    pending.pop(uid, None)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",    cmd_start))
    app.add_handler(CommandHandler("congchua", cmd_congchua))
    app.add_handler(CommandHandler("phuthuy",  cmd_phuthuy))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot chạy — /congchua 🌸  /phuthuy 🔮")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
