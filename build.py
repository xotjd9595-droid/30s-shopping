#!/usr/bin/env python3
"""30초 쇼핑비교 번호별 상품 링크 페이지 빌드 스크립트.

    python3 build.py

data/episodes.json → index.html (정적 HTML, GitHub Pages가 그대로 서빙).

새 회차(EP06~)는 data/episodes.json 의 episodes 배열에 항목을 추가하고 다시 실행한다.
id 내림차순으로 자동 정렬되므로 배열 위치는 상관없다.
외부 패키지 없이 Python 3 표준 라이브러리만 사용한다.
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "episodes.json"
OUT_PATH = ROOT / "index.html"

MARKS = ["①", "②", "③", "④"]

# 페이지 어디에도 쓰면 안 되는 것 (공식 사칭 오인 방지 + 클릭 유도 표현 금지)
FORBIDDEN_ANYWHERE = [
    "🚀",
    "눌러주세요",
    "지금 달려",
    "품절 임박",
    "클릭",
]
# '쿠팡' 은 공정위 표준 대가성 고지 문구 안의 1회만 허용한다.
ONCE_WORD = "쿠팡"

EXTERNAL_ATTRS = 'target="_blank" rel="noopener noreferrer sponsored"'
# 채널 링크(유튜브·틱톡)는 제휴 링크가 아니므로 sponsored 를 붙이지 않는다.
CHANNEL_ATTRS = 'target="_blank" rel="noopener noreferrer"'

PLAY_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" d="M8 5.2v13.6L19.5 12 8 5.2Z"></path></svg>'
)

NOTE_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"'
    ' stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
    '<path d="M9 18V5l11-2v13"></path><circle cx="6.2" cy="18" r="2.8"></circle>'
    '<circle cx="17.2" cy="16" r="2.8"></circle></svg>'
)

JUMP_HINT = "영상 속 #번호를 눌러 바로 이동하세요"

CSS = r"""
:root{
  color-scheme:light dark;
  --bg:#f3f5f8;
  --surface:#ffffff;
  --surface-2:#eef2f7;
  --text:#10131a;
  --muted:#4a5568;
  --border:#c9d1dc;
  --accent:#0a7a52;
  --accent-ink:#ffffff;
  --accent-strong:#06593c;
  --accent-soft:#dcf3e8;
  --ring:rgba(10,122,82,.35);
  --warn-bg:#fff3d1;
  --warn-border:#c98a00;
  --warn-text:#3a2a00;
  --shadow:0 1px 2px rgba(16,19,26,.06),0 6px 16px rgba(16,19,26,.07);
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0b0e13;
    --surface:#151a21;
    --surface-2:#1c232d;
    --text:#f3f6fa;
    --muted:#a9b5c4;
    --border:#2c3642;
    --accent:#3ecf9a;
    --accent-ink:#03150e;
    --accent-strong:#8ff0cc;
    --accent-soft:#123528;
    --ring:rgba(62,207,154,.4);
    --warn-bg:#2b230f;
    --warn-border:#b4871c;
    --warn-text:#ffe9ad;
    --shadow:0 1px 2px rgba(0,0,0,.5),0 6px 18px rgba(0,0,0,.35);
  }
}
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--text);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;font-size:16px;line-height:1.5;word-break:keep-all;overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
.wrap{max-width:640px;margin:0 auto;padding:10px 14px calc(28px + env(safe-area-inset-bottom))}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.site-header{padding:6px 2px 0}
.brand-row{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px 8px}
h1{margin:0;font-size:1.6rem;line-height:1.2;font-weight:800;letter-spacing:-0.02em;white-space:nowrap}
.brand-links{display:flex;align-items:center;gap:6px;margin-left:auto}
.chan-link{flex:none;display:inline-flex;align-items:center;gap:5px;min-height:36px;padding:6px 10px;border-radius:999px;border:1px solid var(--border);background:var(--surface);color:var(--text);font-size:.82rem;font-weight:700;text-decoration:none;line-height:1}
.chan-link svg{flex:none;color:var(--accent)}
.chan-link:hover,.chan-link:focus-visible{border-color:var(--accent);color:var(--accent-strong)}
.chan-link:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.tagline{margin:6px 0 0;color:var(--muted);font-size:.95rem;font-weight:600}
.disclosure{margin:10px 0 0;padding:8px 11px;border-radius:12px;background:var(--warn-bg);border:1px solid var(--warn-border);border-left-width:4px;color:var(--warn-text);font-size:.86rem;font-weight:600;line-height:1.45}
.jump-hint{margin:10px 2px 0;color:var(--muted);font-size:.86rem;font-weight:700;line-height:1.4}
.jump{display:flex;flex-wrap:nowrap;gap:6px;min-width:0;max-width:100%;margin:6px 0 0;padding:3px 2px 4px;overflow-x:auto;-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain}
@media (max-width:479px){
  .jump{scrollbar-width:none}
  .jump::-webkit-scrollbar{display:none}
}
.chip{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-width:52px;min-height:42px;padding:6px 13px;border-radius:999px;border:1.5px solid var(--border);background:var(--surface);color:var(--text);font-size:1rem;font-weight:800;text-decoration:none;line-height:1;white-space:nowrap}
.chip:hover,.chip:focus-visible{border-color:var(--accent);color:var(--accent-strong);background:var(--accent-soft)}
.chip:focus-visible{outline:3px solid var(--accent);outline-offset:-2px}
.lookup{display:flex;gap:8px;margin:10px 0 0}
.lookup input{flex:1 1 auto;min-width:0;min-height:44px;padding:8px 12px;border-radius:12px;border:1.5px solid var(--border);background:var(--surface);color:var(--text);font:inherit;font-size:16px;line-height:1.2}
.lookup input::placeholder{color:var(--muted);opacity:1}
.lookup input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px var(--ring)}
.lookup button{flex:none;min-height:44px;padding:8px 18px;border:0;border-radius:12px;background:var(--accent);color:var(--accent-ink);font:inherit;font-weight:800;font-size:.95rem;cursor:pointer}
.lookup button:hover{filter:brightness(1.07)}
.lookup button:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.lookup-msg{margin:6px 2px 0;font-size:.84rem;font-weight:600;color:var(--muted)}
.lookup-msg:empty{display:none}
#episodes{display:flex;flex-direction:column;gap:16px;margin-top:10px}
.episode{background:var(--surface);border:1px solid var(--border);border-radius:18px;padding:14px 14px 14px;box-shadow:var(--shadow);scroll-margin-top:12px}
.episode:target,.episode.flash{outline:3px solid var(--accent);outline-offset:2px}
.ep-top{display:flex;align-items:center;flex-wrap:wrap;gap:4px 8px}
.ep-num{display:inline-flex;align-items:center;justify-content:center;padding:3px 10px;border-radius:999px;background:var(--accent);color:var(--accent-ink);font-size:.95rem;font-weight:800;line-height:1.4;letter-spacing:.01em}
.ep-title{margin:0;font-size:1.18rem;font-weight:800;line-height:1.3;letter-spacing:-0.01em}
.ep-date{margin:6px 0 0;color:var(--muted);font-size:.8rem;font-weight:600}
.ep-hook{margin:6px 0 0;padding:8px 10px;border-left:4px solid var(--accent);border-radius:8px;background:var(--accent-soft);color:var(--text);font-size:1.04rem;font-weight:800;line-height:1.4}
.items{list-style:none;display:flex;flex-direction:column;gap:10px;margin:12px 0 0;padding:0}
.item{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 8px;align-items:start;padding:12px;border-radius:14px;border:1px solid var(--border);background:var(--surface-2)}
.item-mark{font-size:1.3rem;line-height:1.25;font-weight:700;color:var(--accent-strong)}
.item-main{min-width:0}
.item-name{margin:0;font-size:1.01rem;font-weight:700;line-height:1.42}
.item-figures{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin-top:6px;min-width:0}
.price{margin:0;font-size:1.42rem;font-weight:800;line-height:1.2;letter-spacing:-0.02em}
.unit{margin:0;max-width:100%;padding:3px 9px;border-radius:12px;background:var(--accent-soft);color:var(--accent-strong);font-size:.88rem;font-weight:800;line-height:1.4;white-space:normal;overflow-wrap:anywhere}
.reviews{margin:0;flex-basis:100%;color:var(--muted);font-size:.84rem;font-weight:600}
.btn{display:flex;align-items:center;justify-content:center;min-height:46px;margin-top:8px;padding:10px 14px;border-radius:12px;background:var(--accent);color:var(--accent-ink);font-size:1rem;font-weight:800;letter-spacing:.01em;text-decoration:none;line-height:1.2}
.btn:hover{filter:brightness(1.08)}
.btn:active{transform:translateY(1px)}
.btn:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.shorts{display:flex;align-items:center;justify-content:center;gap:8px;min-height:44px;margin-top:10px;padding:9px 14px;border-radius:12px;border:1.5px solid var(--border);background:transparent;color:var(--text);font-size:.94rem;font-weight:700;text-decoration:none;line-height:1.2}
.shorts svg{flex:none;color:var(--accent)}
.shorts:hover,.shorts:focus-visible{border-color:var(--accent);color:var(--accent-strong)}
.shorts:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.site-footer{margin-top:24px;padding:16px 2px 0;border-top:1px solid var(--border);color:var(--muted);font-size:.82rem;line-height:1.65}
.site-footer p{margin:0}
.site-footer .foot-brand{margin-top:8px;font-weight:700;color:var(--text)}
.site-footer a{color:var(--accent-strong);text-decoration:underline;text-underline-offset:2px}
@media (min-width:480px){
  .wrap{padding:20px 20px calc(32px + env(safe-area-inset-bottom))}
  .episode{padding:20px 18px 16px}
  .item{padding:14px}
}
"""

JS = r"""
(function () {
  'use strict';
  var form = document.getElementById('lookup');
  var input = document.getElementById('lookup-input');
  var msg = document.getElementById('lookup-msg');
  if (!form || !input) return;
  function setMsg(text) { if (msg) msg.textContent = text; }
  function jumpTo(raw) {
    var n = parseInt(String(raw).replace(/[^0-9]/g, ''), 10);
    if (!n) { setMsg('번호를 입력해 주세요. 예: 3'); return; }
    var el = document.getElementById('ep-' + n);
    if (!el) { setMsg('#' + n + ' 번 비교는 아직 없습니다.'); return; }
    setMsg('');
    if (el.scrollIntoView) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    el.classList.remove('flash');
    void el.offsetWidth;
    el.classList.add('flash');
    window.setTimeout(function () { el.classList.remove('flash'); }, 1800);
    if (window.history && history.replaceState) history.replaceState(null, '', '#ep-' + n);
    if (input.blur) input.blur();
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    jumpTo(input.value);
  });
})();
"""


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def item_mark(idx: int) -> str:
    return MARKS[idx] if idx < len(MARKS) else str(idx + 1)


def btn_label(item: dict, mark: str) -> str:
    """상품 버튼 문구: 어느 상품인지 번호·가격으로 바로 구분되게 한다."""
    return f"{mark} {item['price']} 상품 보러 가기"


def render_chip(ep: dict) -> str:
    eid = int(ep["id"])
    return f'<a class="chip" href="#ep-{eid}" aria-label="#{eid} 바로가기">#{eid}</a>'


def render_card(ep: dict) -> str:
    eid = int(ep["id"])
    out: list[str] = []
    a = out.append
    a(f'<section class="episode" id="ep-{eid}" data-episode="{eid}" aria-labelledby="ep-{eid}-title">')
    a('  <div class="ep-top">')
    a(f'    <span class="ep-num">#{eid}</span>')
    a(f'    <h2 class="ep-title" id="ep-{eid}-title">{esc(ep["title"])}</h2>')
    a('  </div>')
    a(f'  <p class="ep-date">{esc(ep["checked"])} 확인 기준 · 변동 가능</p>')
    a(f'  <p class="ep-hook">{esc(ep["hook"])}</p>')
    a('  <ol class="items">')
    for idx, item in enumerate(ep["items"]):
        mark = item_mark(idx)
        a('    <li class="item">')
        a(f'      <span class="item-mark" aria-hidden="true">{mark}</span>')
        a('      <div class="item-main">')
        a(f'        <h3 class="item-name">{esc(item["name"])}</h3>')
        a('        <div class="item-figures">')
        a(f'          <p class="price">{esc(item["price"])}</p>')
        a(f'          <p class="unit">{esc(item["unit"])}</p>')
        a(f'          <p class="reviews">{esc(item["reviews"])}</p>')
        a('        </div>')
        a(
            f'        <a class="btn" href="{esc(item["url"])}" {EXTERNAL_ATTRS}'
            f' aria-label="{esc(item["name"])} {esc(item["price"])} 상품 보러 가기 (새 창)"'
            f'>{btn_label(item, mark)}</a>'
        )
        a('      </div>')
        a('    </li>')
    a('  </ol>')
    if ep.get("shorts"):
        a(
            f'  <a class="shorts" href="{esc(ep["shorts"])}" {EXTERNAL_ATTRS}'
            f' aria-label="#{eid} 비교 영상 보기 (새 창)">{PLAY_SVG}<span>비교 영상 보기</span></a>'
        )
    a('</section>')
    return "\n".join(out)


def build_html(data: dict) -> str:
    site = data["site"]
    episodes = sorted(data["episodes"], key=lambda e: int(e["id"]), reverse=True)

    chips = "\n    ".join(render_chip(ep) for ep in episodes)
    cards = "\n\n".join(render_card(ep) for ep in episodes)
    inline_json = json.dumps({"episodes": episodes}, ensure_ascii=False, separators=(",", ":"))
    inline_json = inline_json.replace("</", "<\\/")

    page_url = esc(site["pageUrl"])
    title = f'{esc(site["name"])} | {esc(site["tagline"])}'

    description = f'{site["tagline"]}. 번호별 비교 카드와 상품 링크를 한곳에 모았습니다.'

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index,follow">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f3f5f8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0e13" media="(prefers-color-scheme: dark)">
<link rel="canonical" href="{page_url}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(site["name"])}">
<meta property="og:title" content="{esc(site["name"])}">
<meta property="og:description" content="{esc(site["tagline"])}">
<meta property="og:url" content="{page_url}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(site["name"])}">
<meta name="twitter:description" content="{esc(site["tagline"])}">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="site-header">
    <div class="brand-row">
      <h1>{esc(site["name"])}</h1>
      <div class="brand-links">
        <a class="chan-link" href="{esc(site["youtubeUrl"])}" {CHANNEL_ATTRS} aria-label="{esc(site["name"])} {esc(site["youtubeLabel"])} {esc(site["handle"])} (새 창)">{PLAY_SVG}<span>{esc(site["youtubeLabel"])}</span></a>
        <a class="chan-link" href="{esc(site["tiktokUrl"])}" {CHANNEL_ATTRS} aria-label="{esc(site["name"])} {esc(site["tiktokLabel"])} {esc(site["handle"])} (새 창)">{NOTE_SVG}<span>{esc(site["tiktokLabel"])}</span></a>
      </div>
    </div>
    <p class="tagline">{esc(site["tagline"])}</p>
  </header>

  <aside class="disclosure" role="note" aria-label="대가성 고지">{esc(site["disclosure"])}</aside>

  <p class="jump-hint">{JUMP_HINT}</p>
  <nav class="jump" aria-label="번호 바로가기">
    {chips}
  </nav>

  <form class="lookup" id="lookup" role="search" aria-label="번호로 비교 찾기" action="#episodes">
    <label class="sr-only" for="lookup-input">비교 번호</label>
    <input id="lookup-input" name="num" type="text" inputmode="numeric" pattern="[0-9]*" maxlength="3" autocomplete="off" enterkeyhint="go" placeholder="번호로 찾기 (예: 3)">
    <button type="submit">찾기</button>
  </form>
  <p class="lookup-msg" id="lookup-msg" role="status" aria-live="polite"></p>

  <main id="episodes">
{cards}
  </main>

  <footer class="site-footer">
    <p>{esc(site["footerNote"])}</p>
    <p class="foot-brand">{esc(site["name"])} · <a href="{esc(site["youtubeUrl"])}" {CHANNEL_ATTRS}>{esc(site["youtubeLabel"])} {esc(site["handle"])}</a> · <a href="{esc(site["tiktokUrl"])}" {CHANNEL_ATTRS}>{esc(site["tiktokLabel"])} {esc(site["handle"])}</a></p>
  </footer>
</div>
<script id="episodes-data" type="application/json">{inline_json}</script>
<script>{JS}</script>
</body>
</html>
"""


