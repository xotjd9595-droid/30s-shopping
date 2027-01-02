#!/usr/bin/env python3
"""30초 쇼핑비교 번호별 상품 링크 페이지 빌드 스크립트.

    python3 build.py

data/episodes.json → index.html (정적 HTML, GitHub Pages가 그대로 서빙).

새 회차(EP20~)는 data/episodes.json 의 episodes 배열에 항목을 추가하고 다시 실행한다.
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
# 채널 링크(유튜브)는 제휴 링크가 아니므로 sponsored 를 붙이지 않는다.
CHANNEL_ATTRS = 'target="_blank" rel="noopener noreferrer"'

PLAY_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path fill="currentColor" d="M8 5.2v13.6L19.5 12 8 5.2Z"></path></svg>'
)

SEARCH_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8"'
    ' stroke-linecap="round" aria-hidden="true" focusable="false">'
    '<circle cx="10.5" cy="10.5" r="6.6"></circle><path d="m15.6 15.6 4.9 4.9"></path></svg>'
)

JUMP_HINT = "영상 속 #번호를 누르거나, 번호·키워드로 찾아보세요"

# 상품 실사 썸네일: 이 회차부터는 images/ep{NN}-{1|2}.jpg 가 있다.
IMAGE_FIRST_EPISODE = 8
IMAGE_LAST_EPISODE = 19
# 최상단 최신 회차 2개는 즉시 로드(eager), 나머지는 lazy
EAGER_COUNT = 2

CSS = r"""
:root{
  color-scheme:light dark;
  /* 30초 쇼핑비교 브랜드 4색 + 브라운 */
  --red:#E63946;
  --yellow:#FFC40C;
  --green:#2EC466;
  --blue:#2185F4;
  --brown:#3A261C;
  --blue-strong:#1768CF;
  --bg:#F2F5FA;
  --surface:#ffffff;
  --surface-2:#F6F8FB;
  --bar-bg:rgba(255,255,255,.94);
  --text:#22262E;
  --heading:#3A261C;
  --muted:#5B6676;
  --border:#DCE2EC;
  --brand-30:#3A261C;
  --brand-shop:#E63946;
  --brand-cmp:#2185F4;
  /* ① 블루 */
  --i1:#2185F4;
  --i1-dark:#1768CF;
  --i1-soft:#F1F7FF;
  --i1-border:#C4DCFC;
  /* ② 레드 */
  --i2:#E63946;
  --i2-dark:#C22431;
  --i2-soft:#FFF4F5;
  --i2-border:#F8C9CE;
  --hook-bg:#FFF7DB;
  --hook-border:#FFC40C;
  --warn-bg:#FFF6D9;
  --warn-border:#EFC044;
  --warn-text:#3A261C;
  --ring:rgba(33,133,244,.30);
  --shadow:0 1px 2px rgba(58,38,28,.05),0 8px 22px rgba(58,38,28,.07);
  --bar:54px;
}
@media (prefers-color-scheme:dark){
  :root{
    --bg:#0D1015;
    --surface:#161B22;
    --surface-2:#1B222B;
    --bar-bg:rgba(22,27,34,.94);
    --text:#E8EDF4;
    --heading:#F5F1EA;
    --muted:#9FAAB8;
    --border:#2B3440;
    --blue-strong:#8BBCFF;
    --brand-30:#F5F1EA;
    --brand-shop:#FF7B86;
    --brand-cmp:#6FAEFF;
    --i1:#3D8FF5;
    --i1-dark:#8BBCFF;
    --i1-soft:#121E2E;
    --i1-border:#243F66;
    --i2:#F05561;
    --i2-dark:#FF9AA2;
    --i2-soft:#2A1719;
    --i2-border:#5C2A30;
    --hook-bg:#2A230F;
    --hook-border:#B99010;
    --warn-bg:#2A220D;
    --warn-border:#8F7315;
    --warn-text:#FFE9AE;
    --ring:rgba(111,174,255,.38);
    --shadow:0 1px 2px rgba(0,0,0,.5),0 8px 24px rgba(0,0,0,.4);
  }
}
*,*::before,*::after{box-sizing:border-box}
[hidden]{display:none !important}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--text);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Noto Sans CJK KR","Malgun Gothic","Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;font-size:16px;line-height:1.5;word-break:keep-all;overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
.wrap{max-width:640px;margin:0 auto;padding:10px 12px calc(28px + env(safe-area-inset-bottom))}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}

/* ── 헤더: 화이트 + 4색 캡슐 바 ─────────────────────────── */
.site-header{position:relative;padding:13px 14px 12px;border-radius:20px;border:1px solid var(--border);box-shadow:var(--shadow);
  background:
    radial-gradient(circle at 0% 0%, rgba(230,57,70,.12), transparent 34%),
    radial-gradient(circle at 100% 0%, rgba(255,196,12,.20), transparent 36%),
    radial-gradient(circle at 0% 100%, rgba(46,196,102,.12), transparent 34%),
    radial-gradient(circle at 100% 100%, rgba(33,133,244,.12), transparent 36%),
    var(--surface)}
.hero{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px 10px}
.hero-main{min-width:0;flex:1 1 auto}
.caps{display:flex;gap:4px;margin:0 0 6px}
.caps i{display:block;width:26px;height:5px;border-radius:999px}
.caps i:nth-child(1){background:var(--red)}
.caps i:nth-child(2){background:var(--yellow)}
.caps i:nth-child(3){background:var(--green)}
.caps i:nth-child(4){background:var(--blue)}
.brand{margin:0;font-size:1.42rem;line-height:1.15;font-weight:800;letter-spacing:-.03em;white-space:nowrap;color:var(--brand-30)}
.brand .b-shop{color:var(--brand-shop)}
.brand .b-cmp{color:var(--brand-cmp)}
.tagline{margin:4px 0 0;color:var(--muted);font-size:.78rem;font-weight:600;line-height:1.35}
.brand-links{display:flex;align-items:center;gap:6px;margin-left:auto}
.chan-link{flex:none;display:inline-flex;align-items:center;gap:4px;min-height:36px;padding:6px 10px;border-radius:999px;border:1.5px solid var(--border);background:var(--surface);color:var(--heading);font-size:.76rem;font-weight:800;letter-spacing:-.01em;text-decoration:none;line-height:1;white-space:nowrap}
.chan-link svg{width:14px;height:14px}
.chan-link svg{flex:none;color:var(--red)}
.chan-link:hover,.chan-link:focus-visible{border-color:var(--blue);color:var(--blue-strong)}
.chan-link:focus-visible{outline:3px solid var(--blue);outline-offset:2px}

/* ── 대가성 고지: 컴팩트 배지 ───────────────────────────── */
.disclosure{margin:8px 0 0;padding:8px 12px;border-radius:12px;background:var(--warn-bg);border:1px solid var(--warn-border);border-left:4px solid var(--yellow);color:var(--warn-text);font-size:.78rem;font-weight:700;line-height:1.4}