def validate(html_text: str, data: dict) -> list[str]:
    errors: list[str] = []
    site = data["site"]
    episodes = sorted(data["episodes"], key=lambda e: int(e["id"]), reverse=True)

    # 금지어 / 허용 1회 단어
    for bad in FORBIDDEN_ANYWHERE:
        if bad in html_text:
            errors.append(f"금지 표현이 페이지에 있습니다: {bad!r}")
    once_count = html_text.count(ONCE_WORD)
    if once_count != 1:
        errors.append(f"'{ONCE_WORD}' 는 대가성 고지 문구에만 1회 나와야 합니다 (현재 {once_count}회)")
    disclosure = site["disclosure"]
    if html_text.count(disclosure) != 1:
        errors.append("대가성 고지 문구가 정확히 1회 들어 있지 않습니다")
    # 고지 문구 1회가 실제로 disclosure 블록 안인지
    if disclosure not in html_text:
        pass
    else:
        after = html_text.split(disclosure, 1)[1][:20]
        before = html_text.split(disclosure, 1)[0][-80:]
        if "</aside>" not in after or "disclosure" not in before:
            errors.append("대가성 고지 문구가 disclosure 배너 밖에 있습니다")

    # 필수 문자열
    for label, value in [
        ("사이트명", site["name"]),
        ("소개 문구", site["tagline"]),
        ("유튜브 URL", site["youtubeUrl"]),
        ("틱톡 URL", site["tiktokUrl"]),
        ("채널 핸들", site["handle"]),
        ("번호 바로가기 안내", JUMP_HINT),
        ("푸터 문구", site["footerNote"]),
        ("고지 문구", disclosure),
    ]:
        if value not in html_text:
            errors.append(f"{label} 누락: {value}")

    # 채널 링크(유튜브·틱톡)가 헤더와 푸터에 모두 있는지
    for label, url in [("유튜브", site["youtubeUrl"]), ("틱톡", site["tiktokUrl"])]:
        if html_text.count(f'href="{esc(url)}"') < 2:
            errors.append(f"{label} 채널 링크가 헤더·푸터에 모두 있지 않습니다")

    # 회차별 필수 값
    for ep in episodes:
        eid = int(ep["id"])
        for label, value in [
            ("제목", ep["title"]),
            ("확인 기준일", f'{ep["checked"]} 확인 기준 · 변동 가능'),
            ("훅", ep["hook"]),
        ]:
            if esc(value) not in html_text:
                errors.append(f"#{eid} {label} 누락: {value}")
        for item in ep["items"]:
            for key in ("name", "price", "unit", "reviews", "url"):
                if esc(item[key]) not in html_text:
                    errors.append(f"#{eid} 상품 값 누락({key}): {item[key]}")
        if ep.get("shorts") and esc(ep["shorts"]) not in html_text:
            errors.append(f"#{eid} 쇼츠 URL 누락: {ep['shorts']}")
        if f'id="ep-{eid}"' not in html_text:
            errors.append(f"#{eid} 카드 id 누락")

    # 카드 순서: 최신(큰 id)이 먼저
    positions = [html_text.find(f'id="ep-{int(ep["id"])}"') for ep in episodes]
    if any(p < 0 for p in positions) or positions != sorted(positions):
        errors.append("카드가 최신 번호 우선 순서로 배치되지 않았습니다")
    expected_order = [int(ep["id"]) for ep in episodes]
    found_order = [int(x) for x in re.findall(r'<section class="episode" id="ep-(\d+)"', html_text)]
    if found_order != expected_order:
        errors.append(f"카드 순서 불일치: {found_order} != {expected_order}")

    # 외부 링크 속성: 모든 외부 링크는 새 창 + noopener noreferrer,
    # 상품 버튼과 쇼츠 링크에는 sponsored 를 추가한다(채널 링크는 제외).
    ext_links = re.findall(r'<a\b[^>]*href="https?://[^"]+"[^>]*>', html_text)
    if not ext_links:
        errors.append("외부 링크가 하나도 없습니다")
    for tag in ext_links:
        if 'target="_blank"' not in tag:
            errors.append(f"외부 링크에 target=_blank 없음: {tag[:120]}")
        if 'rel="noopener noreferrer' not in tag:
            errors.append(f"외부 링크에 rel 속성 없음: {tag[:120]}")
        if ('class="btn"' in tag or 'class="shorts"' in tag) and 'rel="noopener noreferrer sponsored"' not in tag:
            errors.append(f"상품·영상 링크에 sponsored 없음: {tag[:120]}")

    # 상품 버튼 문구 확인: '① {가격} 상품 보러 가기' 형식(번호·가격으로 상품 구분)
    btns = re.findall(r'<a class="btn"[^>]*>(.*?)</a>', html_text)
    expected_btns = [
        btn_label(item, item_mark(idx))
        for ep in episodes
        for idx, item in enumerate(ep["items"])
    ]
    total_items = len(expected_btns)
    if btns != expected_btns:
        errors.append(f"상품 버튼 문구 불일치: {btns} != {expected_btns}")
    # 상품 단축링크가 상품 수만큼 그대로 들어 있는지(href 1회씩, 링크 클릭 없이 문자열만 검사)
    btn_urls = re.findall(r'<a class="btn" href="(https://link\.coupang\.com/[^"]+)"', html_text)
    expected_urls = [item["url"] for ep in episodes for item in ep["items"]]
    if btn_urls != expected_urls:
        errors.append("상품 버튼 단축링크 목록이 데이터와 다릅니다")

    # 번호 바로가기 칩
    for ep in episodes:
        eid = int(ep["id"])
        if f'href="#ep-{eid}"' not in html_text:
            errors.append(f"#{eid} 바로가기 칩 누락")
    chip_order = [int(x) for x in re.findall(r'<a class="chip" href="#ep-(\d+)"', html_text)]
    if chip_order != expected_order:
        errors.append(f"칩 순서 불일치: {chip_order} != {expected_order}")

    # 인라인 JSON 이 유효한지
    m = re.search(r'<script id="episodes-data" type="application/json">(.*?)</script>', html_text, re.S)
    if not m:
        errors.append("인라인 JSON 스크립트 누락")
    else:
        try:
            json.loads(m.group(1))
        except json.JSONDecodeError as exc:
            errors.append(f"인라인 JSON 파싱 실패: {exc}")

    return errors


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    site = data["site"]
    episodes = data["episodes"]

    # 기본 데이터 검사
    if not site.get("tiktokUrl", "").startswith("https://www.tiktok.com/"):
        print("오류: 틱톡 채널 URL 형식이 아닙니다", file=sys.stderr)
        return 1
    ids = [int(ep["id"]) for ep in episodes]
    if len(ids) != len(set(ids)):
        print("오류: episodes id 중복", file=sys.stderr)
        return 1
    for ep in episodes:
        if len(ep.get("items", [])) != 2:
            print(f"오류: #{ep['id']} 상품이 2종이 아닙니다", file=sys.stderr)
            return 1
        for item in ep["items"]:
            if not item.get("url", "").startswith("https://link.coupang.com/"):
                print(f"오류: #{ep['id']} 상품 링크가 단축링크가 아닙니다: {item.get('url')}", file=sys.stderr)
                return 1
        if ep.get("shorts") and not ep["shorts"].startswith("https://youtube.com/shorts/"):
            print(f"오류: #{ep['id']} 쇼츠 링크 형식이 아닙니다: {ep['shorts']}", file=sys.stderr)
            return 1

    html_text = build_html(data)
    errors = validate(html_text, data)
    if errors:
        for e in errors:
            print("검증 실패:", e, file=sys.stderr)
        return 1

    OUT_PATH.write_text(html_text, encoding="utf-8")
    print(f"빌드 완료: {OUT_PATH} ({len(html_text):,} bytes)")
    print("회차 순서:", ", ".join(f"#{int(ep['id'])}" for ep in sorted(episodes, key=lambda e: int(e["id"]), reverse=True)))
    print(f"검증 통과: 금지 표현 0건, '{ONCE_WORD}' 1회(고지 문구), 외부 링크/버튼/칩/JSON 정상")
    print(f"상품 단축링크 {sum(len(ep['items']) for ep in episodes)}개(href) + 인라인 JSON 동일 값 보존")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