/* ── 고정 슬림 바: 번호 칩 + 검색 ───────────────────────── */
.topbar{position:sticky;top:0;z-index:40;margin:8px -12px 0;padding:6px 12px;background:var(--bar-bg);border-top:1px solid var(--border);border-bottom:1px solid var(--border);-webkit-backdrop-filter:saturate(1.5) blur(10px);backdrop-filter:saturate(1.5) blur(10px);box-shadow:0 4px 14px rgba(58,38,28,.08)}
.topbar-in{display:flex;align-items:center;gap:8px;min-width:0;max-width:960px;margin:0 auto}
.jump{display:flex;gap:6px;min-width:0;flex:1 1 auto;overflow-x:auto;-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain;scrollbar-width:none;padding:2px 1px}
.jump::-webkit-scrollbar{display:none}
.chip{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:38px;padding:5px 11px;border-radius:999px;border:1.5px solid var(--border);background:var(--surface);color:var(--heading);font-size:.95rem;font-weight:800;line-height:1;text-decoration:none;white-space:nowrap}
.chip:hover,.chip:focus-visible{border-color:var(--blue);color:var(--blue-strong);background:var(--i1-soft)}
.chip:focus-visible{outline:3px solid var(--blue);outline-offset:-2px}
.lookup{flex:0 0 auto;position:relative;display:flex;align-items:center}
.lookup input{width:148px;height:38px;margin:0;padding:6px 38px 6px 12px;border-radius:999px;border:1.5px solid var(--border);background:var(--surface);color:var(--text);font:inherit;font-size:16px;font-weight:600;line-height:1.1;-webkit-appearance:none;appearance:none}
.lookup input::-webkit-search-cancel-button,.lookup input::-webkit-search-decoration{-webkit-appearance:none;appearance:none;display:none}
.lookup input::placeholder{color:var(--muted);opacity:1;font-weight:600}
.lookup input:focus{outline:none;border-color:var(--blue);box-shadow:0 0 0 3px var(--ring)}
.lookup-go{position:absolute;right:2px;top:2px;width:34px;height:34px;display:inline-flex;align-items:center;justify-content:center;padding:0;border:0;border-radius:999px;background:var(--blue);color:#fff;cursor:pointer}
.lookup-go:hover{filter:brightness(1.08)}
.lookup-go:focus-visible{outline:3px solid var(--blue-strong);outline-offset:2px}
.lookup-bar{display:flex;align-items:center;justify-content:space-between;gap:8px;max-width:960px;margin:5px auto 0;font-size:.78rem;font-weight:700;color:var(--muted);line-height:1.3}
.lookup-reset{flex:none;min-height:30px;padding:4px 12px;border-radius:999px;border:1.5px solid var(--blue);background:var(--surface);color:var(--blue-strong);font:inherit;font-size:.78rem;font-weight:800;cursor:pointer;line-height:1.1}
.lookup-reset:hover{background:var(--i1-soft)}
.lookup-reset:focus-visible{outline:3px solid var(--blue);outline-offset:2px}

.jump-hint{margin:10px 2px 0;color:var(--muted);font-size:.8rem;font-weight:700;line-height:1.4}

/* ── 회차 카드 ───────────────────────────────────────────── */
#episodes{display:flex;flex-direction:column;gap:14px;margin-top:10px}
.episode{position:relative;background:var(--surface);border:2px solid var(--border);border-radius:20px;padding:12px 12px 12px;box-shadow:var(--shadow);scroll-margin-top:calc(var(--bar) + 14px);transition:box-shadow .2s ease,border-color .2s ease}
.episode:target,.episode.flash{border-color:transparent;background:linear-gradient(var(--surface),var(--surface)) padding-box,linear-gradient(100deg,var(--red) 0%,var(--yellow) 28%,var(--green) 58%,var(--blue) 100%) border-box;box-shadow:0 0 0 4px var(--ring),0 12px 28px rgba(33,133,244,.20)}
.ep-top{display:flex;align-items:center;flex-wrap:wrap;gap:5px 7px}
.ep-num{display:inline-flex;align-items:center;justify-content:center;min-height:28px;padding:2px 11px;border-radius:999px;background:var(--blue);color:#fff;font-size:.92rem;font-weight:800;line-height:1.3;letter-spacing:.01em}
.ep-badge{display:inline-flex;align-items:center;min-height:24px;padding:2px 9px;border-radius:999px;background:var(--yellow);color:#3A261C;font-size:.76rem;font-weight:800;line-height:1.3;letter-spacing:.02em}
.ep-date{margin:0 0 0 auto;color:var(--muted);font-size:.72rem;font-weight:600;line-height:1.3}
.ep-title{margin:7px 0 0;font-size:1.06rem;font-weight:800;line-height:1.34;letter-spacing:-.015em;color:var(--heading)}
.ep-hook{margin:8px 0 0;padding:7px 10px;border-left:4px solid var(--hook-border);border-radius:10px;background:var(--hook-bg);color:var(--heading);font-size:.95rem;font-weight:800;line-height:1.4}

/* ── 상품 비교 카드 ──────────────────────────────────────── */
.items{list-style:none;display:flex;flex-direction:column;gap:10px;margin:10px 0 0;padding:0}
.item{--c:var(--i1);--c-dark:var(--i1-dark);--c-soft:var(--i1-soft);--c-border:var(--i1-border);display:flex;flex-direction:column;min-width:0;padding:10px;border-radius:16px;border:1.5px solid var(--c-border);background:var(--c-soft)}
.item--2{--c:var(--i2);--c-dark:var(--i2-dark);--c-soft:var(--i2-soft);--c-border:var(--i2-border)}
.item-head{display:flex;align-items:flex-start;gap:10px;min-width:0;margin-bottom:10px}
.item-head.no-fig{gap:0}
.item-fig{flex:0 0 auto;width:100px;height:100px;border-radius:14px;border:1.5px solid var(--c-border);background:#fff;overflow:hidden;display:flex;align-items:center;justify-content:center}
.item-fig img{display:block;width:100%;height:100%;object-fit:contain;background:#fff}
.item-main{flex:1 1 auto;min-width:0}
.item-name{margin:0;font-size:.96rem;font-weight:700;line-height:1.38;letter-spacing:-.005em;color:var(--text)}
.item-mark{display:inline-flex;align-items:center;justify-content:center;width:21px;height:21px;margin-right:5px;border-radius:999px;background:var(--c);color:#fff;font-size:.8rem;font-weight:800;line-height:1;position:relative;top:-1px;letter-spacing:0}
.item-figures{display:flex;flex-wrap:wrap;align-items:baseline;gap:3px 8px;margin-top:4px}
.price{margin:0;font-size:1.45rem;font-weight:800;line-height:1.15;letter-spacing:-.02em;color:var(--c-dark);white-space:nowrap}
.unit{margin:0;flex:1 1 100%;font-size:.79rem;font-weight:600;line-height:1.45;color:var(--muted)}
.reviews{margin:0;flex:1 1 100%;font-size:.75rem;font-weight:800;line-height:1.35;color:var(--c-dark)}
.btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:54px;margin-top:auto;padding:10px 10px;border-radius:16px;background:var(--c);color:#fff;font-size:clamp(.95rem,4.9vw,1.2rem);font-weight:800;letter-spacing:-.01em;line-height:1.15;text-decoration:none;white-space:nowrap;box-shadow:0 4px 12px rgba(33,38,60,.16);transition:filter .15s ease,transform .05s ease}
.btn:hover{filter:brightness(1.07)}
.btn:active{transform:translateY(1px)}
.btn:focus-visible{outline:3px solid var(--c-dark);outline-offset:2px}
.shorts{display:flex;align-items:center;justify-content:center;gap:7px;min-height:44px;margin-top:10px;padding:8px 14px;border-radius:14px;border:1.5px solid var(--border);background:var(--surface);color:var(--heading);font-size:.9rem;font-weight:800;text-decoration:none;line-height:1.2}
.shorts svg{flex:none;color:var(--red)}
.shorts:hover,.shorts:focus-visible{border-color:var(--blue);color:var(--blue-strong)}
.shorts:focus-visible{outline:3px solid var(--blue);outline-offset:2px}

.site-footer{margin-top:24px;padding:16px 2px 0;border-top:1px solid var(--border);color:var(--muted);font-size:.8rem;line-height:1.65}
.site-footer p{margin:0}
.site-footer .foot-brand{margin-top:8px;font-weight:800;color:var(--heading)}
.site-footer a{color:var(--blue-strong);text-decoration:underline;text-underline-offset:2px}

/* ── PC: 2열 비교 카드 ──────────────────────────────────── */
@media (min-width:720px){
  .wrap{max-width:960px;padding:10px 24px calc(36px + env(safe-area-inset-bottom))}
  .site-header{padding:12px 26px 11px;border-radius:22px}
  .caps{gap:6px;margin-bottom:6px}
  .caps i{width:42px;height:7px}
  .brand{font-size:2.05rem}
  .tagline{margin-top:4px;font-size:.92rem}
  .chan-link{min-height:44px;padding:8px 18px;font-size:.9rem;gap:7px}
  .chan-link svg{width:18px;height:18px}
  .disclosure{margin-top:6px;padding:7px 14px;font-size:.84rem}
  .topbar{top:6px;margin:8px 0 0;padding:5px 12px;border:1px solid var(--border);border-radius:18px}
  .topbar-in{gap:12px}
  .chip{min-width:50px;min-height:38px;padding:6px 14px;font-size:.98rem}
  .lookup input{width:220px;height:38px;padding:6px 40px 6px 14px;font-size:.95rem}
  .lookup-go{width:34px;height:34px}
  .jump-hint{margin-top:6px;font-size:.85rem}
  #episodes{gap:16px;margin-top:6px}
  .episode{padding:12px 16px 12px;border-radius:22px;scroll-margin-top:calc(var(--bar) + 24px)}
  .ep-top{gap:6px 9px}
  .ep-num{min-height:28px;padding:2px 12px;font-size:.96rem}
  .ep-badge{min-height:24px;padding:2px 10px;font-size:.78rem}
  .ep-date{font-size:.8rem}
  .ep-title{margin-top:4px;font-size:1.24rem}
  .ep-hook{margin-top:6px;padding:7px 12px;font-size:1.02rem}
  .items{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:8px;align-items:stretch}
  .item{padding:12px 14px;border-radius:18px}
  .item-head{flex-direction:column;align-items:center;gap:8px;margin-bottom:8px;text-align:center}
  .item-fig{width:180px;height:180px;border-radius:18px}
  .item-main{width:100%}
  .item-name{font-size:.96rem;line-height:1.4}
  .item-figures{justify-content:center;margin-top:6px}
  .price{font-size:1.62rem}
  .unit{font-size:.81rem;line-height:1.45}
  .reviews{font-size:.77rem}
  .btn{min-height:54px;font-size:1.1rem}
  .shorts{min-height:44px;margin-top:10px;font-size:.94rem}
  .site-footer{margin-top:28px;font-size:.84rem}
}
"""

JS = r"""
(function () {
  'use strict';
  var bar = document.getElementById('topbar');
  var form = document.getElementById('lookup');
  var input = document.getElementById('lookup-input');
  var msgEl = document.getElementById('lookup-msg');
  var msgBar = document.getElementById('lookup-bar');
  var resetBtn = document.getElementById('lookup-reset');
  var episodes = Array.prototype.slice.call(document.querySelectorAll('.episode'));
  var chips = Array.prototype.slice.call(document.querySelectorAll('.chip'));
  if (!form || !input || !episodes.length) return;

  var state = { filtering: false };
  var root = document.documentElement;

  function syncBarHeight() {
    if (!bar) return;
    root.style.setProperty('--bar', Math.round(bar.getBoundingClientRect().height) + 'px');
  }
  syncBarHeight();
  if (window.ResizeObserver && bar) {
    new ResizeObserver(syncBarHeight).observe(bar);
  }
  window.addEventListener('resize', syncBarHeight);

  var cards = episodes.map(function (el) {
    var id = el.getAttribute('data-episode') || '';
    var txt = (el.textContent || '').toLowerCase().replace(/\s+/g, '');
    return { el: el, id: id, hay: txt + '|#' + id };
  });

  function setMsg(text, showReset) {
    if (msgEl) msgEl.textContent = text || '';
    if (resetBtn) resetBtn.hidden = !showReset;
    if (msgBar) msgBar.hidden = !text;
  }

  function clearFilter(clearInput) {
    state.filtering = false;
    for (var i = 0; i < episodes.length; i++) episodes[i].hidden = false;
    for (var j = 0; j < chips.length; j++) chips[j].hidden = false;
    if (clearInput) input.value = '';
    setMsg('', false);
  }

  function applyFilter(raw) {
    var q = String(raw || '').toLowerCase().replace(/\s+/g, '');
    if (!q) { clearFilter(false); return; }
    var hits = 0;
    var shown = {};
    for (var i = 0; i < cards.length; i++) {
      var ok = cards[i].hay.indexOf(q) !== -1;
      cards[i].el.hidden = !ok;
      if (ok) { hits++; shown[cards[i].id] = true; }
    }
    for (var j = 0; j < chips.length; j++) {
      chips[j].hidden = !shown[chips[j].getAttribute('data-ep')];
    }
    state.filtering = hits > 0;
    var label = String(raw).trim();
    if (hits > 0) {
      setMsg('\u2018' + label + '\u2019 ' + hits + '\uac1c \ube44\uad50\ub97c \ucc3e\uc558\uc2b5\ub2c8\ub2e4.', true);
    } else {
      setMsg('\u2018' + label + '\u2019 \uc77c\uce58\ud558\ub294 \ube44\uad50\uac00 \uc5c6\uc2b5\ub2c8\ub2e4. \ub2e4\ub978 \ud0a4\uc6cc\ub4dc\ub85c \ucc3e\uc544\ubcf4\uc138\uc694.', true);
    }
  }

  function flashEl(el) {
    el.classList.remove('flash');
    void el.offsetWidth;
    el.classList.add('flash');
    window.setTimeout(function () { el.classList.remove('flash'); }, 2200);
  }

  function scrollToEl(el, smooth) {
    if (!el || !el.scrollIntoView) return;
    el.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' });
  }

  function jumpTo(numStr) {
    var n = parseInt(numStr, 10);
    var el = document.getElementById('ep-' + n);
    if (!n || !el) {
      setMsg('#' + (n || numStr) + ' \ubc88 \ube44\uad50\ub294 \uc544\uc9c1 \uc5c6\uc2b5\ub2c8\ub2e4.', false);
      return;
    }
    clearFilter(true);
    input.blur && input.blur();
    scrollToEl(el, true);
    flashEl(el);
    if (window.history && history.replaceState) history.replaceState(null, '', '#ep-' + n);
  }

  function digitsOnly(raw) {
    return String(raw).trim().replace(/^#/, '').replace(/\s+/g, '');
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var raw = input.value.trim();
    if (!raw) { clearFilter(true); return; }
    var d = digitsOnly(raw);
    if (/^\d+$/.test(d)) { jumpTo(d); return; }
    applyFilter(raw);
  });

  input.addEventListener('input', function () {
    var raw = input.value.trim();
    if (!raw) { clearFilter(false); return; }
    var d = digitsOnly(raw);
    if (/^\d+$/.test(d)) {
      if (state.filtering) clearFilter(false);
      return;
    }
    applyFilter(raw);
  });

  input.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && input.value) {
      e.preventDefault();
      clearFilter(true);
    }
  });

  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      clearFilter(true);
      if (input.focus) input.focus();
    });
  }

  function goHash(id) {
    var el = document.getElementById('ep-' + id);
    if (!el) return;
    if (el.hidden) clearFilter(true);
    scrollToEl(el, true);
    flashEl(el);
  }

  for (var c = 0; c < chips.length; c++) {
    (function (chip) {
      chip.addEventListener('click', function (e) {
        var id = chip.getAttribute('data-ep');
        var el = document.getElementById('ep-' + id);
        if (!el || el.hidden) return;
        e.preventDefault();
        goHash(id);
        if (window.history && history.pushState) history.pushState(null, '', '#ep-' + id);
      });
    })(chips[c]);
  }

  var lastHash = location.hash;
  function onHashChange() {
    if (location.hash === lastHash) return;
    lastHash = location.hash;
    var m = /^#ep-(\d+)$/.exec(location.hash || '');
    if (m) goHash(m[1]);
  }
  window.addEventListener('hashchange', onHashChange);
  window.addEventListener('popstate', onHashChange);

  // 첫 진입 시 해시(#ep-N)가 있으면 고정 바 높이를 반영해 다시 맞춘다
  function settleHash() {
    var m = /^#ep-(\d+)$/.exec(location.hash || '');
    if (!m) return;
    var el = document.getElementById('ep-' + m[1]);
    if (el) scrollToEl(el, false);
  }
  window.setTimeout(function () { syncBarHeight(); settleHash(); }, 60);
})();
"""


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def item_mark(idx: int) -> str:
    return MARKS[idx] if idx < len(MARKS) else str(idx + 1)


def btn_label(item: dict, mark: str) -> str:
    """상품 버튼 문구: 번호·가격으로 어느 상품인지 바로 구분되게 한다."""
    return f"{mark} {item['price']} · 상품 보러 가기 →"


def brand_html(name: str) -> str:
    """"30초 쇼핑비교" → 30초(브라운) + 쇼핑(레드) + 비교(블루)."""
    m = re.match(r"^(30초)\s+(쇼핑)(비교)$", name)
    if not m:
        return esc(name)
    return (
        f'<span class="b-30">{esc(m.group(1))}</span> '
        f'<span class="b-shop">{esc(m.group(2))}</span><span class="b-cmp">{esc(m.group(3))}</span>'
    )


def render_chip(ep: dict) -> str:
    eid = int(ep["id"])
    return f'<a class="chip" href="#ep-{eid}" data-ep="{eid}" aria-label="#{eid} 바로가기">#{eid}</a>'


def render_item(ep: dict, idx: int, item: dict, eager: bool) -> list[str]:
    eid = int(ep["id"])
    mark = item_mark(idx)
    cls = "item item--1" if idx == 0 else "item item--2"
    image = item.get("image")
    out: list[str] = []
    a = out.append
    a(f'    <li class="{cls}">')
    if image:
        loading = "eager" if eager else "lazy"
        a('      <div class="item-head">')
        a(
            f'        <div class="item-fig"><img src="{esc(image)}" alt="" width="400" height="400"'
            f' loading="{loading}" decoding="async"></div>'
        )
        a('        <div class="item-main">')
    else:
        a('      <div class="item-head no-fig">')
        a('        <div class="item-main">')
    a(f'          <h3 class="item-name"><span class="item-mark" aria-hidden="true">{mark}</span>{esc(item["name"])}</h3>')
    a('          <div class="item-figures">')
    a(f'            <p class="price">{esc(item["price"])}</p>')
    a(f'            <p class="unit">{esc(item["unit"])}</p>')
    a(f'            <p class="reviews">{esc(item["reviews"])}</p>')
    a('          </div>')
    a('        </div>')
    a('      </div>')
    a(
        f'      <a class="btn" href="{esc(item["url"])}" {EXTERNAL_ATTRS}'
        f' aria-label="{esc(item["name"])} {esc(item["price"])} 상품 보러 가기 (새 창)"'
        f'>{esc(btn_label(item, mark))}</a>'
    )
    a('    </li>')
    return out


def render_card(ep: dict, latest: bool, eager: bool) -> str:
    eid = int(ep["id"])
    out: list[str] = []
    a = out.append
    a(f'<section class="episode" id="ep-{eid}" data-episode="{eid}" aria-labelledby="ep-{eid}-title">')
    a('  <div class="ep-top">')
    a(f'    <span class="ep-num">#{eid}</span>')
    if latest:
        a('    <span class="ep-badge">최신</span>')
    a(f'    <p class="ep-date">{esc(ep["checked"])} 확인 기준 · 변동 가능</p>')
    a('  </div>')
    a(f'  <h2 class="ep-title" id="ep-{eid}-title">{esc(ep["title"])}</h2>')
    a(f'  <p class="ep-hook">{esc(ep["hook"])}</p>')
    a('  <ol class="items">')
    for idx, item in enumerate(ep["items"]):
        out.extend(render_item(ep, idx, item, eager))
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
    cards = "\n\n".join(
        render_card(ep, latest=(i == 0), eager=(i < EAGER_COUNT)) for i, ep in enumerate(episodes)
    )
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
<meta name="theme-color" content="#F2F5FA" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0D1015" media="(prefers-color-scheme: dark)">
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
    <div class="hero">
      <div class="hero-main">
        <div class="caps" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
        <h1 class="brand" aria-label="{esc(site["name"])}">{brand_html(site["name"])}</h1>
        <p class="tagline">{esc(site["tagline"])}</p>
      </div>
      <div class="brand-links">
        <a class="chan-link" href="{esc(site["youtubeUrl"])}" {CHANNEL_ATTRS} aria-label="{esc(site["name"])} YouTube {esc(site["handle"])} (새 창)">{PLAY_SVG}<span>YouTube {esc(site["handle"])}</span></a>
      </div>
    </div>
  </header>

  <div class="topbar" id="topbar">
    <div class="topbar-in">
      <nav class="jump" aria-label="번호 바로가기">
    {chips}
      </nav>
      <form class="lookup" id="lookup" role="search" aria-label="번호·키워드로 비교 찾기" action="#episodes">
        <label class="sr-only" for="lookup-input">번호 또는 키워드로 찾기 (예: 19, 청소기, 충전기)</label>
        <input id="lookup-input" name="q" type="search" maxlength="30" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" placeholder="번호·키워드" aria-label="번호 또는 키워드로 찾기">
        <button class="lookup-go" type="submit" aria-label="찾기">{SEARCH_SVG}</button>
      </form>
    </div>
    <div class="lookup-bar" id="lookup-bar" hidden>
      <span id="lookup-msg" role="status" aria-live="polite"></span>
      <button class="lookup-reset" id="lookup-reset" type="button" hidden>초기화</button>
    </div>
  </div>

  <aside class="disclosure" role="note" aria-label="대가성 고지">{esc(site["disclosure"])}</aside>

  <p class="jump-hint">{JUMP_HINT}</p>

  <main id="episodes">
{cards}
  </main>

  <footer class="site-footer">
    <p>{esc(site["footerNote"])}</p>
    <p class="foot-brand">{esc(site["name"])} · <a href="{esc(site["youtubeUrl"])}" {CHANNEL_ATTRS}>YouTube {esc(site["handle"])}</a></p>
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
    expected_order = [int(ep["id"]) for ep in episodes]
    top_ids = expected_order[:EAGER_COUNT]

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
    # 고지 문구 1회가 실제로 disclosure(aside) 블록 안에 있는지
    m_disc = re.search(r'<aside class="disclosure"[^>]*>(.*?)</aside>', html_text, re.S)
    if not m_disc:
        errors.append("대가성 고지 배지(aside.disclosure) 누락")
    elif m_disc.group(1).strip() != disclosure:
        errors.append("대가성 고지 배지 안의 문구가 데이터와 다릅니다")

    # 필수 문자열
    for label, value in [
        ("사이트명", site["name"]),
        ("소개 문구", site["tagline"]),
        ("유튜브 URL", site["youtubeUrl"]),
        ("채널 핸들", site["handle"]),
        ("번호 바로가기 안내", JUMP_HINT),
        ("푸터 문구", site["footerNote"]),
        ("고지 문구", disclosure),
        ("최신 배지", "최신"),
    ]:
        if value not in html_text:
            errors.append(f"{label} 누락: {value}")

    # 브랜드 타이틀 컬러 스팬(쇼핑 레드 · 비교 블루)과 4색 캡슐 바
    for needle in ('<span class="b-shop">쇼핑</span>', '<span class="b-cmp">비교</span>', 'class="caps"'):
        if needle not in html_text:
            errors.append(f"브랜드 타이틀 요소 누락: {needle}")
    for color in ("#E63946", "#FFC40C", "#2EC466", "#2185F4"):
        if color not in html_text:
            errors.append(f"브랜드 컬러 토큰 누락: {color}")

    # 틱톡은 페이지에서 완전히 제외
    if "tiktok" in html_text.lower() or "틱톡" in html_text:
        errors.append("틱톡 링크/문구가 페이지에 남아 있습니다")

    # 채널 링크(유튜브)가 헤더와 푸터에 모두 있는지
    if html_text.count(f'href="{esc(site["youtubeUrl"])}"') < 2:
        errors.append("유튜브 채널 링크가 헤더·푸터에 모두 있지 않습니다")

    # 최신 배지는 최상단 회차 1곳에만
    if html_text.count(">최신<") != 1:
        errors.append(f"'최신' 배지가 정확히 1회가 아닙니다 (현재 {html_text.count('>최신<')}회)")
    if f'<span class="ep-badge">최신</span>' not in html_text:
        errors.append("'최신' 배지 마크업 누락")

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
    found_order = [int(x) for x in re.findall(r'<section class="episode" id="ep-(\d+)"', html_text)]
    if found_order != expected_order:
        errors.append(f"카드 순서 불일치: {found_order} != {expected_order}")

    # 최신 배지가 최상단 카드(#19) 안에 있는지
    top_section = re.search(r'<section class="episode" id="ep-\d+"[^>]*>.*?</section>', html_text, re.S)
    if not top_section or ">최신<" not in top_section.group(0):
        errors.append("'최신' 배지가 최상단 회차 카드에 있지 않습니다")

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
        cls_m = re.search(r'class="([^"]*)"', tag)
        classes = cls_m.group(1).split() if cls_m else []
        if ("btn" in classes or "shorts" in classes) and 'rel="noopener noreferrer sponsored"' not in tag:
            errors.append(f"상품·영상 링크에 sponsored 없음: {tag[:120]}")
        if "chan-link" in classes and "sponsored" in tag:
            errors.append(f"채널 링크에 sponsored 가 붙었습니다: {tag[:120]}")

    # 상품 버튼 문구 확인: '① {가격} · 상품 보러 가기 →' 형식
    btns = re.findall(r'<a class="btn[^"]*"[^>]*>(.*?)</a>', html_text)
    expected_btns = [
        btn_label(item, item_mark(idx))
        for ep in episodes
        for idx, item in enumerate(ep["items"])
    ]
    if btns != expected_btns:
        errors.append(f"상품 버튼 문구 불일치: {btns[:2]} != {expected_btns[:2]}")
    # 1번 상품 버튼은 item--1(블루), 2번 상품 버튼은 item--2(레드) 안에 있어야 한다
    btn_slots = re.findall(r'<li class="item item--(\d)">.*?<a class="btn"[^>]*>', html_text, re.S)
    if btn_slots != ["1", "2"] * len(episodes):
        errors.append("상품 버튼의 1번(블루)/2번(레드) 배치가 데이터와 다릅니다")
    # 상품 단축링크가 상품 수만큼 그대로 들어 있는지(href 1회씩, 링크 클릭 없이 문자열만 검사)
    btn_urls = re.findall(r'<a class="btn[^"]*" href="(https://link\.coupang\.com/[^"]+)"', html_text)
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

    # 상품 실사 썸네일: 데이터의 이미지가 모두 실존하고, <img> 가 규칙대로 붙었는지
    img_tags = re.findall(r"<img\b[^>]*>", html_text)
    expected_imgs = [
        (int(ep["id"]), item["image"])
        for ep in episodes
        for item in ep["items"]
        if item.get("image")
    ]
    if len(img_tags) != len(expected_imgs):
        errors.append(f"<img> 개수 불일치: {len(img_tags)} != {len(expected_imgs)}")
    for eid, rel in expected_imgs:
        if not (ROOT / rel).is_file():
            errors.append(f"#{eid} 썸네일 파일 없음: {rel}")
        if not re.fullmatch(r"images/ep\d{2}-[12]\.jpg", rel):
            errors.append(f"#{eid} 썸네일 경로 형식 오류: {rel}")
    for tag in img_tags:
        src_m = re.search(r'src="([^"]+)"', tag)
        src = src_m.group(1) if src_m else ""
        if not src.startswith("images/"):
            errors.append(f"<img> 가 로컬 images/ 가 아닙니다: {src}")
        if 'decoding="async"' not in tag:
            errors.append(f"<img> 에 decoding=async 없음: {src}")
        want = 'loading="eager"' if any(src == img for _, img in expected_imgs if _ in top_ids) else 'loading="lazy"'
        if want not in tag:
            errors.append(f"<img> loading 속성 오류({want} 기대): {src}")
        if 'alt=""' not in tag:
            errors.append(f"<img> alt 처리 오류: {src}")
    # 최상단 2개 회차는 eager, 나머지는 lazy 인지 순서까지 확인
    tag_loadings = [('loading="eager"' in t) for t in img_tags]
    want_eager = [
        (int(ep["id"]) in top_ids)
        for ep in episodes
        for item in ep["items"]
        if item.get("image")
    ]
    if tag_loadings != want_eager:
        errors.append("최상단 2개 회차 eager / 나머지 lazy 순서가 아닙니다")
    # 깨진 이미지 fallback: 이미지 없는 상품은 <img> 없이 no-fig 카드
    plain_slots = re.findall(r'<li class="item item--(\d)">\s*<div class="item-head no-fig">', html_text)
    expected_plain = [
        str(idx + 1)
        for ep in episodes
        for idx, item in enumerate(ep["items"])
        if not item.get("image")
    ]
    if plain_slots != expected_plain:
        errors.append("이미지 없는 회차의 텍스트 카드 fallback 배치가 다릅니다")

    # 인라인 JSON 이 유효한지 + 데이터와 동일한지
    m = re.search(r'<script id="episodes-data" type="application/json">(.*?)</script>', html_text, re.S)
    if not m:
        errors.append("인라인 JSON 스크립트 누락")
    else:
        try:
            inline = json.loads(m.group(1))
            if inline.get("episodes") != episodes:
                errors.append("인라인 JSON 이 episodes 데이터와 다릅니다")
        except json.JSONDecodeError as exc:
            errors.append(f"인라인 JSON 파싱 실패: {exc}")

    return errors


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    site = data["site"]
    episodes = data["episodes"]

    # 기본 데이터 검사
    if not site.get("youtubeUrl", "").startswith("https://www.youtube.com/"):
        print("오류: 유튜브 채널 URL 형식이 아닙니다", file=sys.stderr)
        return 1
    if "tiktok" in json.dumps(site).lower():
        print("오류: site 에 틱톡 항목이 남아 있습니다", file=sys.stderr)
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
    n_img = sum(1 for ep in episodes for it in ep["items"] if it.get("image"))
    print(f"빌드 완료: {OUT_PATH} ({len(html_text):,} bytes)")
    print("회차 순서:", ", ".join(f"#{int(ep['id'])}" for ep in sorted(episodes, key=lambda e: int(e["id"]), reverse=True)))
    print(f"검증 통과: 금지 표현 0건, '{ONCE_WORD}' 1회(고지 문구), 외부 링크/버튼/칩/JSON 정상")
    print(f"상품 단축링크 {sum(len(ep['items']) for ep in episodes)}개(href) + 인라인 JSON 동일 값 보존")
    print(f"상품 썸네일 {n_img}개 적용(실존 확인) · 최신 2회차 eager / 나머지 lazy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
