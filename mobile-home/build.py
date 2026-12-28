#!/usr/bin/env python3
"""NOVERA shop — 모바일 홈 개편 프로토타입 빌더 (v2).

Figma  : [NOVERA] Shop / Handoff / Mobile (4869:77378)
DS     : Storybook(develop--693fcc16142e19f5d9fb6f9c.chromatic.com)
         - Foundation/Colors  → primitive + semantic 토큰
         - Foundation/Icon    → viewBox 0 0 24 24, size 16/20/24/32/48
         - Foundation/Typo    → display1~caption2 19종
         - Foundation/Rounded → none/xxs/xs/sm/md/lg/xl/full
         - Components/Badge, Avatar, Tabs
Data   : shop.novera.town 실제 상품 / shop-api.novera.town
출력   : ./NOVERA_shop_home_mobile.html  (에셋 전부 data URI 인라인)
"""
from __future__ import annotations

import base64
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
ASSETS = ROOT / "assets"
DATA = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
NDS_ICONS = json.loads((ASSETS / "nds_icons.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- helpers
def datauri(path: pathlib.Path) -> str:
    mime = {
        ".jpg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }[path.suffix]
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def icon(name: str, size: int, cls: str = "") -> str:
    """NDS 아이콘. 모든 글리프는 24×24 viewBox 기준 — DS Foundation/Icon 규격."""
    d = NDS_ICONS[name]
    extra = f" {cls}" if cls else ""
    return (
        f'<svg class="ico{extra}" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" aria-hidden="true"><path fill="currentColor" d="{d}"/></svg>'
    )


def brand_svg(name: str) -> str:
    return (ASSETS / "brand" / f"{name}.svg").read_text(encoding="utf-8").replace("\n", "")


# 헤더 로고 크리스마스 베리에이션.
#   "symbol" 심볼에 산타 모자 + 눈 / "o" NOVERA 의 O 에 산타 모자 + 눈
#   "snow"   모자 없이 로고 위에 쌓인 눈 + 눈 / None  평소 로고(시즌 종료)
# 빌드 결과물에서 ?xmas=symbol|o|snow|off 로도 바꿔 볼 수 있다.
XMAS_LOGO: str | None = "symbol"

# 눈송이: (x%, 지름px, 낙하 주기s, 시작 오프셋s, 좌우 흔들림px)
XMAS_FLAKES = [
    (3, 3, 4.3, 0.6, 5), (10, 4, 5.2, 2.9, -6), (17, 2, 3.9, 1.8, 4),
    (24, 3, 4.8, 4.0, -5), (31, 5, 5.7, 1.2, 6), (38, 2, 4.1, 2.7, -4),
    (45, 3, 5.0, 0.2, 5), (52, 4, 5.5, 3.6, -6), (59, 2, 4.2, 1.3, 4),
    (66, 3, 4.6, 2.3, -5), (73, 4, 5.6, 4.5, 6), (81, 2, 4.1, 0.6, -4),
    (90, 3, 5.0, 3.2, 5),
]


def header_logo() -> str:
    """헤더 로고. 원본 로고 SVG 는 손대지 않고 뒤에 눈, 앞에 장식을 겹친다."""
    logo = brand_svg("logo-novera-shop")
    if not XMAS_LOGO:
        return logo
    flakes = "".join(
        f'<i style="left:{x}%;width:{d}px;height:{d}px;--t:{t}s;--o:-{o}s;--sway:{sw}px;'
        f'--rest:{o / t:.2f}"></i>'
        for x, d, t, o, sw in XMAS_FLAKES
    )
    return (
        f'<span class="xm-snow" aria-hidden="true">{flakes}</span>'
        f'{logo}{brand_svg("logo-xmas-overlay")}'
    )


def quickmenu_icon(name: str) -> str:
    """퀵메뉴용 풀컬러 3D 스타일 아이콘 (직접 제작, gradient 기반). 36px 기준."""
    return (ASSETS / "quickmenu" / f"{name}.svg").read_text(encoding="utf-8").replace("\n", "")


def sidenav_icon(name: str, size: int = 20) -> str:
    """사이드 내비 아이콘 — Figma Left Sidebar(5443:57347)에서 그대로 받은 SVG.
    아이콘마다 viewBox 가 제각각이라 원본 viewBox 는 살리고 렌더 박스만 고정한다.
    색은 하드코딩돼 있어 currentColor 로 바꿔 활성/비활성 상태를 CSS 로 제어한다.
    preserveAspectRatio="none" 는 정사각 박스에 넣으면 찌그러지므로 제거."""
    svg = (ASSETS / "sidenav" / f"{name}.svg").read_text(encoding="utf-8").replace("\n", "")
    svg = svg.replace(' preserveAspectRatio="none"', "")
    svg = re.sub(r'fill="#(?:697180|4F7CFF)"', 'fill="currentColor"', svg, flags=re.I)
    svg = re.sub(r'^<svg[^>]*?width="[^"]*"', "<svg", svg, count=1)
    svg = re.sub(r'\sheight="[\d.]+"(?=[^>]*viewBox)', " ", svg, count=1)
    return svg.replace(
        "<svg", f'<svg class="sn-ico" width="{size}" height="{size}" aria-hidden="true"', 1
    )


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def won(n: int) -> str:
    return f"{n:,}"


# ---------------------------------------------------------------- 컴포넌트
def product_card(p: dict, badge: str | None = None) -> str:
    """NDS ProductCard (140px). Image Area 1:1 + Bottom Container."""
    img_src = find_img("prod", str(p["id"]))
    img = (
        f'<img src="{img_src}" alt="{esc(p["name"])}" loading="lazy">'
        if img_src
        else f'<span class="pcard-img-ph">{esc(p["brand"][:1])}</span>'
    )
    top_badge = ""
    if badge:
        top_badge = f'<span class="pc-badge">{esc(badge)}</span>'
    elif p.get("best"):
        top_badge = '<span class="pc-badge">BEST</span>'

    chips = []
    if p.get("free"):
        chips.append(
            '<span class="badge badge--positive">'
            + icon("Delivery", 14)
            + "무료배송</span>"
        )
    if p.get("new"):
        chips.append('<span class="badge badge--warning">NEW</span>')
    if p.get("soon"):
        chips.append('<span class="badge badge--warning">품절임박</span>')

    # 이벤트 상품은 event_at 을 카드에 실어 둔다 — 섹션 카운트다운이 이 값을 읽는다
    at = f' data-event-at="{esc(p["event_at"])}"' if p.get("event_at") else ""

    # 카드 전체가 상품 상세로 이동 (실제 서비스와 동일 경로)
    return f"""<a class="pcard" href="https://shop.novera.town/products/{p['id']}"{at}>
  <div class="pcard-img">
    {img}
    {top_badge}
    <span class="pcard-scrim"></span>
    <button class="pcard-wish" type="button" aria-label="찜하기">{icon('Heart', 20)}</button>
  </div>
  <div class="pcard-body">
    <div class="pcard-title">
      <p class="pcard-brand">{esc(p['brand'])}</p>
      <p class="pcard-name">{esc(p['name'])}</p>
    </div>
    <div class="pcard-price-area">
      <p class="price"><span class="price-cur">KRW</span><span class="price-sym">₩</span><span class="price-num">{won(p['price'])}</span></p>
      <div class="badges">{''.join(chips)}</div>
    </div>
  </div>
</a>"""


def cascade_text(text: str, cls: str, stagger_ms: int = 28, start_ms: int = 0) -> str:
    """글자 하나하나를 좌 → 우 순서로 촤라락 훑고 지나가듯 띄우는 연출용 마크업.
    공백은 레이아웃만 차지하도록 그대로 두고, 나머지 글자만 span 으로 감싸 각자
    --d(지연)를 순서대로 매긴다 — 실제 토글은 CSS(.is-in)가 한다."""
    out = []
    i = 0
    for ch in text:
        if ch == " ":
            out.append(" ")
            continue
        out.append(
            f'<span class="{cls}" style="--d:{start_ms + i * stagger_ms}ms">{esc(ch)}</span>'
        )
        i += 1
    return "".join(out)


def section_header(title: str, sub: str | None = None, action: str | None = None,
                    title_html: str | None = None) -> str:
    """title_html 이 있으면 그대로(이스케이프 없이) 제목으로 쓴다 — 강조색 <span> 이
    섞인 2색 제목(예: "당신의 <강조>최애는?</강조>")을 위한 탈출구."""
    action_html = ""
    if action:
        action_html = (
            f'<button class="text-btn" type="button">{esc(action)}'
            + icon("ChevronRight", 18)
            + "</button>"
        )
    sub_html = f'<p class="sec-sub">{esc(sub)}</p>' if sub else ""
    title_inner = title_html if title_html is not None else esc(title)
    return f"""<div class="sec-head">
  <div class="sec-head-text"><h2 class="sec-title">{title_inner}</h2>{sub_html}</div>
  {action_html}
</div>"""


def product_row(items, badge=None) -> str:
    cards = "".join(product_card(p, badge) for p in items)
    # 마지막 카드 뒤 우측 거터(20px) 스페이서 — flex 스크롤 컨테이너에서
    # padding-right 가 무시되는 브라우저 이슈 방지
    return f'<div class="prow">{cards}<i class="row-end"></i></div>'


# ---------------------------------------------------------------- 섹션 데이터
S = DATA["sections"]

# Figma 4872:80651 업데이트: "Who's Your Bias?" 아티스트 아바타 행이
# 카테고리 바로가기 "퀵메뉴"로 교체됨 (48px 라운드 스퀘어 + 라벨, 2행×5열로
# 같은 5개 항목이 반복 배치돼 있었음 — 자리 채우기용 목업으로 보고 1행 5개로 정리).
# 아이콘은 Figma 쪽에 아직 채워지지 않은 빈 그라디언트 사각형이라 직접 제작.
# 링크는 라이브 사이트 실제 카테고리 경로.
# Figma 7703:122715 업데이트(2026-11) — 퀵메뉴가 "이벤트 바로가기"에서 실제 상품
# 대카테고리 바로가기(Live MD·CD·DVD·포토/카드·응원봉)로 다시 바뀌었다. 링크는
# 실제 운영 카테고리 경로 그대로.
QUICKMENU = [
    ("live_md", "Live MD", "https://shop.novera.town/categories/PCTGY3"),
    ("cd", "CD", "https://shop.novera.town/categories/PCTGY1/PCTGY1_2"),
    ("dvd", "DVD", "https://shop.novera.town/categories/PCTGY1/PCTGY1_1"),
    ("photocard", "포토/카드", "https://shop.novera.town/categories/PCTGY2/PCTGY2_2"),
    ("lightstick", "응원봉", "https://shop.novera.town/categories/PCTGY2/PCTGY2_5"),
]

# Fan's Pick TOP3 — Figma 5612:54972 실측(아티스트명·찜 수치).
# 아바타는 assets/artist/<key>.<ext> 가 있으면 쓰고, 없으면 이니셜 자리표시로 떨어진다.
PODIUM = [
    dict(key="seventeen", name="SEVENTEEN", count=9820, rank="2nd", place="second"),
    dict(key="nct", name="NCT", count=12456, rank="1st", place="first"),
    dict(key="kep1er", name="Kep1er", count=8120, rank="3rd", place="third"),
]

# "나의 최애 아티스트를 찜해 보세요!" — Figma 7703:231973 Participation section
# (2026-11 업데이트로 신설). Fan's Pick TOP3(PODIUM)와 같은 랭킹 순위를 TOP5 로
# 늘려 그대로 이어 쓴다 — 1위(NCT)만 처음부터 찜한 상태로 시작하는 것도 시안 그대로.
# aespa·IVE 는 아직 아바타 사진이 없어(시안도 "ae"/"IVE" 이니셜 자리표시) 찜하기
# 버튼을 실제로 눌렀을 때 하트가 채워지는 인터렉션은 awish-btn(JS)이 새로 담당하고,
# 상품 카드의 기존 찜 토글(.pcard-wish)은 그대로 둔다.
ARTIST_WISH = [
    dict(key="nct", name="NCT", count=12456, rank="1위", liked=True),
    dict(key="seventeen", name="SEVENTEEN", count=9820, rank="2위", liked=False),
    dict(key="kep1er", name="Kep1er", count=8120, rank="3위", liked=False),
    dict(key="aespa", name="aespa", count=7640, rank="4위", liked=False),
    dict(key="ive", name="IVE", count=6950, rank="5위", liked=False),
]

# 캐릭터 홈 버전 — PODIUM_CHARACTER(IP 3종)와 같은 랭킹·찜 수치를 그대로 쓴다.
# "아티스트" 대신 "브랜드"로 부르는 건 캐릭터 홈 상단 탭(CAT_TABS_CHARACTER)에서
# ARTIST -> 브랜드로 이미 바꾼 것과 같은 맥락이다.
ARTIST_WISH_CHARACTER = [
    dict(key="demonslayer", name="Demon Slayer", count=12456, rank="1위", liked=True),
    dict(key="zofriends", name="ZO&FRIENDS", count=9820, rank="2위", liked=False),
    dict(key="hatsunemiku", name="HATSUNE MIKU", count=8120, rank="3위", liked=False),
]

# Collection 배너는 Figma "[NOVERA]shop 운영 가이드라인" 파일의 Collection Banner
# 템플릿(122:753 — 180px 이미지 + 195px 텍스트 패널, COLLECTION 뱃지 + 2행 헤드라인)을
# 그대로 따른다. hero_bg 는 패널 전체 바탕색/그라디언트, fade 는 이미지 우측 가장자리를
# 그 바탕으로 녹이는 Figma 실측 그라디언트(Gradient 레이어) 값 그대로다.
# 윤종신은 이 가이드라인 파일에 항목이 없어 기존 사진을 그대로 쓰되 같은 템플릿(다크톤)으로 맞췄다.
# 장르별로 노출 컬렉션이 다르다 — 캐릭터 홈: ZO&FRIENDS·귀멸의 칼날 / 케이팝 홈: 도영·윤종신·Kep1asia.
COLLECTIONS_CHARACTER = [
    dict(key="zo", tab="ZO&FRIENDS", hero="col_zo",
         hero_bg="linear-gradient(180deg,#6ac3f0 42.571%,#0072e4 100%)",
         fade="linear-gradient(-90deg,#0072e4 0%,#359aea 50%,rgba(106,195,240,0) 80%)",
         badge_bg="rgba(255,255,255,.4)", badge_fg="#fff", headline_fg="#fff",
         headline="ZO&FRIENDS<br>LUCKY COLLECTION",
         title="ZO&FRIENDS Collection",
         desc="사랑스러운 조앤프렌즈를 NOVERA shop에서 만나보세요",
         items=S["col_zo"]),
    dict(key="km", tab="귀멸의 칼날", hero="col_km",
         hero_bg="#05060b",
         fade="linear-gradient(-90deg,#000 0%,#000 52%,rgba(0,0,0,0) 64%,rgba(0,0,0,0) 100%)",
         badge_bg="rgba(255,255,255,.4)", badge_fg="#fff", headline_fg="#fff",
         headline="귀멸의 칼날<br>ONLINE COLLECTION",
         title="귀멸의 칼날 Collection",
         desc="전집중! 귀살대 굿즈를 NOVERA shop에서 만나보세요",
         items=S["col_km"]),
]
COLLECTIONS_KPOP = [
    dict(key="doy", tab="도영", hero="col_doy",
         hero_bg="linear-gradient(180deg,#f2f0ea 0%,#fff 100%)",
         fade="linear-gradient(-90deg,#d4c9af 0%,#e5dfcc 50%,rgba(246,244,234,0) 80%)",
         badge_bg="rgba(190,168,111,.3)", badge_fg="#6e5613", headline_fg="#5d460b",
         headline="도영 CONCERT [Yours] COLLECTION",
         title="도영 [ Yours ] Collection",
         desc="2025 DOYOUNG ENCORE CONCERT 공식 MD",
         items=S["col_doy"]),
    dict(key="yjs", tab="윤종신", hero="col_yjs",
         hero_bg="#1c1c1c",
         fade="linear-gradient(-90deg,#000 0%,#000 52%,rgba(0,0,0,0) 64%,rgba(0,0,0,0) 100%)",
         badge_bg="rgba(255,255,255,.4)", badge_fg="#fff", headline_fg="#fff",
         headline="윤종신 그리고 나<br>COLLECTION",
         title="〈윤종신 그리고 나〉 Collection",
         desc="윤종신의 행보 시리즈를 NOVERA shop에서 만나보세요",
         items=S["col_yjs"]),
    dict(key="kep", tab="Kep1asia", hero="col_kep",
         hero_bg="#000",
         fade="linear-gradient(-90deg,#000 0%,#000 55%,rgba(0,0,0,0) 65%,rgba(0,0,0,0) 100%)",
         badge_bg="rgba(255,255,255,.4)", badge_fg="#fff", headline_fg="#fff",
         headline="케플러 CONCERT Kep1asia Official MD",
         title="케플러 Kep1asia Official MD",
         desc="2025 Kep1er CONCERT TOUR 공식 MD",
         items=S["col_kep"]),
]

CAT_TABS_KPOP = [
    ("HOME", True, False),
    ("LIVE MD", False, True),
    ("SPHERE", False, False),
    ("COLLECTION", False, False),
    ("ARTIST", False, False),
]
# 캐릭터 홈은 LIVE MD(비디오콜·팬사인 등 아이돌 이벤트) 구좌가 없어 탭에서 빼고,
# "아티스트" 대신 IP 단위를 가리키는 "브랜드"로 라벨을 바꿔 쓴다.
CAT_TABS_CHARACTER = [
    ("HOME", True, False),
    ("SPHERE", False, False),
    ("COLLECTION", False, False),
    ("브랜드", False, False),
]
SITE = "https://shop.novera.town"
# 운영 사이트처럼 SPHERE 탭은 진행 중인 이벤트 페이지를 새 탭으로 연다
DISNEY_PAGE = "disney/index.html"
# 운영처럼 탭을 누르면 해당 카테고리로 이동한다. HOME 만 이 화면에 남아 맨 위로 올라간다.
CAT_TAB_LINKS = {
    "SPHERE": DISNEY_PAGE,
    "LIVE MD": f"{SITE}/categories/PCTGY3",
    "COLLECTION": f"{SITE}/exhibitions",
    "ARTIST": f"{SITE}/artists",
    "브랜드": f"{SITE}/artists",
}

# Figma 5612:54824 / Main Banner(5664:102707·102734·102763·102792) 4장.
# bg 는 각 슬라이드 Background Image 프레임의 그라디언트 실측값 — 사진이 없어도
# 배너가 시안의 톤 그대로 서 있게 하는 바탕이다.
# img 는 Figma Background Image 레이어 export(375x320 @3x) 파일명.
# export 에 그라디언트가 이미 구워져 있어 bg 는 이미지가 없을 때의 바탕으로만 남는다.
#
# 맨 앞의 디즈니 배너는 시안에 없는 추가분이다 — 디즈니 이벤트 페이지 프로토타입
# (disney/)으로 들어가는 입구. href 가 있는 배너는 누르면 등록 화면 대신 그 주소로 간다.
# 이미지는 디즈니 페이지 룩북 사진을 375x320 비율로 자른 것이다.
DISNEY_BANNER = dict(
    kind="disney", label="Disney Starlight Village",
    title="웨딩 에디션으로 찾아온<br>미키 &amp; 미니 마우스",
    bg="#a80010",
    img=("main_disney",),
    href=DISNEY_PAGE)

MAIN_BANNERS = [
    DISNEY_BANNER,
    dict(kind="vari", label="1st SINGLE [Dear]",
         title="VARI(베리)<br>VIDEO CALL EVENT",
         bg="linear-gradient(180deg,#ebfcff 0%,#08a2c2 100%)",
         img=("main_vari",)),
    dict(kind="kimetsu", label="코스모시 x 귀멸의 칼날",
         title="코스모시와 함께<br>전집중전 전시 팝업 관람!",
         bg="linear-gradient(180deg,#6ac3f0 42.57%,#0072e4 100%)",
         img=("main_kimetsu",)),
    dict(kind="beboys", label="1st SINGLE [BE:2]",
         title="BE BOYS (비보이즈)<br>UNIT CALL EVENT",
         bg="linear-gradient(180deg,#d1e9ff 0%,#1871bf 100%)",
         img=("main_beboys",)),
    dict(kind="coupon", label="WELCOME COUPON",
         title="회원가입만 해도<br>전상품 1,000원 즉시 할인!",
         bg="linear-gradient(180deg,#ebfcff 0%,#08a2c2 100%)",
         img=("main_coupon",)),
]

# ============================================================
# 캐릭터(Character) 홈 — Figma 5596:53135 실측.
# 하단 CategoryTab(5612:55057/5620:56659, K-POP↔캐릭터)으로 전환되는 두 번째
# 홈 콘텐츠. TopNavigation·상단 고지 배너·Footer·BottomNavigation 은 공유하고,
# 메인 배너·퀵메뉴·Fan's Pick·Now Trending·New Arrival·인라인 배너만 이 홈
# 전용으로 새로 채운다. NOVERA Collection 은 두 홈 모두 같은 섹션(같은 탭
# 순서 — ZO&FRIENDS 가 기본 활성)이라 DOM 에 하나만 두고 JS 로 옮겨 쓴다.
# ============================================================
# main_km_char / main_zo_char_bg — Figma 128:207(117:665·117:690 Background
# Image 레이어)을 그대로 캡처한 375x320 합성 이미지. 기존엔 가공 전 원본
# 소스컷을 그대로 썼던 탓에(달 배경이 다 드러나는 풀샷, 고양이도 꽉 찬 클로즈업)
# 시안의 다크 베녜트/글로우/크롭과 달랐는데, 이제 시안이 실제로 내보내는 배경
# 합성본으로 교체해 그대로 맞춘다. col_km(Collection 히어로용 가로 배너)과는
# 별개 에셋이다 — 같은 원화를 다른 비율/페이드로 쓰는 다른 구좌라 공유하면 안 된다.
MAIN_BANNERS_CHARACTER = [
    DISNEY_BANNER,
    dict(kind="kimetsu-char", label="전집중, 귀살대 주목!",
         title="귀멸의 칼날 굿즈<br>COLLECTION Open!",
         bg="#05060b",
         img=("main_km_char",)),
    dict(kind="zo-char", label="서툴러서 더 완벽한 친구들",
         title="ZO&FRIENDS<br>LUCKY COLLECTION",
         bg="linear-gradient(180deg,#6ac3f0 42.57%,#0072e4 100%)",
         img=("main_zo_char_bg",)),
    dict(kind="coupon", label="WELCOME COUPON",
         title="회원가입만 해도<br>전상품 1,000원 즉시 할인!",
         bg="linear-gradient(180deg,#ebfcff 0%,#08a2c2 100%)",
         img=("main_coupon",)),
]

# 퀵메뉴 — Figma 상에서도 아직 아이콘 없이 빈 그라디언트 사각형(qm-sq 기본 배경)
# 그대로라 아이콘 키를 None 으로 둔다. 링크는 실제 사이트의 굿즈 대카테고리.
QUICKMENU_CHARACTER = [
    (None, "피규어", "https://shop.novera.town/categories/PCTGY2"),
    (None, "인형", "https://shop.novera.town/categories/PCTGY2"),
    (None, "리빙", "https://shop.novera.town/categories/PCTGY2"),
    (None, "악세사리", "https://shop.novera.town/categories/PCTGY2"),
    (None, "문구", "https://shop.novera.town/categories/PCTGY2"),
]

# Fan's Pick TOP3 (캐릭터 홈) — Figma 5766:71452 실측. IP 라 아바타 사진이
# 없고, PODIUM 과 같은 이니셜 자리표시로 떨어진다.
PODIUM_CHARACTER = [
    dict(key="zofriends", name="ZO&FRIENDS", count=9820, rank="2nd", place="second"),
    dict(key="demonslayer", name="Demon Slayer", count=12456, rank="1st", place="first"),
    dict(key="hatsunemiku", name="HATSUNE MIKU", count=8120, rank="3rd", place="third"),
]

# Now Trending / New Arrival (캐릭터 홈) — Figma 5766:72504 이하 실측
# (상품명·가격·뱃지). 실제 사진 export 가 없는 상품은 product_card() 의
# 이니셜 자리표시로 떨어진다. id=72(수면 안대)는 col_zo 와 같은 실제 상품이라
# 사진을 그대로 공유한다.
CHAR_TRENDING = [
    dict(id=400, brand="귀멸의 칼날", name="코쵸우 시노부 방긋 버전 룩업(메가하우스)",
         price=62000, free=True, new=True),
    dict(id=401, brand="ZO&FRIENDS", name="ZOA LUCKY SHOP 대형 인형",
         price=300000, free=True),
    dict(id=72, brand="ZO&FRIENDS", name="ZOA LUCKY SHOP 수면 안대",
         price=47000, free=True),
    dict(id=402, brand="ZO&FRIENDS", name="ZOA 아트 피규어",
         price=88000, free=True),
]
CHAR_NEW_ARRIVAL = [
    dict(id=400, brand="귀멸의 칼날", name="코쵸우 시노부 방긋 버전 룩업(메가하우스)",
         price=62000, free=True, new=True),
    dict(id=403, brand="ZO&FRIENDS", name="ZOA LUCKY SHOP 노트",
         price=28000, free=True, new=True),
    dict(id=402, brand="ZO&FRIENDS", name="ZOA 아트 피규어",
         price=88000, free=True, new=True),
    dict(id=72, brand="ZO&FRIENDS", name="ZOA LUCKY SHOP 수면 안대",
         price=47000, free=True, new=True),
]

# 배너 이미지 확장자 탐색 순서 — Figma export 가 무엇으로 떨어지든 집어 오도록
IMG_EXTS = (".webp", ".jpg", ".jpeg", ".png")


def find_img(folder: str, *stems: str) -> str | None:
    """assets/<folder>/<stem>.<ext> 를 stem 순서대로 찾아 첫 파일을 data URI 로.
    없으면 None — 호출부에서 시안 그라디언트/플레이스홀더로 떨어진다."""
    for stem in stems:
        for ext in IMG_EXTS:
            f = ASSETS / folder / f"{stem}{ext}"
            if f.exists():
                return datauri(f)
    return None


def build_banners(banners=None) -> str:
    """Figma Bottom Container(5664:102715) 구조 그대로 —
    텍스트와 페이지네이션이 같은 컨테이너 안에 있고 함께 페이드된다."""
    banners = MAIN_BANNERS if banners is None else banners
    out = []
    total = len(banners)
    for i, b in enumerate(banners):
        src = find_img("banner", *b["img"])
        img = f'<img src="{src}" alt="">' if src else ""
        if b.get("href"):
            attrs = (f'role="link" tabindex="0" data-go="{b["href"]}"\n'
                     f'     aria-label="메인 배너 {i + 1} — 이벤트 페이지로 이동"')
        else:
            attrs = (f'role="button" tabindex="0"\n'
                     f'     aria-label="메인 배너 {i + 1} — 눌러서 배너 등록 화면 열기"')
        out.append(
            f"""<div class="mb-slide" data-slide="{i}" {attrs}>
  <div class="mb-bg mb-bg--{b['kind']}" style="background:{b['bg']}">{img}</div>
  <div class="mb-dim"></div>
  <div class="mb-bottom">
    <div class="mb-text"><p class="mb-label">{b['label']}</p><p class="mb-title">{b['title']}</p></div>
    <div class="mb-pagination" aria-hidden="true"><span class="mb-page-cur">{i + 1:02d}</span>"""
            f"""<span class="mb-page-sep">|</span><span class="mb-page-tot">{total:02d}</span></div>
  </div>
</div>"""
        )
    return "".join(out)


# ------------------------------ Meet Your Artist Event (Showcase Banner)
# Figma 7703:122894 "Concept 3 - Showcase Banner"
#   Banner Area(7703:125449)      다크 쇼케이스 배너 + 구매 종료 카운트다운
#   Overlapping Cards(5749:63783) 배너 위로 30px 올라탄 가로형 카드 2장
#   NextArtistPreview(5749:63826) 다음 아티스트 칩 (가로 스크롤)
#
# data.json 의 event_at(상품명 앞머리 "[09.05 …]" 를 승격시킨 ISO 일시) 을 넘겨주고,
# 브라우저가 볼 때마다 가장 가까운 미래를 골라 실제로 카운트다운하고 다음 아티스트
# 칩의 "오늘 오후 8:00" 같은 상대 시각도 같은 값에서 만든다.
CD_UNITS = [("d", "DAY"), ("h", "HRS"), ("m", "MIN"), ("s", "SEC")]

# 시안이 카드에 얹는 칩 수 — Overlapping Cards 는 2장이다
SHOWCASE_CARDS = 2


def livemd_items() -> list[dict]:
    """LIVE MD 구좌 상품 — data.json 에 적힌 노출 순서 그대로."""
    return list(S["livemd"])


def upcoming_events() -> list[dict]:
    """다음 아티스트 칩 재료 — 모든 섹션에서 event_at 이 있는 상품을 모아
    아티스트당 가장 임박한 일정 하나씩만, 임박한 순으로."""
    seen, out = set(), []
    pool = [p for items in S.values() for p in items if p.get("event_at")]
    for p in sorted(pool, key=lambda p: p["event_at"]):
        if p["brand"] in seen:          # 아티스트당 가장 임박한 일정 하나만
            continue
        seen.add(p["brand"])
        out.append(p)
    return out


def _meta_row(p: dict) -> str:
    """Inline Meta Row(5749:63813) — 달력 · 인원 · 혜택.
    데이터에 있는 값만 그리고, 사이는 세로 구분선으로 나눈다."""
    cells = [
        f'<span class="em-cell">{icon("Calendar", 12)}'
        f'<span>{p["event_at"][5:10].replace("-", ".")}</span></span>'
    ]
    if p.get("limit_count"):
        cells.append(
            f'<span class="em-cell">{icon("User", 12)}'
            f'<span>{esc(p["limit_count"])}명</span></span>'
        )
    if p.get("perk"):
        cells.append(
            f'<span class="em-cell">{icon("Gift", 12)}<span>{esc(p["perk"])}</span></span>'
        )
    sep = '<i class="em-sep"></i>'
    return f'<div class="ecard-meta">{sep.join(cells)}</div>'


def _thumb(p: dict, cls: str) -> str:
    """상품 썸네일 — 파일이 없으면 브랜드 이니셜을 얹은 플레이스홀더."""
    src = find_img("prod", str(p["id"]))
    if src:
        return f'<img src="{src}" alt="" loading="lazy">'
    return f'<span class="{cls}-ph" aria-hidden="true">{esc(p["brand"][:1])}</span>'


def _event_card(p: dict) -> str:
    """Figma 5749:63784 / 5749:63801 — 가로형 ProductCard.
    제목은 시안대로 2행: 1행 이벤트 시리즈명(sub), 2행 상품명."""
    chip = ""
    if p.get("perk"):
        chip = (
            f'<span class="ebadge ebadge--primary">{icon("Gift", 12)}'
            f'{esc(p["perk"])}</span>'
        )
    sub = f'<span class="ecard-sub">{esc(p["sub"])}</span>' if p.get("sub") else ""

    return f"""<a class="ecard" href="https://shop.novera.town/products/{p['id']}"
   data-event-at="{esc(p['event_at'])}">
  <span class="ecard-img">
    {_thumb(p, "ecard")}
    <span class="ecard-kind">{esc(p.get('kind', 'VIDEO CALL'))}</span>
  </span>
  <span class="ecard-body">
    <span class="ecard-head">
      <span class="ecard-brand-row">
        <span class="ecard-brand">{esc(p['brand'])}</span>{chip}
      </span>
      <span class="ecard-name">{sub}<span class="ecard-title">{esc(p['name'])}</span></span>
    </span>
    <span class="ecard-price-area">
      <span class="price"><span class="price-cur">KRW</span><span class="price-sym">₩</span><span class="price-num">{won(p['price'])}</span></span>
      {_meta_row(p)}
    </span>
  </span>
</a>"""


def _next_artists() -> str:
    """다음 아티스트 칩. 시각 문구는 보는 시점에 따라 달라지므로
    JS 가 data-at 으로 만든다."""
    chips = []
    for p in upcoming_events():
        chips.append(
            f'<div class="na-item" data-at="{esc(p["event_at"])}">'
            f'<span class="na-avatar">{_thumb(p, "na")}</span>'
            f'<span class="na-text"><span class="na-name">{esc(p["brand"])}</span>'
            f'<span class="na-time">--</span></span></div>'
        )
    if not chips:
        return ""
    return f'<div class="sb-next" id="nextArtists">{"".join(chips)}</div>'


def build_event_showcase() -> str:
    items = livemd_items()
    if not items:
        return ""
    lead = items[0]
    # 배경 사진은 브레이크포인트별로 이미 정확한 화면비(모바일 375:234 · 데스크톱
    # 520:234)로 미리 잘라 둔 두 파일을 <picture> 로 나눠 쓴다 — 런타임 트랜스폼
    # 없이 100%/100% 로 그대로 채우면 된다.
    # (텍스트·사진이 두 겹으로 겹쳐 보이던 문제의 실제 원인은 트랜스폼 방식이 아니라
    #  livemd_장한음.jpg 자체가 사용자의 원본 사진이 아니라 이 섹션을 렌더링한
    #  스크린샷이었던 것 — 배경 이미지 픽셀 안에 이미 타이틀/카운트다운/카드가
    #  구워져 있어 그 위에 얹는 실제 라이브 텍스트와 겹쳐 보였다. 실제 원본 사진으로
    #  교체해 해결했다.)
    # 아직 export 가 없으면 아티스트/대표 상품 이미지로, 그것도 없으면 그라디언트만 남는다.
    bg_m = find_img("banner", f"livemd_{lead['brand']}_m")
    bg_d = find_img("banner", f"livemd_{lead['brand']}_d")
    bg_fallback = find_img("banner", f"livemd_{lead['brand']}") or find_img(
        "artist", lead["brand"]
    ) or find_img("prod", str(lead["id"]))
    if bg_m or bg_d:
        src_d = f'<source media="(min-width:1200px)" srcset="{bg_d or bg_m}">' if bg_d else ""
        hero_img = (
            f'<div class="sb-bg"><picture>{src_d}'
            f'<img src="{bg_m or bg_d}" alt=""></picture></div>'
        )
    elif bg_fallback:
        hero_img = f'<div class="sb-bg"><img src="{bg_fallback}" alt=""></div>'
    else:
        hero_img = ""
    # 아바타는 Figma Avatar(5749:65086) export — 배너 사진과 같은 인물이지만
    # 얼굴 위주로 다시 크롭된 별도 이미지라 hero 와 분리해서 찾는다.
    avatar_src = find_img("artist", lead["brand"]) or find_img("prod", str(lead["id"]))
    avatar = (
        f'<span class="sb-artist-avatar"><img src="{avatar_src}" alt=""></span>'
        if avatar_src
        else f'<span class="sb-artist-avatar sb-artist-avatar--ph">{esc(lead["brand"][:1])}</span>'
    )

    tiles = []
    for i, (key, cap) in enumerate(CD_UNITS):
        if i:
            tiles.append('<span class="cd-colon" aria-hidden="true">:</span>')
        tiles.append(
            f'<span class="cd-unit"><span class="cd-num" data-cd="{key}">--</span>'
            f'<span class="cd-cap">{cap}</span></span>'
        )
    deadlines = html.escape(
        json.dumps(sorted({p["event_at"] for p in items})), quote=True
    )
    cards = "".join(_event_card(p) for p in items[:SHOWCASE_CARDS])

    return f"""<section class="sec--showcase">
  <div class="sb-banner">
    {hero_img}
    <div class="sb-scrim"></div>
    <div class="sb-inner">
      <div class="sb-head">
        <div class="sb-toprow">
          <span class="sb-kind">LIVE MD</span>
          <button class="sb-more" type="button">전체보기{icon('ChevronRight', 14)}</button>
        </div>
        <div class="sb-titles">
          <p class="sb-title">최애와 더 가까이!</p>
          <p class="sb-desc">최애 아티스트를 만날 수 있는 특별한 이벤트</p>
        </div>
      </div>
      <div class="sb-meta">
        <div class="sb-artist">
          <p class="sb-cap">아티스트</p>
          <div class="sb-artist-row">
            {avatar}
            <p class="sb-artist-name">{esc(lead['brand'])}</p>
          </div>
        </div>
        <div class="sb-timer" id="eventCountdown" data-deadlines="{deadlines}">
          <p class="sb-cap" id="cdLabelText">구매 종료까지</p>
          <div class="cd-clock" role="timer" aria-live="off">{''.join(tiles)}</div>
        </div>
      </div>
    </div>
  </div>
  <div class="sb-cards">{cards}</div>
  {_next_artists()}
</section>"""


QUICKMENU_STAGGER = 70  # 셀당 등장 간격(ms) — 좌 → 우


def build_quickmenu(items=None) -> str:
    items = QUICKMENU if items is None else items
    cells = []
    for i, (icon_key, label, href) in enumerate(items):
        ico = quickmenu_icon(icon_key) if icon_key else ""
        cells.append(
            f"""<a class="qm-item" href="{href}" target="_blank" rel="noreferrer" style="--d:{i * QUICKMENU_STAGGER}ms">
  <span class="qm-sq">{ico}</span>
  <span class="qm-label">{esc(label)}</span>
</a>"""
        )
    return f'<div class="qm-list">{"".join(cells)}</div>'


# Fan's Pick 등장 타임라인 — Figma 모션 키프레임(5612:54981·54990·54992·55002·
# 55004·55013, 16.4s 타임라인 기준)에서 그대로 옮긴 값.
#   ① 시상대(Rectangle)가 아래에서 올라오며 페이드인 (opacity 300ms / y 500ms 스프링)
#   ② 그 위 콘텐츠(아바타·순위 뱃지·이름·찜 수)가 위에서 톡 내려앉음
#      (opacity 300ms / y -8→0 400ms / scale .7→1 450ms 스프링)
# 순서는 3위 → 2위 → 1위.
PODIUM_TIMING = {           # place: (시상대 delay, 콘텐츠 delay, 시상대 시작 y)
    "third":  (0,   200, 40),
    "second": (250, 500, 55),
    "first":  (500, 750, 80),
}


def build_podium(items=None) -> str:
    items = PODIUM if items is None else items
    stands = []
    for p in items:
        src = find_img("artist", p["key"])
        img = (f'<img src="{src}" alt="{esc(p["name"])}">' if src
               else f'<span class="avatar-ph">{esc(p["name"][:1])}</span>')
        crown = '<span class="crown">👑</span>' if p["place"] == "first" else ""
        d_bar, d_content, from_y = PODIUM_TIMING[p["place"]]
        style = f"--d-bar:{d_bar}ms;--d-content:{d_content}ms;--bar-from:{from_y}px"
        stands.append(
            f"""<div class="stand stand--{p['place']}" style="{style}" data-delay="{d_content}" data-key="{p['key']}">
  <div class="stand-top">
    <div class="stand-avatar">{crown}
      <span class="avatar avatar--48">{img}</span>
      <span class="rank rank--{p['place']}">{p['rank']}</span>
    </div>
    <div class="stand-meta">
      <p class="stand-name">{esc(p['name'])}</p>
      <p class="stand-count">{icon('HeartFill', 14)}<span class="count" data-to="{p['count']}">0</span></p>
    </div>
  </div>
  <div class="stand-block-wrap"><div class="stand-block"></div></div>
</div>"""
        )
    return f'<div class="podium">{"".join(stands)}</div>'


def build_artist_wish(items=None, noun: str = "아티스트") -> str:
    """'나의 최애 아티스트를 찜해 보세요!' — Figma 7703:231973 Participation section.
    1위 카드만 처음부터 찜한 상태(파란 테두리 + '찜 완료!')로 시작하고 나머지는
    빈 하트 '찜하기' 상태 — 실제로 버튼을 누르면 두 상태를 오간다(awish-btn, JS).
    캐릭터 홈에서는 noun="브랜드" 로 불러 상단 탭(CAT_TABS_CHARACTER)의 ARTIST ->
    브랜드 변경과 같은 표현을 쓴다."""
    items = ARTIST_WISH if items is None else items
    cards = []
    for a in items:
        src = find_img("artist", a["key"])
        avatar = (
            f'<img src="{src}" alt="{esc(a["name"])}">' if src
            else f'<span class="awish-avatar-ph">{esc(a["name"][:2])}</span>'
        )
        liked = bool(a.get("liked"))
        base_count = a["count"] - 1 if liked else a["count"]  # JS 는 이 기준치에 ±1 한다
        cards.append(f"""<div class="awish-card{' is-liked' if liked else ''}" data-count="{base_count}" data-key="{a['key']}">
  <span class="awish-rank">{esc(a['rank'])}</span>
  <span class="awish-avatar">{avatar}</span>
  <p class="awish-name">{esc(a['name'])}</p>
  <p class="awish-count"><span class="awish-count-num">{a['count']:,}</span>명 이 찜했어요</p>
  <button class="awish-btn" type="button" aria-pressed="{'true' if liked else 'false'}">
    {icon('HeartFill', 18, 'awish-ico awish-ico--on')}{icon('Heart', 18, 'awish-ico awish-ico--off')}
    <span class="awish-label">{'찜 완료!' if liked else '찜하기'}</span>
  </button>
</div>""")
    return f"""<section class="sec sec--artistwish">
  <div class="awish-head">
    <div class="awish-head-text">
      <h2 class="sec-title">나의 <span class="accent">최애 {esc(noun)}</span>를 찜해 보세요!</h2>
      <p class="sec-sub">매일 새롭게 찜할 수 있어요</p>
    </div>
    <button class="text-btn" type="button">찜하러 가기{icon('ChevronRight', 18)}</button>
  </div>
  <div class="awish-row">{''.join(cards)}<i class="row-end"></i></div>
  <button class="awish-more" type="button">다른 {esc(noun)} 찜하기{icon('ChevronRight', 20)}</button>
  <p class="awish-request">아직 내 최애가 등록되지 않았다면? <a href="#" class="awish-request-link">요청하기</a></p>
</section>"""


def build_collections(items: list[dict], genre: str) -> str:
    """NOVERA Collection 구좌. 장르별로 노출 컬렉션이 달라(COLLECTIONS_KPOP /
    COLLECTIONS_CHARACTER) 두 홈이 각자 자신의 섹션을 따로 그린다 — 더 이상 하나의
    DOM 노드를 앵커 사이로 옮겨 쓰지 않는다. 히어로는 Figma Collection Banner
    템플릿(180px 이미지 + 195px 텍스트 패널) 그대로."""
    tabs, panels = [], []
    for i, c in enumerate(items):
        active = " is-active" if i == 0 else ""
        tabs.append(
            f'<button class="tab{active}" type="button" data-col="{c["key"]}">'
            f'<span class="tab-label">{esc(c["tab"])}</span><span class="tab-underline"></span></button>'
        )
        hero_src = find_img("banner", c["hero"])
        img_tag = f'<img src="{hero_src}" alt="{esc(c["title"])}">' if hero_src else ""
        panels.append(
            f"""<div class="col-panel{active}" data-col="{c['key']}">
  <div class="col-hero" style="background:{c['hero_bg']}">
    <div class="col-hero-img">{img_tag}</div>
    <div class="col-hero-fade" style="background:{c['fade']}"></div>
    <div class="col-hero-text">
      <span class="col-hero-badge" style="background:{c['badge_bg']};color:{c['badge_fg']}">COLLECTION</span>
      <p class="col-hero-headline" style="color:{c['headline_fg']}">{c['headline']}</p>
    </div>
  </div>
  <div class="col-body">
    <div class="col-head">
      <h3 class="col-title">{esc(c['title'])}</h3>
      <p class="col-desc">{esc(c['desc'])}</p>
    </div>
    {product_row(c['items'])}
  </div>
</div>"""
        )
    return f"""<section class="sec sec--collection" id="collection-{genre}">
  <div class="col-top">
    <h2 class="sec-title col-title-lines"><span class="col-title-pre">오직 NOVERA shop에서만,</span>
      <span class="col-title-accent">NOVERA Collection</span></h2>
  </div>
  <div class="tabbar tabbar--collection"><div class="tabs"><div class="tabs-inner">{''.join(tabs)}</div></div></div>
  <div class="col-panels">{''.join(panels)}</div>
</section>"""


def build_character_home(inline_banner: str) -> str:
    """캐릭터 홈 전용 콘텐츠 (Figma 5596:53135). 케이팝 홈과 섹션 구성·순서를 그대로
    맞추되(지금 가장 인기 있어요 -> 당신의 최애는? -> 찜하기 캐러셀 -> PRE-ORDER ->
    New Arrival -> 인라인 배너 -> Collection), LIVE MD(비디오콜·팬사인 등 아이돌
    이벤트) 쇼케이스만 캐릭터 홈엔 해당 구좌가 없어 뺀다. NOVERA Collection 은
    케이팝 홈과 노출 세트가 달라(ZO&FRIENDS·귀멸의 칼날) 캐릭터 전용 데이터로 그린다."""
    return f"""<section class="mainbanner">
    <div class="mb-track">{build_banners(MAIN_BANNERS_CHARACTER)}</div>
  </section>

  <section class="sec sec--quickmenu">
    {build_quickmenu(QUICKMENU_CHARACTER)}
  </section>

  <section class="sec">
    {section_header("지금 가장 인기 있어요", "지금 이 순간, 핫한 인기 상품들만 모았어요")}
    {product_row(CHAR_TRENDING)}
  </section>

  <section class="sec sec--rank">
    {section_header(None, "팬들이 선택한 최애 TOP 3를 확인해 보세요", "찜하러 가기",
                     title_html='당신의 <span class="accent">최애는?</span>')}
    {build_podium(PODIUM_CHARACTER)}
    <div class="notice-box">
      <p class="notice-head">아티스트 랭킹 정보
        <span class="tooltip-wrap" tabindex="0">
          {icon('CircleInfoFill', 14)}
          <span class="tooltip-bubble" role="tooltip">Last update 2026.08.18 14:00 (KST)</span>
        </span>
      </p>
      <p class="notice-body">팬들이 직접 참여한 찜하기 수치 기준 데이터예요.<br>좋아하는 최애에 아낌없이 찜해보세요!</p>
    </div>
  </section>

  {build_artist_wish(ARTIST_WISH_CHARACTER, noun="브랜드")}

  <section class="sec">
    {section_header("PRE-ORDER", "지금 가장 핫한 블로키 신상 피규어를 만나보세요")}
    {product_row(S['preorder'])}
  </section>

  <section class="sec sec--newarrival">
    <div class="newarrival-banner">
      <p class="newarrival-title">{cascade_text("오늘의 신상품, 새로 들어왔어요", "na-ch")}</p>
      <p class="newarrival-sub">{cascade_text("따끈따끈 새로운 상품을 먼저 만나보세요!", "na-ch", start_ms=620)}</p>
    </div>
    {product_row(CHAR_NEW_ARRIVAL)}
  </section>

  <div class="inline-banner">
    <a class="banner-frame" href="#"><img src="{inline_banner}" alt=""></a>
  </div>

  {build_collections(COLLECTIONS_CHARACTER, "character")}"""


def build_cat_tabs(items: list[tuple], genre: str) -> str:
    out = []
    for label, active, new in items:
        cls = " is-active" if active else ""
        badge = '<span class="tab-n">N</span>' if new else ""
        if label in CAT_TAB_LINKS:
            out.append(
                f'<a class="tab" href="{CAT_TAB_LINKS[label]}" target="_blank" rel="noreferrer">'
                f'<span class="tab-label">{esc(label)}{badge}</span><span class="tab-underline"></span></a>'
            )
            continue
        out.append(
            f'<button class="tab{cls}" type="button"><span class="tab-label">{esc(label)}{badge}</span>'
            '<span class="tab-underline"></span></button>'
        )
    hidden = "" if genre == "kpop" else " hidden"
    return (f'<nav class="tabbar tabbar--category home-genre-nav" data-genre="{genre}"{hidden}><div class="tabs">'
            f'<div class="tabs-inner">{"".join(out)}</div></div></nav>')


def build_footer() -> str:
    """Figma Footer(5257:59492). 메뉴 13/600 #888e9c, 개인정보처리방침만 14/600 #a6acb7.
    <b> 태그는 쓰지 않는다 — Pretendard Variable 에서 bolder 가 900 으로 해석됨."""
    menu = ["공지사항", "FAQ", "이용약관"]
    menu_html = "".join(f'<a class="ft-menu-item" href="#">{esc(m)}</a>' for m in menu)
    menu_html += '<a class="ft-menu-item ft-menu-item--strong" href="#">개인정보처리방침</a>'
    menu_html += "".join(
        f'<a class="ft-menu-item" href="#">{esc(m)}</a>'
        for m in ["쿠키 정책", "쿠키 설정", "개인정보 선택"]
    )

    def pair(label, value, link=None):
        v = f'<span class="ft-val">{value}</span>'
        if link:
            v += f'<a class="ft-link" href="{link[1]}">{esc(link[0])}</a>'
        return f'<span class="ft-pair"><span class="ft-key">{esc(label)}</span>{v}</span>'

    sep = ""
    row1 = sep.join([
        pair("상호", "(주)다날엔터테인먼트"),
        pair("대표이사", "현능호"),
        pair("주소", "(13590) 경기도 성남시 분당구 황새울로311번길 36 2층"),
        pair("사업자등록번호", "129-86-70437"),
        pair("통신판매업신고번호", "2012-경기성남-0116", ("정보확인", "#")),
    ])
    row2 = sep.join([
        pair("개인정보보호관리책임자", "현능호"),
        pair("호스팅 제공자", "아마존웹서비스(AWS)"),
        f'<span class="ft-pair"><span class="ft-key">CS센터/문의</span>'
        f'<a class="ft-link" href="mailto:cs@novera.town">cs@novera.town</a></span>',
    ])

    return f"""<footer class="footer">
  <div class="ft-divider"></div>
  <div class="ft-contents">
    <div class="ft-top">
      <div class="ft-logo">{brand_svg('danal')}</div>
      <nav class="ft-menu">{menu_html}</nav>
    </div>
    <div class="ft-info">
      <div class="ft-info-row">{row1}</div>
      <div class="ft-info-row">{row2}</div>
    </div>
    <div class="ft-sns">
      <a class="ft-sns-item" href="#" aria-label="X">{brand_svg('x')}</a>
      <a class="ft-sns-item" href="#" aria-label="Instagram">{brand_svg('insta')}</a>
    </div>
    <div class="ft-rights">
      <div class="ft-divider"></div>
      <p class="ft-copy">© 2026 DANAL Entertainment.Co., Ltd. All rights reserved.</p>
    </div>
  </div>
</footer>"""


def build_banner_sheet() -> str:
    """메인 배너를 누르면 열리는 어드민 등록 시트.
    배경 이미지 + 텍스트만 입력하면 딤/타이포/페이지네이션은 자동 합성된다."""
    return f"""<div class="scrim" id="bnScrim" hidden></div>
<section class="sheet" id="bnSheet" role="dialog" aria-modal="true" aria-labelledby="bnSheetTitle" hidden>
  <div class="sheet-grip"></div>
  <header class="sheet-head">
    <div class="sheet-head-text">
      <h2 class="sheet-title" id="bnSheetTitle">메인 배너 등록</h2>
      <p class="sheet-desc">배경 이미지와 텍스트만 입력하면 나머지는 자동으로 만들어져요.</p>
    </div>
    <button class="sheet-close" type="button" id="bnClose" aria-label="닫기">{icon('X', 20)}</button>
  </header>

  <div class="sheet-body">
    <div class="field">
      <p class="field-label">미리보기</p>
      <div class="bn-preview" id="bnPreview">
        <div class="mb-bg mb-bg--coupon"><img id="bnPvImg" src="" alt=""></div>
        <div class="mb-dim"></div>
        <div class="mb-bottom mb-bottom--preview">
          <div class="mb-text">
            <p class="mb-label" id="bnPvLabel"></p>
            <p class="mb-title" id="bnPvTitle"></p>
          </div>
          <div class="mb-pagination-inline"><span class="mb-page-cur" id="bnPvPage">01</span><span class="mb-page-sep">|</span><span class="mb-page-tot">{len(MAIN_BANNERS):02d}</span></div>
        </div>
      </div>
    </div>

    <div class="field">
      <p class="field-label">배경 이미지<span class="field-req">필수</span></p>
      <label class="upload" for="bnFile">
        <input type="file" id="bnFile" accept="image/*" hidden>
        <span class="upload-thumb"><img id="bnThumb" src="" alt=""></span>
        <span class="upload-text">
          <span class="upload-title">이미지 업로드</span>
          <span class="upload-hint">권장 750×640 (2x) · JPG / PNG / WebP</span>
        </span>
      </label>
      <p class="upload-check" id="bnCheck" hidden></p>
    </div>

    <div class="field">
      <p class="field-label">라벨<span class="field-count" id="bnLabelCount">0/24</span></p>
      <input class="input" id="bnLabel" maxlength="24" placeholder="예) WELCOME COUPON">
    </div>

    <div class="field">
      <p class="field-label">타이틀<span class="field-count" id="bnTitleCount">0/60</span></p>
      <textarea class="input input--area" id="bnTitle" rows="2" maxlength="60"
        placeholder="예) 회원가입만 해도&#10;전상품 1,000원 즉시 할인!"></textarea>
    </div>

    <div class="field">
      <p class="field-label">연결 링크<span class="field-hint">선택</span></p>
      <input class="input" id="bnLink" placeholder="https://shop.novera.town/...">
    </div>

    <div class="auto-note">
      <p class="auto-note-title">{icon('Notice', 16)}자동으로 적용되는 항목</p>
      <ul class="auto-note-list">
        <li>업로드한 이미지가 배너 전체를 꽉 채움 (가로세로 비율은 유지, 넘치는 부분만 크롭)</li>
        <li>하단 그라데이션 딤 (0% → 16% → 64%)</li>
        <li>라벨 12·SemiBold / 타이틀 20·Bold 타이포와 좌우 여백</li>
        <li>슬라이드 순번 페이지네이션과 4초 자동 롤링</li>
      </ul>
    </div>
  </div>

  <footer class="sheet-foot">
    <button class="btn btn--ghost" type="button" id="bnCancel">취소</button>
    <button class="btn btn--solid" type="button" id="bnApply">배너 적용</button>
  </footer>
</section>
<div class="bn-toast" id="bnToast">{icon('CircleCheckFill', 16)}<span id="bnToastMsg">배너가 적용되었어요</span></div>"""



# 카테고리 실측 — shop.novera.town 운영 서버 직접 확인(2026-10-27).
# ALBUM(PCTGY1)/MD(PCTGY2) 서브카테고리를 실제 코드 그대로 쓰고, MD 쪽은 성격에 따라
# K-POP(아이돌 이벤트형 굿즈) ↔ 캐릭터(IP 굿즈) 로 나눠 각 장르 사이드바에 배치한다.
# 캐릭터 쪽 분류는 캐릭터 홈 퀵메뉴(피규어·인형·리빙·악세사리·문구)와 동일 기준.
ALBUM_SUB = [
    ("CD", f"{SITE}/categories/PCTGY1/PCTGY1_2"),
    ("Vinyl", f"{SITE}/categories/PCTGY1/PCTGY1_3"),
    ("DVD/Blu-ray", f"{SITE}/categories/PCTGY1/PCTGY1_1"),
    ("Digital", f"{SITE}/categories/PCTGY1/PCTGY1_4"),
]
MD_SUB_KPOP = [
    ("응원봉", f"{SITE}/categories/PCTGY2/PCTGY2_5"),
    ("포토/카드", f"{SITE}/categories/PCTGY2/PCTGY2_2"),
    ("의류", f"{SITE}/categories/PCTGY2/PCTGY2_1"),
]
MD_SUB_CHARACTER = [
    ("피규어/인형", f"{SITE}/categories/PCTGY2/PCTGY2_6"),
    ("리빙", f"{SITE}/categories/PCTGY2/PCTGY2_7"),
    ("문구", f"{SITE}/categories/PCTGY2/PCTGY2_3"),
    ("악세사리", f"{SITE}/categories/PCTGY2/PCTGY2_4"),
]

# Figma Left Sidebar(6034:190360) 실측 — ALBUM·MD 가 아코디언(서브카테고리 펼침)으로
# 바뀌었다. K-POP 전용(ALBUM·LIVE MD·ARTIST)은 캐릭터 사이드바에는 없다.
# LIVE MD 는 Figma 7744:245430 기준 ALBUM·MD 와 같은 아코디언(쉐브런 포함) 컴포넌트를
# 쓴다 — 운영 사이트엔 LIVE MD 하위 카테고리가 따로 없어, 펼치면 실제 LIVE MD
# 카테고리로 가는 링크 한 줄만 보여준다.
LIVEMD_SUB = [("LIVE MD 전체보기", f"{SITE}/categories/PCTGY3")]
# SPHERE 하위 메뉴 — 운영 사이트 사이드바 실측(2026-12-28). 순서·이름·LIVE/END 상태를
# 그대로 옮겼다. 디즈니만 운영 페이지 대신 이 저장소의 프로토타입으로 연결한다.
SPHERE_SUB = [
    ("디즈니 스타라이트 빌리지", DISNEY_PAGE, "LIVE"),
    ("귀멸의 칼날 1", f"{SITE}/sphere/1", "END"),
    ("윤종신", f"{SITE}/sphere/2", "END"),
    ("귀멸의 칼날 운영 안내", f"{SITE}/kimetsu_ex_kr", "END"),
    ("다날스퀘어 in 성수", f"{SITE}/danal-square", "END"),
    ("귀멸의 칼날 2", f"{SITE}/sphere/3", "END"),
]


def sub_links(items, cls: str) -> str:
    """사이드바·드로어 아코디언의 하위 링크. 세 번째 값(LIVE/END)이 있으면 상태 뱃지를 단다."""
    out = []
    for label, href, *status in items:
        st = status[0] if status else ""
        badge = f'<span class="nav-st nav-st--{st.lower()}">{st}</span>' if st else ""
        end = " is-end" if st == "END" else ""
        out.append(f'<a class="{cls}{end}" href="{href}" target="_blank" rel="noreferrer">{esc(label)}{badge}</a>')
    return "".join(out)


SIDENAV_KPOP = [
    dict(icon="home", label="HOME", kind="link", href=f"{SITE}/"),
    dict(icon="album", label="ALBUM", kind="accordion", items=ALBUM_SUB),
    dict(icon="md", label="MD", kind="accordion", items=MD_SUB_KPOP),
    dict(icon="livemd", label="LIVE MD", kind="accordion", items=LIVEMD_SUB),
    dict(icon="sphere", label="SPHERE", kind="accordion", items=SPHERE_SUB),
    dict(icon="collection", label="COLLECTION", kind="link", href=f"{SITE}/exhibitions"),
    dict(icon="profile", label="ARTIST", kind="link", href=f"{SITE}/artists"),
]
SIDENAV_CHARACTER = [
    dict(icon="home", label="HOME", kind="link", href=f"{SITE}/"),
    dict(icon="md", label="MD", kind="accordion", items=MD_SUB_CHARACTER),
    dict(icon="sphere", label="SPHERE", kind="accordion", items=SPHERE_SUB),
    dict(icon="collection", label="COLLECTION", kind="link", href=f"{SITE}/exhibitions"),
]


def build_sidenav(items: list[dict], genre: str) -> str:
    """486px 위에서 노출되는 고정 사이드 내비게이션.
    Figma Left Sidebar(6034:190360) 실측: 폭 232 고정 / 그룹 padding 24·16 /
    항목 padding 12·16, gap 12, rounded 8 / 라벨 Action/2 (14 SemiBold, tracking-1) /
    활성 항목만 bg #eef3ff + text #4f7cff. ALBUM·MD 는 아코디언 — 서브카테고리는
    실제 운영 서버 카테고리(ALBUM_SUB / MD_SUB_KPOP / MD_SUB_CHARACTER)를 그대로 쓴다.
    장바구니·좋아요·마이페이지는 GNB(헤더)에 이미 있어 여기서는 중복 노출하지 않는다."""
    rows = []
    for i, it in enumerate(items):
        if it["kind"] == "accordion":
            subs = sub_links(it["items"], "sn-sub-item")
            rows.append(f"""<div class="sn-accordion">
  <button class="sn-item sn-accordion-trigger" type="button" aria-expanded="false">
    <span class="sn-item-main">{sidenav_icon(it['icon'])}<span class="sn-label">{esc(it['label'])}</span></span>
    <span class="sn-chevron">{icon('ChevronRight', 16)}</span>
  </button>
  <div class="sn-sub" hidden>{subs}</div>
</div>""")
        else:
            badge = '<span class="sn-n">N</span>' if it.get("new") else ""
            cls = " is-active" if i == 0 else ""
            rows.append(
                f'<a class="sn-item{cls}" href="{it["href"]}" target="_blank" rel="noreferrer">'
                f'{sidenav_icon(it["icon"])}<span class="sn-label">{esc(it["label"])}{badge}</span></a>'
            )
    return f"""<aside class="sidenav home-genre-nav" data-genre="{genre}" aria-label="사이드 내비게이션"{' hidden' if genre != 'kpop' else ''}>
  <nav class="sn-group">{"".join(rows)}</nav>
</aside>"""


def build_notice_bar() -> str:
    """상단 고지 배너 — Figma Inline Banner(5439:86728) 레이아웃을 그대로 따르되
    (가운데 정렬 텍스트 + 우측 20px 닫기 아이콘 20px, Label/3 13·SemiBold/tracking-1)
    색상만 요청대로 블랙 배경 · 화이트 텍스트로 바꿨다."""
    return f"""<div class="noticebar" id="noticeBar" role="status">
  <p class="noticebar-text">디자인 시안으로 제작된 프로토타입입니다.</p>
  <button class="noticebar-close" type="button" id="noticeClose" aria-label="안내 닫기">{icon('X', 20)}</button>
</div>"""


# 모바일 드로어 — 사이드바와 같은 트리(SIDENAV_KPOP/CHARACTER)를 쓰되 "홈" 항목만
# 뺀다(드로어 헤더에 이미 로고 = 홈 링크가 있다).
DRAWER_KPOP = [it for it in SIDENAV_KPOP if it["icon"] != "home"]
DRAWER_CHARACTER = [it for it in SIDENAV_CHARACTER if it["icon"] != "home"]

DRAWER_UTIL = [
    ("User", "로그인", f"{SITE}/sign-in"),
    ("Heart", "좋아요", f"{SITE}/mypage/likes"),
    ("Bag", "장바구니", f"{SITE}/carts"),
]


def build_drawer() -> str:
    """좌측 사이드 드로어 내비게이션. 헤더의 햄버거 버튼으로 열고,
    스크림 탭 / ESC / 링크 선택 시 닫힌다. 라벨·링크는 사이드바(SIDENAV_KPOP/
    CHARACTER)와 같은 트리를 공유 — ALBUM·MD 는 아코디언으로 서브카테고리를 편다.
    두 장르 메뉴를 모두 그려 두고 장르 스위치로 보이는 쪽만 바꾼다."""
    def build_menu(items, genre):
        rows = []
        for it in items:
            if it["kind"] == "accordion":
                subs = sub_links(it["items"], "dw-sub-item")
                rows.append(f"""<div class="dw-accordion">
  <button class="dw-item dw-accordion-trigger" type="button" aria-expanded="false">
    <span class="dw-item-label">{esc(it['label'])}</span>
    {icon('ChevronRight', 16, 'dw-caret dw-chevron')}
  </button>
  <div class="dw-sub" hidden>{subs}</div>
</div>""")
            else:
                badge = '<span class="dw-n">N</span>' if it.get("new") else ""
                rows.append(
                    f'<a class="dw-item" href="{it["href"]}" target="_blank" rel="noreferrer">'
                    f'<span class="dw-item-label">{esc(it["label"])}{badge}</span>'
                    f'{icon("ChevronRight", 16, "dw-caret")}</a>'
                )
        hidden = "" if genre == "kpop" else " hidden"
        return f'<nav class="dw-menu home-genre-nav" data-genre="{genre}"{hidden}>{"".join(rows)}</nav>'

    menu = build_menu(DRAWER_KPOP, "kpop") + build_menu(DRAWER_CHARACTER, "character")
    util = "".join(
        f'<a class="dw-util" href="{href}" target="_blank" rel="noreferrer">'
        f'{icon(ic, 20)}<span>{esc(label)}</span></a>'
        for ic, label, href in DRAWER_UTIL
    )
    return f"""<div class="dw-scrim" id="dwScrim" hidden></div>
<aside class="drawer" id="drawer" aria-label="전체 메뉴" aria-hidden="true" hidden>
  <header class="dw-head">
    <a class="dw-logo" href="{SITE}/" target="_blank" rel="noreferrer">{brand_svg('logo-novera-shop')}</a>
    <button class="dw-close" type="button" id="dwClose" aria-label="메뉴 닫기">{icon('X', 20)}</button>
  </header>
  <div class="dw-search">{icon('Search', 18)}<span>검색어를 입력해 주세요</span></div>
  {menu}
  <div class="dw-divider"></div>
  <nav class="dw-utils">{util}</nav>
  <div class="dw-foot">
    <button class="lang" type="button">{icon('Globe', 16)}KO</button>
  </div>
</aside>"""


def build_cart_panel() -> str:
    """Figma 5477:75370 cart-sidebar-sticky — 데스크톱 우측 320px 장바구니 패널.
    프로토타입이라 담긴 상품이 없는 Empty 상태만 그린다."""
    def row(label, value, strong=False):
        cls = " cart-row--total" if strong else ""
        val = (f'<span class="cart-price"><span class="price-cur">KRW</span>'
               f'<span class="price-sym">₩</span><span class="price-num">{value}</span></span>'
               if strong else
               f'<span class="cart-amount"><span>₩</span><span>{value}</span></span>')
        return (f'<div class="cart-row{cls}"><span class="cart-key">{esc(label)}</span>'
                f'{val}</div>')

    return f"""<aside class="cartpanel" aria-label="장바구니 요약">
  <div class="cart-sticky">
    <div class="cart-head">
      <div class="cart-title-row">
        <p class="cart-title">장바구니</p>
        <span class="cart-count">0</span>
      </div>
      <label class="cart-all"><span class="cart-check"></span><span>전체 선택</span></label>
    </div>

    <div class="cart-empty">
      <span class="cart-empty-icon">{icon('Bag', 36)}</span>
      <div class="cart-empty-text">
        <p class="cart-empty-title">장바구니에 담긴 상품이 없어요</p>
        <p class="cart-empty-desc">지금 인기 있는 상품을 구경해볼까요?</p>
      </div>
      <a class="cart-empty-btn" href="https://shop.novera.town/" target="_blank" rel="noreferrer">상품 둘러보기</a>
    </div>

    <div class="cart-divider"></div>

    <div class="cart-summary">
      <div class="cart-rows">
        {row("총 상품 금액", "0")}
        {row("총 배송비", "0")}
      </div>
      {row("결제 예정 금액", "0", strong=True)}
    </div>

    <div class="cart-actions">
      <button class="cart-btn cart-btn--main" type="button" disabled>전체 구매하기</button>
      <a class="cart-btn cart-btn--sub" href="https://shop.novera.town/carts" target="_blank" rel="noreferrer">
        장바구니 전체보기{icon('ChevronRight', 20)}</a>
    </div>
  </div>
</aside>"""


def build_bottom_nav() -> str:
    # (아이콘, 라벨, 활성, 링크|None, 요소 id) — 카테고리는 링크 없이 사이드 드로어를 연다
    items = [
        ("HomeFill", "홈", True, f"{SITE}/", None),
        ("Category", "카테고리", False, None, "dwOpen"),
        ("Heart", "좋아요", False, f"{SITE}/mypage/likes", None),
        ("User", "마이", False, f"{SITE}/mypage", None),
    ]
    cells = ""
    for ic, label, act, href, el_id in items:
        cls = f'bn-item{" is-active" if act else ""}'
        inner = f'{icon(ic, 24)}<span>{esc(label)}</span>'
        if href:
            cells += f'<a class="{cls}" href="{href}" target="_blank" rel="noreferrer">{inner}</a>'
        else:
            attrs = ' id="dwOpen" aria-controls="drawer" aria-expanded="false"' if el_id else ""
            cells += f'<button class="{cls}" type="button"{attrs}>{inner}</button>'
    return f"""<nav class="bottomnav" id="bottomnav">
  <div class="bn-items">{cells}</div>
</nav>"""


# 언어 메뉴 — 운영 헤더 실측(2026-12-28). 번역본은 없으므로 한국어 외에는 운영 페이지로 보낸다.
LANGS = [
    ("한국어", "한국어", None),
    ("日本語", "일본어", f"{SITE}/ja"),
    ("ENG", "영어", f"{SITE}/en"),
    ("Español", "스페인어", f"{SITE}/es"),
]


def build_lang_menu() -> str:
    rows = ""
    for name, sub, href in LANGS:
        inner = f'<span class="lang-name">{name}</span><span class="lang-sub">{sub}</span>'
        if href:
            rows += f'<li><a class="lang-opt" href="{href}" target="_blank" rel="noreferrer">{inner}</a></li>'
        else:
            rows += f'<li><button class="lang-opt is-active" type="button" aria-current="true">{inner}</button></li>'
    return f"""<div class="lang-wrap" id="langWrap">
          <button class="lang" type="button" id="langBtn" aria-expanded="false" aria-controls="langMenu">{icon('Globe', 16)}KO</button>
          <ul class="lang-menu" id="langMenu" aria-label="언어 목록" hidden>{rows}</ul>
        </div>"""


def build_to_top() -> str:
    """맨 위로 버튼 — 운영과 같은 위치·크기·노출 조건(스크롤 300px 초과, 불투명도 50%)."""
    return """<button class="to-top" type="button" id="toTop" aria-label="맨 위로">
  <svg viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="M20 33V7.5M11 16.5L20 7.5L29 16.5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
</button>"""


GENRE_TABS = [("kpop", "K-POP"), ("character", "캐릭터")]


def build_genre_switch() -> str:
    """Figma CategoryTab(5612:55057 / 5620:56659) — 바텀 내비게이션 위에 뜨는
    K-POP↔캐릭터 세그먼트. 홈 콘텐츠 전체(메인 배너·퀵메뉴·Fan's Pick·
    Now Trending·New Arrival·인라인 배너)를 이걸로 통째로 갈아 끼운다."""
    items = []
    for i, (key, label) in enumerate(GENRE_TABS):
        active = " is-active" if i == 0 else ""
        items.append(
            f'<button class="gs-tab{active}" type="button" data-genre="{key}">{esc(label)}</button>'
        )
    return f'<div class="genre-switch" id="genreSwitch" role="tablist">{"".join(items)}</div>'


def build_header_genre_switch() -> str:
    """Figma TopNavigation(7629:210837, 6034:190358 데스크톱) 실측 — 로고 옆에 붙는
    텍스트형 K-POP/캐릭터 탭. 모바일 하단 pill(genre-switch)과 같은 역할이지만
    데스크톱 헤더 전용 모양(구분선으로 나눈 16px SemiBold 텍스트)이라 별도로 그린다.
    상태는 .gs-tab 과 동일하게 JS 가 함께 맞춰 준다."""
    parts = []
    for i, (key, label) in enumerate(GENRE_TABS):
        if i:
            parts.append('<span class="hdr-genre-div" aria-hidden="true"></span>')
        active = " is-active" if i == 0 else ""
        parts.append(
            f'<button class="hdr-genre-tab{active}" type="button" data-genre="{key}">{esc(label)}</button>'
        )
    return f'<div class="hdr-genre" id="hdrGenreSwitch" role="tablist">{"".join(parts)}</div>'


# ---------------------------------------------------------------- CSS
CSS = """
/* =========================================================================
   NOVERA Design System — Storybook 토큰
   develop--693fcc16142e19f5d9fb6f9c.chromatic.com / Foundation/*
   ========================================================================= */
:root{
  /* --- primitive : Foundation/Colors --- */
  --gray-50:#fcfdff; --gray-100:#f9fafd; --gray-150:#f4f6fb; --gray-200:#edf0f5;
  --gray-300:#e3e6ee; --gray-400:#c5c9d3; --gray-500:#a6acb7; --gray-600:#888e9c;
  --gray-700:#697180; --gray-800:#4b5465; --gray-900:#2f3744; --gray-950:#171c24;
  --blue-50:#f9fbff; --blue-100:#eef3ff; --blue-200:#cedbff; --blue-500:#6f94ff;
  --blue-600:#4f7cff; --blue-700:#355fea;
  --red-100:#ffeef1; --red-500:#f9556e; --red-600:#e6374f;
  --green-100:#f1fcf4; --green-500:#3fbe75;
  --yellow-100:#fffaee; --yellow-500:#ffc439;
  --base-white:#fff; --base-black:#000;
  --alpha-black8:rgba(0,0,0,.08); --alpha-black16:rgba(0,0,0,.16);
  --alpha-black40:rgba(0,0,0,.4); --alpha-black64:rgba(0,0,0,.64);
  --alpha-black80:rgba(0,0,0,.8);
  --alpha-white24:rgba(255,255,255,.24); --alpha-white40:rgba(255,255,255,.4);
  --alpha-white64:rgba(255,255,255,.64);
  --alpha-white80:rgba(255,255,255,.8);

  /* --- semantic : text / icon --- */
  --text-primary:var(--gray-900);   --text-secondary:var(--gray-700);
  --text-tertiary:var(--gray-600);  --text-muted:var(--gray-500);
  --text-disabled:var(--gray-400);  --text-inverse:var(--base-white);
  --text-positive:var(--green-500); --text-warning:var(--yellow-500);
  --text-negative:var(--red-600);
  --icon-primary:var(--gray-800);   --icon-secondary:var(--gray-600);
  --icon-muted:var(--gray-500);     --icon-fill:var(--gray-300);
  --icon-inverse:var(--base-white); --icon-positive:var(--green-500);

  /* --- semantic : bg / border --- */
  --bg-default:var(--base-white); --bg-subtle:var(--gray-100);
  --bg-muted:var(--gray-150);     --bg-gray:var(--gray-150);
  --bg-subtler:var(--gray-50);    --bg-inverse:var(--gray-900);
  --bg-darkgray:var(--gray-900);  --bg-darkgray-soft:var(--gray-700);
  --bg-darkgray-strong:var(--gray-950);
  --bg-positive:var(--green-100); --bg-warning:var(--yellow-100);
  --bg-primary:var(--blue-100);   --bg-negative:var(--red-100);
  --bg-mask:var(--alpha-black40); --bg-dim:var(--alpha-black64);
  --border-default:var(--gray-300); --border-strong:var(--gray-400);
  --border-thumbnail:var(--alpha-black8);

  /* --- brand --- */
  --brand1-default:var(--blue-600); --brand1-strong:var(--blue-700);
  --brand1-subtle:var(--blue-500);  --brand1-soft:var(--blue-100);

  /* --- rounded : Foundation/Rounded --- */
  --rounded-none:0; --rounded-xxs:4px; --rounded-xs:6px; --rounded-sm:8px;
  --rounded-md:12px; --rounded-lg:16px; --rounded-xl:24px; --rounded-full:999px;

  /* --- spacing : Foundation/Spacing --- */
  --spacing-2:2px;  --spacing-4:4px;  --spacing-8:8px;  --spacing-12:12px;
  --spacing-16:16px;--spacing-20:20px;--spacing-24:24px;--spacing-28:28px;
  --spacing-32:32px;--spacing-40:40px;

  /* --- componentSize --- */
  --componentSize-xs-height:26px; --componentSize-xs-iconSize:14px;
  --componentSize-sm-height:32px; --componentSize-sm-iconSize:16px;
  --componentSize-md-height:44px; --componentSize-md-iconSize:20px;
  --componentSize-lg-height:56px; --componentSize-lg-iconSize:24px;

  /* --- 자간 : Figma text style 의 letterSpacing 1 = 1% --- */
  --tracking-1:.01em;

  /* --- 모션 이징 : Figma 모션 키프레임에서 쓰는 두 커브 ---
     ease-out-quint 는 그대로 옮길 수 있고, 스프링은 linear() 를 지원하는
     브라우저에서만 원본 곡선으로 올린다 (아래 @supports) */
  --ease-out-quint:cubic-bezier(.22,1,.36,1);
  --ease-spring:cubic-bezier(.34,1.3,.64,1);

  /* --- 화면 좌우 거터 (Figma Mobile 375 기준) --- */
  --gutter:var(--spacing-20);          /* 본문 좌우 20px */
  --gutter-header:var(--spacing-16);   /* TopNavigation 16px */
  --gutter-tabs:var(--spacing-12);     /* 카테고리 탭바 12px (라벨 좌우 12 → 첫 라벨 24px) */
  --maxw:486px;
}

/* Figma 스프링(감쇠 진동) 곡선 원본 — linear() 이징을 지원하는 브라우저에서만 적용 */
@supports (transition-timing-function:linear(0,1)){
  :root{
    --ease-spring:linear(0, 0.0212, 0.0764, 0.1545, 0.2463, 0.3445, 0.4435, 0.5391,
      0.6282, 0.7091, 0.7805, 0.8421, 0.8939, 0.9365, 0.9704, 0.9967, 1.0162, 1.03,
      1.0389, 1.044, 1.0459, 1.0455, 1.0433, 1.04, 1.0359, 1.0314, 1.0269, 1.0224,
      1.0182, 1.0144, 1.011, 1.008, 1.0055, 1.0034, 1.0018, 1.0005, 0.9995, 0.9988,
      0.9983, 0.998, 0.9979, 0.9979, 0.998, 0.9981, 0.9983, 0.9985, 0.9987, 0.9989,
      0.9991, 0.9993, 0.9995);
  }
}

*{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
html{background:var(--bg-muted)}
body{
  font-family:'Pretendard Variable',Pretendard,-apple-system,BlinkMacSystemFont,
    'Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;
  color:var(--text-primary);background:var(--bg-muted);
  display:flex;justify-content:center;-webkit-font-smoothing:antialiased;
}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%}
.ico{display:block;flex:none}

.app{
  position:relative;width:100%;max-width:var(--maxw);min-height:100vh;
  background:var(--bg-default);overflow-x:clip;   /* hidden 은 스크롤 컨테이너가 되어 헤더·탭의 sticky 가 풀린다 */
  box-shadow:0 0 40px rgba(23,28,36,.12);
  padding-bottom:calc(80px + env(safe-area-inset-bottom));
}

/* ---------- 사이드 내비게이션 (Figma Left Sidebar 5443:57347) ---------- */
/* 데스크톱 브레이크포인트 아래에서는 숨기고 햄버거+드로어를 쓴다.
   데스크톱 레이아웃은 파일 하단 "Desktop 반응형" 블록에서 한꺼번에 다룬다 */
.sidenav{display:none}
.cartpanel{display:none}
.app-body{display:block}
.app-main{display:block;min-width:0}
/* K-POP ↔ 캐릭터 홈 전환. [hidden] 을 명시적으로 눌러 다른 규칙에 밀리지 않게 한다 */
.home-genre[hidden]{display:none}
.sn-group{display:flex;flex-direction:column;gap:2px;
  padding:var(--spacing-24) var(--spacing-16)}
/* 이 프로토타입의 --text-secondary 는 gray-700 에 물려 있는데 Figma 사이드바 라벨은
   text/secondary = gray-800(#4b5465) 이다. 전역 토큰을 건드리면 페이지 전반이
   같이 바뀌므로 여기서만 디자인 값에 맞춘다 */
.sn-item{display:flex;align-items:center;gap:var(--spacing-12);
  padding:var(--spacing-12) var(--spacing-16);border-radius:var(--rounded-sm);
  color:var(--gray-800)}
.sn-item:hover{background:var(--bg-gray)}
.sn-item.is-active{background:var(--bg-primary);color:var(--brand1-default)}
/* Figma 아이콘 프레임 실측 20x24 (글리프는 그 안에서 가운데 정렬) */
.sn-ico{flex:none;width:20px;height:24px;color:currentColor}
.sn-label{display:flex;align-items:center;gap:6px;
  font-size:14px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1);
  white-space:nowrap}
.sn-n{padding:1px var(--spacing-4);border-radius:var(--rounded-xxs);
  background:var(--bg-negative);color:var(--text-negative);
  font-size:10px;font-weight:600;line-height:1.5}
.home-genre-nav[hidden]{display:none}
/* ALBUM·MD 아코디언 — Figma 6034:190373 실측 */
.sn-accordion-trigger{width:100%;justify-content:space-between;cursor:pointer}
.sn-item-main{display:flex;align-items:center;gap:var(--spacing-12);min-width:0}
.sn-chevron{flex:none;display:flex;color:var(--icon-muted);
  transform:rotate(90deg);transition:transform .2s ease}
.sn-accordion.is-open .sn-chevron{transform:rotate(-90deg)}
.sn-sub{display:flex;flex-direction:column;padding:var(--spacing-4) var(--spacing-16)
    var(--spacing-4) 48px}
.sn-sub[hidden]{display:none}
.sn-sub-item{padding:var(--spacing-8) 0;color:var(--text-tertiary);
  font-size:13px;font-weight:500;line-height:1.4}
.sn-sub-item:hover{color:var(--text-primary)}
/* SPHERE 하위 메뉴의 진행 상태 — 운영 사이트 실측. 끝난 항목은 줄 전체를 50% 로 흐린다 */
.nav-st{display:inline-block;margin-left:6px;padding:1px var(--spacing-4);
  border-radius:var(--rounded-xxs);font-size:10px;font-weight:600;line-height:1.5;
  letter-spacing:var(--tracking-1);vertical-align:1px}
.nav-st--live{background:var(--bg-primary);color:var(--brand1-default)}
.nav-st--end{background:var(--bg-gray);color:var(--gray-800)}
.sn-sub-item.is-end,.dw-sub-item.is-end{opacity:.5}

/* ---------- 상단 고지 배너 (Figma Inline Banner 5439:86728) ---------- */
/* 텍스트는 배너 폭 기준 중앙, 닫기 버튼은 우측 20px 절대배치 -- 텍스트가 길어져도
   중앙 정렬이 닫기 버튼 때문에 밀리지 않는다 */
.noticebar{position:relative;display:flex;align-items:center;justify-content:center;
  min-height:36px;padding:var(--spacing-8) 48px;background:var(--gray-950)}
.noticebar-text{font-size:13px;font-weight:600;line-height:1.4;
  letter-spacing:var(--tracking-1);color:var(--text-inverse);text-align:center}
.noticebar-close{position:absolute;top:50%;right:20px;transform:translateY(-50%);
  display:flex;align-items:center;justify-content:center;padding:var(--spacing-4);
  color:var(--text-inverse);opacity:.7}
.noticebar-close:active{opacity:1}
.noticebar.is-closed{display:none}

/* ---------- TopNavigation ---------- */
.header{
  position:sticky;top:0;z-index:30;background:var(--bg-default);
  display:flex;align-items:center;height:52px;
  padding:var(--spacing-8) var(--gutter-header);
}
.header-inner{flex:1;display:flex;align-items:center;justify-content:space-between}
.logo{display:flex;margin-right:auto}
.logo svg{width:149px;height:18px}
/* 크리스마스 로고 (build.py XMAS_LOGO). 장식은 전부 absolute 라 헤더 레이아웃에 영향 없음 */
.logo[data-xmas]{position:relative}
.logo[data-xmas] > svg{position:relative}
.logo[data-xmas] > .xm-art{position:absolute;left:0;top:0;overflow:visible;pointer-events:none}
.xm-snow{--h:52px;position:absolute;left:-16px;top:50%;width:200px;height:var(--h);
  margin-top:calc(var(--h) / -2);overflow:hidden;pointer-events:none;
  -webkit-mask-image:linear-gradient(90deg,#000 75%,transparent);
  mask-image:linear-gradient(90deg,#000 75%,transparent)}
/* 헤더가 흰 배경이라 눈송이는 흰색 대신 옅은 하늘색 */
.xm-snow i{position:absolute;top:-6px;border-radius:50%;background:#D4E5FF;
  animation:xm-fall var(--t) linear var(--o) infinite}
@keyframes xm-fall{
  0%{transform:translate(0,0);opacity:0}
  12%{opacity:1}
  50%{transform:translate(var(--sway),calc((var(--h) + 6px) * .5))}
  80%{opacity:.9}
  100%{transform:translate(0,calc(var(--h) + 6px));opacity:0}
}
.xm-hat,.xm-caps{display:none}
.logo[data-xmas="symbol"] .xm-hat,.logo[data-xmas="o"] .xm-hat{display:block}
.logo[data-xmas="snow"] .xm-caps{display:block;transform:translateY(-1.3px)}
/* 모자 위치: SVG(200x25) 좌표계. 등장할 때 위에서 툭 얹히고, 호버하면 까딱인다 */
.logo[data-xmas="symbol"] .xm-hat{--at:translate(9.26px,3.19px) rotate(-8.2deg) scale(1.15)}
.logo[data-xmas="o"] .xm-hat{--at:translate(61.4px,4.2px) rotate(-20deg) scale(.9)}
.xm-hat{transform:var(--at);transform-origin:0 0;
  animation:xm-drop .8s cubic-bezier(.3,.7,.3,1) .3s backwards}
@keyframes xm-drop{
  0%{transform:translateY(-22px) var(--at) rotate(-16deg);opacity:0}
  55%{transform:translateY(0) var(--at) rotate(5deg);opacity:1}
  78%{transform:translateY(-1.5px) var(--at) rotate(-3deg)}
  100%{transform:translateY(0) var(--at) rotate(0deg)}
}
@media (hover:hover){
  /* xm-drop 을 함께 유지해야 호버를 떼도 등장 모션이 다시 돌지 않는다 */
  .logo[data-xmas]:hover .xm-hat{animation:xm-drop .8s cubic-bezier(.3,.7,.3,1) .3s backwards,xm-nod .6s ease-in-out}
}
@keyframes xm-nod{
  0%,100%{transform:var(--at) rotate(0deg)}
  30%{transform:var(--at) rotate(-9deg)}
  65%{transform:var(--at) rotate(6deg)}
}
@media (prefers-reduced-motion:reduce){
  .logo[data-xmas] .xm-hat{animation:none}
  .xm-snow i{animation:none;top:calc(var(--h) * var(--rest))}
}
.head-actions{display:flex;align-items:center;gap:var(--spacing-8)}
.head-icons{display:flex;align-items:center}
.touch{position:relative;display:flex;align-items:center;justify-content:center;
  padding:var(--spacing-8);color:var(--icon-primary)}
.push-badge{
  position:absolute;top:0;right:0;min-width:16px;height:16px;padding:0 3px;
  display:flex;align-items:center;justify-content:center;border-radius:var(--rounded-full);
  background:var(--brand1-default);color:var(--text-inverse);box-shadow:0 0 0 1.5px var(--bg-default);
  font-size:10px;font-weight:700;letter-spacing:var(--tracking-1);line-height:1.4;
}
.lang{
  display:flex;align-items:center;gap:var(--spacing-4);
  height:var(--componentSize-sm-height);padding:0 var(--spacing-12) 0 var(--spacing-8);
  border-radius:var(--rounded-xs);background:var(--bg-gray);
  font-size:12px;font-weight:600;letter-spacing:var(--tracking-1);color:var(--text-secondary);
}
.lang .ico{color:var(--icon-secondary)}
.lang-wrap{position:relative}
.lang-menu{position:absolute;right:0;top:100%;z-index:50;width:176px;margin:4px 0 0;padding:6px;
  list-style:none;border-radius:12px;background:var(--bg-default);
  box-shadow:0 0 1px rgba(23,28,36,.08),0 1px 4px rgba(23,28,36,.08),0 2px 8px rgba(23,28,36,.12)}
.lang-menu[hidden]{display:none}
.lang-opt{display:flex;flex-direction:column;gap:2px;width:100%;padding:6px 12px;border-radius:6px;
  text-align:left;line-height:1.4;letter-spacing:var(--tracking-1)}
.lang-opt:hover,.lang-opt.is-active{background:var(--bg-gray)}
.lang-name{font-size:13px;font-weight:600;color:var(--text-secondary)}
.lang-sub{font-size:12px;color:var(--text-tertiary)}

/* ---------- 맨 위로 ---------- */
.to-top{position:fixed;right:20px;bottom:100px;z-index:39;width:48px;height:48px;padding:10px;
  border:1px solid #E8ECF5;border-radius:var(--rounded-full);background:#fff;color:#475569;
  box-shadow:0 4px 6px -1px rgba(0,0,0,.1),0 2px 4px -2px rgba(0,0,0,.1);
  opacity:0;pointer-events:none;visibility:hidden;transition:opacity .15s,visibility .15s}
.to-top.is-on{opacity:.5;pointer-events:auto;visibility:visible}
.to-top.is-on:hover{opacity:1}

/* ---------- 좌측 사이드 드로어 ---------- */
/* 스크림/드로어는 .app 이 아니라 뷰포트 기준으로 띄운다 -- .app 은 overflow-x:hidden
   이라 그 안에 두면 닫힌 상태(translateX(-100%))가 잘려 애니메이션이 끊긴다 */
.dw-scrim{position:fixed;inset:0;z-index:60;background:rgba(0,0,0,.28);
  opacity:0;transition:opacity .28s ease}
.dw-scrim.is-open{opacity:1}
.drawer{
  position:fixed;left:0;top:0;bottom:0;z-index:61;
  width:min(320px,86vw);display:flex;flex-direction:column;
  background:var(--bg-default);box-shadow:2px 0 24px rgba(23,28,36,.18);
  transform:translateX(-100%);transition:transform .3s cubic-bezier(.32,.72,0,1);
  overflow-y:auto;overscroll-behavior:contain;
  padding-bottom:calc(var(--spacing-16) + env(safe-area-inset-bottom));
}
.drawer.is-open{transform:none}
.dw-head{display:flex;align-items:center;justify-content:space-between;
  height:52px;padding:var(--spacing-8) var(--spacing-16)}
.dw-logo{display:flex}
.dw-logo svg{width:132px;height:16px}
.dw-close{display:flex;align-items:center;justify-content:center;
  padding:var(--spacing-8);margin-right:calc(var(--spacing-8) * -1);color:var(--icon-primary)}
.dw-search{display:flex;align-items:center;gap:var(--spacing-8);
  margin:var(--spacing-8) var(--spacing-16) var(--spacing-12);
  height:40px;padding:0 var(--spacing-12);border-radius:var(--rounded-sm);
  background:var(--bg-gray);color:var(--text-muted);font-size:14px;line-height:1.4}
.dw-search .ico{color:var(--icon-muted)}
.dw-menu{display:flex;flex-direction:column;padding:0 var(--spacing-8)}
.dw-item{display:flex;align-items:center;justify-content:space-between;gap:var(--spacing-8);
  padding:var(--spacing-12) var(--spacing-8);border-radius:var(--rounded-sm)}
.dw-item:active{background:var(--bg-gray)}
.dw-item-label{display:flex;align-items:center;gap:var(--spacing-4);
  font-size:16px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-primary)}
.dw-n{padding:1px var(--spacing-4);border-radius:var(--rounded-xxs);
  background:var(--bg-negative);color:var(--text-negative);
  font-size:10px;font-weight:700;line-height:1.5}
.dw-caret{color:var(--icon-muted)}
.dw-divider{height:1px;margin:var(--spacing-12) var(--spacing-16);background:var(--gray-200)}
/* ALBUM·MD 아코디언 (드로어) */
.dw-accordion-trigger{width:100%;cursor:pointer}
.dw-chevron{transform:rotate(90deg);transition:transform .2s ease}
.dw-accordion.is-open .dw-chevron{transform:rotate(-90deg)}
.dw-sub{display:flex;flex-direction:column;padding:0 var(--spacing-8) var(--spacing-8) var(--spacing-24)}
.dw-sub[hidden]{display:none}
.dw-sub-item{padding:var(--spacing-8);border-radius:var(--rounded-sm);
  color:var(--text-tertiary);font-size:14px;font-weight:500;line-height:1.4}
.dw-sub-item:active{background:var(--bg-gray);color:var(--text-primary)}
.dw-utils{display:flex;flex-direction:column;padding:0 var(--spacing-8)}
.dw-util{display:flex;align-items:center;gap:var(--spacing-12);
  padding:var(--spacing-12) var(--spacing-8);border-radius:var(--rounded-sm);
  font-size:14px;font-weight:600;line-height:1.4;color:var(--text-secondary)}
.dw-util:active{background:var(--bg-gray)}
.dw-util .ico{color:var(--icon-secondary)}
.dw-foot{margin-top:auto;padding:var(--spacing-16) var(--spacing-16) 0}
@media (prefers-reduced-motion:reduce){
  .drawer,.dw-scrim{transition:none}
}

/* ---------- Components/Tabs ---------- */
/* 구분선은 inset shadow — 높이(42px)에 영향 없이 풀블리드로 그림 */
.tabbar{position:relative;box-shadow:inset 0 -1px 0 var(--gray-200)}
.tabs{position:relative;overflow-x:auto;scrollbar-width:none}
.tabs::-webkit-scrollbar{display:none}
.tabs-inner{display:flex;align-items:center;width:max-content}
.tab{display:flex;flex-direction:column;align-items:center;justify-content:center}
.tab-label{
  position:relative;display:flex;align-items:center;justify-content:center;gap:var(--spacing-4);
  padding:var(--spacing-8) var(--spacing-12);
  font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-muted);white-space:nowrap;
}
.tab.is-active .tab-label{color:var(--text-primary)}
.tab-underline{height:2px;width:100%;background:var(--text-primary);opacity:0;
  transition:opacity .18s ease}
.tab.is-active .tab-underline{opacity:1}
.tab-n{
  position:absolute;top:0;right:-4px;padding:1px var(--spacing-4);
  border-radius:var(--rounded-xxs);
  font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;color:var(--text-negative);
}
/* 카테고리 탭바: 좌우 12px, 라벨 좌우 12px → 첫 라벨 텍스트 24px */
.tabbar--category{position:sticky;top:52px;z-index:29;background:var(--bg-default)}
.tabbar--category .tabs{padding:var(--spacing-4) var(--gutter-tabs) 0}
/* 컬렉션 탭바: 탭 박스가 거터(20)에서 시작, 라벨 좌우 16 → 첫 라벨 텍스트 36px (Figma) */
.tabbar--collection .tabs{padding:0 var(--gutter)}
.tabbar--collection .tab-label{padding:var(--spacing-8) var(--spacing-16)}

/* ---------- Main Banner (Figma 5664:102707 + 모션 타임라인) ---------- */
/* 시안 타임라인(16.4s / 4장 루프)을 그대로 옮긴 값 —
   슬라이드 1장당 4100ms = 3500ms 정지 + 600ms 이동.
   텍스트+페이지네이션(Bottom Container)은 이동 200ms 전에 사라지고,
   이동이 끝난 뒤 300ms 에 걸쳐 다시 나타난다. */
:root{
  --mb-slide-dur:600ms;
  --mb-slide-ease:cubic-bezier(.33,0,.1,1);
  --mb-fade-out:200ms;
  --mb-fade-in:300ms;
}
.mainbanner{position:relative;height:320px;overflow:hidden;touch-action:pan-y}
.mb-track{display:flex;height:100%;
  transition:transform var(--mb-slide-dur) var(--mb-slide-ease)}
.mb-slide{position:relative;flex:0 0 100%;height:320px;overflow:hidden}
/* 배너 이미지는 항상 세로 높이(container %) 기준으로 크기를 정하고 width:auto로
   원본 비율을 그대로 유지한다 -- 가로폭에는 절대 맞추지 않는다. 이미지가 컨테이너보다
   넓어지면 좌우는 overflow:hidden 으로 살짝만 잘리고, 좁으면 남는 여백을 각 배너의
   실제 색과 맞춘 배경으로 자연스럽게 채운다. */
/* 바탕 그라디언트는 인라인(각 슬라이드 Background Image 실측값)으로 들어오고,
   사진이 있으면 그 위에 얹힌다. 사진이 아직 없는 슬라이드는 그라디언트만 남는다 */
.mb-bg{position:absolute;inset:0;overflow:hidden;display:flex;align-items:center;justify-content:center}
/* 네 장 모두 Background Image 레이어를 통째로 내보낸 375x320 이미지라
   슬라이드별 특수 처리 없이 같은 규칙으로 채운다. 모바일에서는 배너와 비율이
   같아 크롭이 없고, 데스크톱(520x280)에서는 가로폭에 맞춰 늘어나며 위쪽만 남는다 */
.mb-bg img{width:100%;height:100%;object-fit:cover;object-position:50% 0}
.mb-dim{position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(0,0,0,0) 0%,var(--alpha-black16) 50%,var(--alpha-black64) 100%)}
/* Figma Bottom Container(5664:102715): 좌우 거터가 아닌 고정 폭 320 중앙 정렬,
   텍스트와 페이지네이션이 한 컨테이너 안에서 gap 24 · 아래 정렬로 나란히 서고
   슬라이드 전환 때 함께 페이드된다 */
.mb-bottom{position:absolute;left:0;right:0;bottom:28px;margin:0 auto;
  width:min(320px,calc(100% - 40px));display:flex;align-items:flex-end;
  gap:var(--spacing-24);
  transition:opacity var(--mb-fade-in) ease-out}
.mb-track.is-fading .mb-bottom{opacity:0;
  transition:opacity var(--mb-fade-out) ease-out}
.mb-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px}
.mb-label{font-size:12px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--alpha-white80)}
/* Title/5 — 20 / Bold 700. <b> 를 쓰면 Pretendard Variable 에서 900 으로 렌더됨 */
.mb-title{font-size:20px;font-weight:700;line-height:1.3;color:var(--text-inverse)}
.mb-title b,.mb-title strong{font-weight:700}
.mb-pagination{flex:none;display:flex;align-items:center;justify-content:center;
  gap:var(--spacing-4);padding:2px;font-size:11px;letter-spacing:var(--tracking-1);line-height:1.4;
  font-variant-numeric:tabular-nums;pointer-events:none}
.mb-page-cur{font-weight:600;color:var(--text-inverse)}
.mb-page-sep,.mb-page-tot{color:var(--alpha-white40)}
@media (prefers-reduced-motion:reduce){
  .mb-track,.mb-bottom{transition:none}
}

/* ---------- Section ---------- */
/* Figma 는 섹션 컨테이너 대부분이 상하 28px 로 균일하다(예: 7703:122996 Artist
   Ranking Section, 7703:231973 Participation section, PRE-ORDER/New Products
   Section 컨테이너) — 이전에 top 만 12px 로 좁게 잡혀 있던 걸 맞췄다. 퀵메뉴·
   Collection 처럼 다른 값을 쓰는 섹션은 각자 자기 클래스에서 덮어쓴다 */
.sec{padding:var(--spacing-28) 0}
.sec-head{display:flex;align-items:flex-start;gap:var(--spacing-20);padding:0 var(--gutter)}
.sec-head-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.sec-title{font-size:18px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.sec-sub{font-size:12px;font-weight:400;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary)}
.text-btn{
  display:flex;align-items:center;justify-content:center;gap:var(--spacing-4);
  height:var(--componentSize-sm-height);border-radius:var(--rounded-xs);
  font-size:12px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--text-muted);white-space:nowrap;
}
.text-btn .ico{color:var(--icon-muted)}

/* ---------- Meet Your Artist Event — Showcase Banner (Figma 5749:63751) ---------- */
.sec--showcase{padding-bottom:var(--spacing-8)}

/* Banner Area(5749:63752 / 5762:66430) 레이어 구조 — ① blue-700→blue-500 바탕
   그라디언트 ② 아티스트 컷 ③ 딤, 세 장을 뭉치지 않고 그대로 쌓는다.
   사진은 build_event_showcase() 에서 브레이크포인트별 화면비(모바일 375:234 ·
   데스크톱 520:234)로 미리 잘라 <picture> 로 내보내고, 여기서는 100%/100% 로
   그대로 채우기만 한다 */
.sb-banner{position:relative;overflow:hidden;
  background:linear-gradient(180deg,var(--blue-700) 0%,var(--blue-500) 100%)}
.sb-bg{position:absolute;inset:0}
.sb-bg picture,.sb-bg img{display:block;width:100%;height:100%}
.sb-bg img{object-fit:cover}
/* Figma Concept 3 - Showcase Banner(5762:66429) 실측 — 딤은 메인 배너(.mb-dim)와
   달리 위쪽이 가장 진하고(black80) 아래로 갈수록 옅어진다(mask=black40). 배너
   윗부분에 얹히는 LIVE MD 뱃지·타이틀의 대비를 확보하기 위함이라 방향을 다르게
   가져가는 게 의도다 */
.sb-scrim{position:absolute;inset:0;
  background:linear-gradient(180deg,var(--alpha-black80) 0%,var(--bg-mask) 100%)}
.sb-inner{position:relative;display:flex;flex-direction:column;align-items:center;
  gap:var(--spacing-24);padding:var(--spacing-20) var(--gutter) 48px}
.sb-head{display:flex;flex-direction:column;gap:var(--spacing-4);width:100%}
.sb-toprow{position:relative;display:flex;align-items:center;justify-content:space-between}
/* Figma 7744:242229 — 검정 필 대신 blue-500→blue-600 그라디언트, 10px 로 축소 */
.sb-kind{padding:var(--spacing-2) 6px;border-radius:var(--rounded-xxs);
  background:linear-gradient(180deg,var(--blue-500) 0%,var(--blue-600) 100%);
  color:var(--text-inverse);
  font-size:10px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.sb-more{position:absolute;top:-4px;right:-4px;display:flex;align-items:center;
  gap:var(--spacing-4);height:26px;padding:var(--spacing-4) 0;border-radius:var(--rounded-xs);
  font-size:11px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--text-muted)}
.sb-more .ico{color:var(--text-muted)}
.sb-titles{display:flex;flex-direction:column;gap:var(--spacing-4);width:100%;
  color:var(--text-inverse)}
.sb-title{font-size:22px;font-weight:700;line-height:1.3}
.sb-desc{font-size:12px;font-weight:400;line-height:1.4;letter-spacing:var(--tracking-1)}
.sb-meta{display:flex;align-items:flex-start;gap:var(--spacing-28);width:100%}
.sb-cap{font-size:11px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--alpha-white80)}
.sb-artist{flex:none;display:flex;flex-direction:column;gap:6px}
.sb-artist-row{display:flex;align-items:center;gap:6px}
.sb-artist-avatar{flex:none;width:20px;height:20px;border-radius:var(--rounded-full);
  overflow:hidden;border:1px solid var(--border-thumbnail);display:block}
.sb-artist-avatar img{width:100%;height:100%;object-fit:cover}
.sb-artist-name{font-size:16px;font-weight:700;line-height:1.3;color:var(--text-inverse);white-space:nowrap}
.sb-timer{flex:1;min-width:0;display:flex;flex-direction:column;gap:var(--spacing-2)}
.cd-clock{display:flex;align-items:flex-start;gap:var(--spacing-8)}
.cd-unit{display:flex;flex-direction:column;align-items:center;min-width:30px}
.cd-num{font-size:26px;font-weight:700;line-height:1.3;color:var(--text-inverse);
  font-variant-numeric:tabular-nums}
.cd-cap{font-size:10px;font-weight:400;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--alpha-white64)}
.cd-colon{width:8px;text-align:center;font-size:20px;font-weight:700;line-height:1.3;
  color:var(--alpha-white40)}
/* 남은 이벤트가 없을 때 — 숫자는 00 에서 멈추고 라벨만 종료를 알린다 */
.sb-timer.is-ended .cd-num{color:var(--alpha-white40)}

/* Overlapping Cards(5749:63783) — 배너 위로 30px 올라탄다 */
.sb-cards{position:relative;z-index:1;margin-top:-30px;padding:0 var(--gutter);
  display:flex;flex-direction:column;gap:var(--spacing-12)}
.ecard{display:flex;align-items:flex-start;gap:var(--spacing-12);padding:var(--spacing-12);
  border:1px solid var(--gray-200);border-radius:var(--rounded-lg);background:var(--bg-default)}
.ecard-img{position:relative;flex:none;display:block;width:80px;height:80px;
  border-radius:var(--rounded-sm);overflow:hidden;background:var(--bg-subtle)}
.ecard-img img{width:100%;height:100%;object-fit:cover}
.ecard-kind{position:absolute;left:3px;bottom:3px;padding:1px var(--spacing-4);
  border-radius:var(--rounded-xs);background:var(--bg-darkgray-strong);color:var(--text-inverse);
  font-size:10px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.ecard-body{flex:1;min-width:0;display:flex;flex-direction:column;gap:var(--spacing-4)}
.ecard-head{display:flex;flex-direction:column;gap:var(--spacing-4)}
.ecard-brand-row{display:flex;align-items:center;gap:10px}
.ecard-brand{flex:1;min-width:0;font-size:11px;font-weight:400;line-height:1.4;
  letter-spacing:var(--tracking-1);color:var(--text-tertiary);
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ecard-chips{flex:none;display:flex;flex-wrap:wrap;gap:var(--spacing-4)}
.ebadge{display:inline-flex;align-items:center;gap:var(--spacing-2);
  padding:1px var(--spacing-4);border-radius:var(--rounded-xs);
  font-size:10px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.ebadge--primary{background:var(--bg-primary);color:var(--brand1-default)}
.ebadge--primary .ico{color:var(--brand1-default)}
.ebadge--warning{background:var(--bg-warning);color:var(--text-warning)}
.ebadge--warning .ico{color:var(--text-warning)}
/* 시안 제목은 2행 — 1행 이벤트 시리즈명, 2행 상품명. 둘 다 Label/3 */
.ecard-name{display:flex;flex-direction:column;
  font-size:13px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-primary)}
.ecard-sub,.ecard-title{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
/* 썸네일 파일이 아직 없을 때의 자리표시 — 브랜드 이니셜 */
.ecard-ph,.na-ph,.sb-artist-avatar--ph{
  display:flex;align-items:center;justify-content:center;
  background:linear-gradient(180deg,var(--bg-gray) 0%,var(--bg-primary) 100%);
  color:var(--brand1-default);font-weight:700}
.ecard-ph,.na-ph{width:100%;height:100%}
.ecard-ph{font-size:24px}
.na-ph{font-size:13px}
/* 아바타 자리표시는 .sb-artist-avatar 와 같은 요소에 붙으므로 크기를 다시 못박는다 */
.sb-artist-avatar--ph{width:20px;height:20px;font-size:10px;line-height:1}
.ecard-price-area{display:flex;flex-direction:column;gap:var(--spacing-4)}
/* 가로형 카드의 가격은 그리드 카드(16 Bold)보다 한 단계 작다 — Subtitle/3 */
.ecard .price-num{font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1)}
.ecard-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.em-cell{display:inline-flex;align-items:center;gap:var(--spacing-2);
  font-size:10px;font-weight:400;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--text-muted);white-space:nowrap}
.em-cell .ico{color:var(--text-muted)}
.em-sep{flex:none;width:1px;height:10px;background:var(--border-default)}

/* NextArtistPreview(5749:63826) — 가장 임박한 칩만 선명하게 */
.sb-next{display:flex;align-items:flex-start;gap:var(--spacing-12);
  padding:10px var(--gutter) var(--spacing-20);
  overflow-x:auto;scrollbar-width:none}
.sb-next::-webkit-scrollbar{display:none}
.na-item{flex:none;display:flex;align-items:center;gap:var(--spacing-8);
  padding:var(--spacing-8);border-radius:var(--rounded-md);background:var(--bg-muted)}
.na-item:not(:first-child){opacity:.7}
.na-avatar{flex:none;width:32px;height:32px;border-radius:var(--rounded-full);
  overflow:hidden;display:block;background:var(--bg-subtle)}
.na-avatar img{width:100%;height:100%;object-fit:cover}
.na-text{display:flex;flex-direction:column;gap:1px;white-space:nowrap}
.na-name{font-size:10px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--text-primary)}
.na-time{font-size:10px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary);font-variant-numeric:tabular-nums}

@media (max-width:359px){
  .sb-meta{flex-direction:column;gap:var(--spacing-12)}
}

/* ---------- Quick Menu (Figma 5612:54901, 이벤트 바로가기) ---------- */
/* 셀 60×73 / 갭 8 / 아이콘 스퀘어 48×48 rounded-12 (좌우 6·상하 4) / 라벨 60×17 */
.sec--quickmenu{padding:var(--spacing-24) 0 var(--spacing-20)}
.qm-list{display:flex;align-items:flex-start;justify-content:center;gap:6px 8px;
  padding:0 var(--gutter);
  overflow-x:auto;scrollbar-width:none}
.qm-list::-webkit-scrollbar{display:none}
/* 셀은 시안대로 60px 고정 — 라벨이 그보다 길면(대면 이벤트) 말줄임 대신
   갭 안쪽으로 살짝 넘쳐 흐르게 둔다 (Figma 렌더와 동일) */
.qm-item{display:flex;flex-direction:column;align-items:center;flex:none;width:60px}
/* 스크롤 진입 시 좌 → 우 로 아이콘이 올라오고, 라벨이 뒤따라 뜬다 */
.qm-sq{opacity:0;transform:translateY(14px) scale(.84);
  transition:opacity .34s ease var(--d),
             transform .5s cubic-bezier(.34,1.45,.6,1) var(--d)}
.qm-list.is-in .qm-sq{opacity:1;transform:none}
.qm-label{opacity:0;transform:translateY(6px);
  transition:opacity .3s ease calc(var(--d) + 110ms),
             transform .34s cubic-bezier(.22,1,.36,1) calc(var(--d) + 110ms)}
.qm-list.is-in .qm-label{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){
  .qm-sq,.qm-label{transition:none;opacity:1;transform:none}
}
.qm-sq{display:flex;align-items:center;justify-content:center;
  width:48px;height:48px;margin:4px 6px;border-radius:var(--rounded-md);
  background:linear-gradient(180deg,var(--bg-gray) 0%,var(--bg-primary) 100%)}
.qm-sq svg{width:36px;height:36px}
.qm-label{
  display:block;width:100%;padding:0 2px;font-size:12px;font-weight:600;
  letter-spacing:var(--tracking-1);line-height:1.4;
  color:var(--text-secondary);text-align:center;white-space:nowrap;overflow:visible;
}
.avatar{display:block;border-radius:var(--rounded-full);overflow:hidden;
  border:1px solid var(--border-thumbnail);background:var(--bg-muted)}
.avatar--48{width:48px;height:48px}
.avatar img{width:100%;height:100%;object-fit:cover}
.avatar-ph{display:flex;align-items:center;justify-content:center;width:100%;height:100%;
  background:linear-gradient(180deg,var(--bg-gray) 0%,var(--bg-primary) 100%);
  color:var(--brand1-default);font-size:18px;font-weight:700;line-height:1}

/* ---------- ProductCard row ---------- */
.prow{display:flex;gap:var(--spacing-12);padding-left:var(--gutter);
  margin-top:var(--spacing-16);overflow-x:auto;
  scroll-snap-type:x proximity;scroll-padding-left:var(--gutter);scrollbar-width:none}
.prow::-webkit-scrollbar{display:none}
.row-end{flex:0 0 var(--gutter);height:1px}
.pcard{flex:0 0 140px;display:flex;flex-direction:column;gap:var(--spacing-12);
  scroll-snap-align:start}
.pcard-img{position:relative;width:140px;height:140px;border-radius:var(--rounded-sm);
  overflow:hidden;background:var(--bg-subtle)}
.pcard-img>img{width:100%;height:100%;object-fit:cover}
.pcard-img-ph{display:flex;align-items:center;justify-content:center;width:100%;height:100%;
  background:linear-gradient(180deg,var(--bg-gray) 0%,var(--bg-primary) 100%);
  color:var(--brand1-default);font-size:32px;font-weight:700;line-height:1}
.pcard-scrim{position:absolute;left:0;right:0;bottom:0;height:64px;
  background:linear-gradient(180deg,rgba(255,255,255,0) 0%,rgba(0,0,0,.1) 100%)}
.pc-badge{
  position:absolute;top:var(--spacing-8);left:var(--spacing-8);
  padding:2px 6px;border-radius:var(--rounded-xs);
  background:var(--bg-darkgray-strong);color:var(--text-inverse);
  font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
}
.pcard-wish{position:absolute;right:var(--spacing-8);bottom:var(--spacing-8);
  padding:var(--spacing-4);display:flex;color:var(--icon-inverse);
  filter:drop-shadow(0 1px 2px rgba(23,28,36,.28));transition:transform .15s ease}
.pcard-wish:active{transform:scale(.88)}
.pcard-body{display:flex;flex-direction:column;gap:var(--spacing-8)}
.pcard-title{display:flex;flex-direction:column;gap:2px}
.pcard-brand{font-size:12px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.4;
  color:var(--text-tertiary);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
/* NDS ProductTitle-atomic 는 1줄/2줄 컴포넌트가 모두 있음 — 잘리지 않도록 2줄까지 허용.
   min-height 로 2줄 자리를 항상 예약해 같은 행에서 1줄/2줄 상품명이 섞여도
   가격 영역의 세로 위치가 흔들리지 않게 함 */
.pcard-name{font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-primary);min-height:calc(14px * 1.4 * 2);
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.pcard-price-area{display:flex;flex-direction:column;gap:var(--spacing-8)}
.price{display:flex;flex-wrap:wrap;align-items:center;gap:2px}
.price-cur{font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--text-tertiary)}
.price-sym{font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-secondary)}
.price-num{font-size:16px;font-weight:700;line-height:1.3;color:var(--text-primary)}

/* ---------- Components/Badge ---------- */
.badges{display:flex;flex-wrap:wrap;gap:var(--spacing-4);min-height:19px}
.badge{display:inline-flex;align-items:center;gap:2px;padding:2px 6px;
  border-radius:var(--rounded-xs);
  font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5}
.badge--positive{background:var(--bg-positive);color:var(--text-positive)}
.badge--positive .ico{color:var(--icon-positive)}
.badge--warning{background:var(--bg-warning);color:var(--text-warning)}

/* ---------- Fan's Pick (Artist Ranking) ---------- */
.sec--rank{display:flex;flex-direction:column;gap:var(--spacing-28)}
.podium{display:flex;align-items:flex-end;justify-content:center;gap:var(--spacing-16);
  padding:2px var(--gutter) 0}
.stand{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;
  gap:var(--spacing-12)}
/* ② 콘텐츠(아바타 · 순위 뱃지 · 이름 · 찜 수)는 시안대로 한 덩어리로 움직인다 —
   위에서 8px 내려오며 0.7 → 1 로 커지고 페이드인 */
.stand-top{display:flex;flex-direction:column;align-items:center;gap:var(--spacing-8);width:100%;
  opacity:0;transform:translateY(-8px) scale(.7);
  transition:opacity .3s var(--ease-out-quint) var(--d-content),
             transform .45s var(--ease-spring) var(--d-content)}
.podium.is-in .stand-top{opacity:1;transform:none}
.stand-avatar{position:relative;display:flex;flex-direction:column;align-items:center}
.stand-avatar .avatar{margin:0 0 -4px}
.crown{position:absolute;top:-15px;left:50%;font-size:20px;line-height:1;
  transform:translateX(-50%)}
.rank{padding:2px 6px;border-radius:var(--rounded-full);
  font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--text-inverse);min-width:31px;text-align:center}
.rank--first{background:var(--brand1-default);font-size:12px;padding:2px 8px;min-width:36px}
.rank--second{background:var(--brand1-subtle)}
.rank--third{background:var(--bg-darkgray-soft)}
.stand-meta{display:flex;flex-direction:column;align-items:center;gap:2px;width:100%}
.stand-name{width:100%;font-size:14px;font-weight:600;line-height:1.4;
  letter-spacing:var(--tracking-1);text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stand-count{display:flex;align-items:center;justify-content:center;gap:2px;
  font-size:12px;letter-spacing:var(--tracking-1);line-height:1.4;color:var(--text-tertiary);
  font-variant-numeric:tabular-nums}
.stand-count .ico{color:var(--icon-fill)}
.stand--first .stand-count{font-weight:600;color:var(--brand1-default)}
.stand--first .stand-count .ico{color:var(--brand1-default)}
/* ① 시상대: 3위 → 2위 → 1위 순으로 아래(--bar-from)에서 제자리로 올라오며 페이드인.
   최종 높이를 처음부터 점유하므로 애니메이션 중 아래 콘텐츠가 밀리지 않는다 */
.stand-block-wrap{width:100%;height:var(--h);display:flex;align-items:flex-end}
.stand-block{width:100%;height:100%;border-radius:var(--rounded-lg) var(--rounded-lg) 0 0;
  background:linear-gradient(180deg,var(--bg-gray) 0%,var(--bg-subtler) 100%);
  opacity:0;transform:translateY(var(--bar-from));
  transition:opacity .3s var(--ease-out-quint) var(--d-bar),
             transform .5s var(--ease-spring) var(--d-bar)}
.podium.is-in .stand-block{opacity:1;transform:none}
.stand--second{--h:70px}
.stand--first{--h:120px}
.stand--third{--h:50px}
.stand--first .stand-block{background:linear-gradient(180deg,var(--bg-primary) 0%,var(--blue-50) 100%)}
.stand--third .stand-block{border-radius:var(--rounded-md) var(--rounded-md) 0 0}
@media (prefers-reduced-motion:reduce){
  .stand-top,.stand-block{transition:none;opacity:1;transform:none}
}

.notice-box{margin:0 var(--gutter);padding:var(--spacing-16);border-radius:var(--rounded-md);
  background:var(--bg-gray);display:flex;flex-direction:column;gap:6px}
.notice-head{display:flex;align-items:center;gap:var(--spacing-4);
  font-size:13px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.4;color:var(--text-secondary)}
.notice-head .ico{color:var(--icon-secondary)}
.notice-body{font-size:12px;letter-spacing:var(--tracking-1);line-height:1.4;color:var(--text-tertiary)}
.tooltip-wrap{position:relative;display:inline-flex;align-items:center;margin-left:2px;color:var(--icon-tertiary)}
.tooltip-wrap .tooltip-bubble{position:absolute;bottom:calc(100% + 8px);left:50%;
  transform:translateX(-50%) translateY(4px);width:max-content;max-width:220px;
  padding:var(--spacing-8) var(--spacing-12);border-radius:var(--rounded-xs);
  background:var(--bg-inverse);color:var(--text-inverse);font-size:11px;font-weight:400;
  letter-spacing:var(--tracking-1);line-height:1.4;white-space:nowrap;
  opacity:0;visibility:hidden;pointer-events:none;z-index:5;
  transition:opacity .15s ease,transform .15s ease;box-shadow:0 4px 12px rgba(0,0,0,.18)}
.tooltip-wrap .tooltip-bubble::after{content:"";position:absolute;top:100%;left:50%;
  transform:translateX(-50%);border:5px solid transparent;border-top-color:var(--bg-inverse)}
.tooltip-wrap.is-open .tooltip-bubble{opacity:1;visibility:visible;transform:translateX(-50%) translateY(0);pointer-events:auto}
@media (hover:hover){
  .tooltip-wrap:hover .tooltip-bubble{opacity:1;visibility:visible;transform:translateX(-50%) translateY(0)}
}

/* ---------- 아티스트 찜하기 (Figma 7703:231973 Participation section) ---------- */
.sec--artistwish{display:flex;flex-direction:column;gap:var(--spacing-20)}
.awish-head{display:flex;align-items:flex-start;gap:var(--spacing-20);padding:0 var(--gutter)}
.awish-head-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.accent{color:var(--brand1-default)}
.awish-row{display:flex;gap:var(--spacing-12);padding-left:var(--gutter);
  overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}
.awish-row::-webkit-scrollbar{display:none}
.awish-card{flex:none;width:140px;display:flex;flex-direction:column;align-items:center;
  gap:var(--spacing-12);padding:var(--spacing-12) var(--spacing-12) var(--spacing-16);
  border-radius:var(--rounded-md);background:var(--bg-default);
  border:1px solid var(--gray-200);transition:background .15s ease,border-color .15s ease}
.awish-card.is-liked{background:var(--bg-primary);border-color:var(--brand1-default)}
.awish-rank{align-self:flex-start;padding:var(--spacing-2) 6px;border-radius:var(--rounded-full);
  background:var(--bg-gray);color:var(--text-secondary);
  font-size:10px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5}
.awish-card.is-liked .awish-rank{background:var(--bg-primary);color:var(--brand1-default)}
.awish-avatar{display:block;width:64px;height:64px;border-radius:var(--rounded-full);
  overflow:hidden;border:1px solid var(--border-thumbnail);background:var(--bg-primary)}
.awish-avatar img{width:100%;height:100%;object-fit:cover}
.awish-avatar-ph{display:flex;align-items:center;justify-content:center;width:100%;height:100%;
  color:var(--brand1-strong);font-size:18px;font-weight:600}
.awish-name{font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-primary);text-align:center;width:100%;overflow:hidden;
  text-overflow:ellipsis;white-space:nowrap}
.awish-count{font-size:11px;letter-spacing:var(--tracking-1);text-align:center;white-space:nowrap}
.awish-count-num{font-weight:600;color:var(--text-tertiary)}
.awish-card.is-liked .awish-count-num{color:var(--brand1-default)}
.awish-btn{width:100%;height:32px;display:flex;align-items:center;justify-content:center;
  gap:6px;border-radius:var(--rounded-xs);background:var(--bg-gray);color:var(--text-secondary);
  font-size:12px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  transition:background .15s ease,color .15s ease}
.awish-btn:active{transform:scale(.97)}
.awish-ico{display:none}
.awish-ico--off{display:block;color:var(--icon-secondary)}
.awish-card.is-liked .awish-btn{background:var(--brand1-default);color:var(--text-inverse)}
.awish-card.is-liked .awish-ico--off{display:none}
.awish-card.is-liked .awish-ico--on{display:block;color:var(--text-inverse)}
.awish-more{width:calc(100% - var(--gutter) * 2);margin:0 var(--gutter);height:44px;
  display:flex;align-items:center;justify-content:center;gap:6px;border-radius:var(--rounded-sm);
  background:var(--bg-gray);color:var(--text-secondary);
  font-size:14px;font-weight:600;letter-spacing:var(--tracking-1)}
.awish-more .ico{color:var(--icon-secondary)}
.awish-request{padding:0 var(--gutter);display:flex;align-items:center;justify-content:center;
  gap:var(--spacing-4);font-size:12px;letter-spacing:var(--tracking-1);color:var(--text-tertiary)}
.awish-request-link{color:var(--text-tertiary);text-decoration:underline}

/* ---------- New Arrival(Figma "New Products Section") — 그라디언트 배너 헤더 ---------- */
.sec--newarrival{display:flex;flex-direction:column;gap:var(--spacing-32)}
/* Figma 모바일(7744:244897)·데스크톱 모두 콘텐츠 폭에 꽉 채운 풀블리드 띠라서
   다른 섹션처럼 거터 인셋을 주지 않는다 — 대신 64px 라는 큰 내부 여백으로 텍스트를
   가운데로 모은다. 둥근 모서리는 데스크톱(7703:242059)에만 있어 모바일은 각진 채로 둔다 */
.newarrival-banner{padding:var(--spacing-20) 64px;text-align:center;
  background:linear-gradient(180deg,var(--green-100) 0%,#b3f2ff 100%)}
.newarrival-title{font-size:18px;font-weight:600;line-height:1.4;
  background:linear-gradient(91.8deg,#004452 22.7%,var(--green-500) 77.8%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.newarrival-sub{margin-top:2px;font-size:12px;letter-spacing:var(--tracking-1);
  line-height:1.4;color:var(--text-primary)}
/* 글자가 좌 → 우 순서(cascade_text 의 --d 지연)로 촤라락 훑으며, 동시에 아래에서
   위로도 떠오르듯 등장한다 — 대각선(좌·아래 → 제자리) 한 번의 transform 으로 두
   방향을 같이 준다. transform 은 inline 요소에도 적용되므로 inline-block 으로
   바꾸지 않는다 — 그래야 줄바꿈이 평범한 텍스트와 똑같이 단어 경계에서만 일어난다 */
.na-ch{display:inline;opacity:0;transform:translate(-10px,10px);
  transition:opacity .32s ease var(--d),transform .42s cubic-bezier(.22,1,.36,1) var(--d)}
.newarrival-banner.is-in .na-ch{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){ .na-ch{transition:none;opacity:1;transform:none} }

/* ---------- Inline banner (full-bleed) ---------- */
.inline-banner{padding:var(--spacing-24) 0}
.inline-banner .banner-frame{width:100%;height:77px;overflow:hidden;
  display:flex;align-items:center;justify-content:center;background:#000}
/* 기획전 인라인 배너도 좌우 너비에 꽉 맞춰 늘린다 (좌우 레터박스 없음) */
.inline-banner img{width:100%;height:100%;object-fit:cover}

/* ---------- Collection ---------- */
.sec--collection{padding:var(--spacing-24) 0 var(--spacing-40)}
.col-top{padding:0 var(--gutter);margin-bottom:var(--spacing-8)}
.col-title-lines{display:flex;flex-direction:column;gap:2px}
.col-title-pre{font-size:18px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.col-title-accent{font-size:18px;font-weight:600;line-height:1.4;color:var(--brand1-default)}
.col-panel{display:none}
.col-panel.is-active{display:block}
/* 기획전(컬렉션) 히어로 — Figma "Collection Banner" 템플릿(180px 이미지 + 195px
   텍스트 패널) 그대로. 이미지는 좌측 180px 폭에 꽉 채워 크롭하고, 우측 가장자리는
   컬렉션별 실측 그라디언트(.col-hero-fade)로 패널 바탕색(인라인 style 의 background,
   COLLECTIONS_* 의 hero_bg)에 자연스럽게 녹인다 */
.col-hero{position:relative;height:140px;overflow:hidden}
.col-hero-img{position:absolute;left:0;top:0;width:180px;height:140px}
.col-hero-img img{width:100%;height:100%;object-fit:cover;display:block}
.col-hero-fade{position:absolute;inset:0}
.col-hero-text{position:absolute;right:0;top:50%;transform:translateY(-50%);
  z-index:1;display:flex;flex-direction:column;align-items:flex-start;gap:6px;
  width:195px;box-sizing:border-box;padding:36px 6px}
.col-hero-badge{padding:1px var(--spacing-4);border-radius:var(--rounded-xxs);
  font-size:8px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;white-space:nowrap}
.col-hero-headline{font-size:16px;font-weight:700;line-height:1.3}
.col-body{padding-top:var(--spacing-16)}
.col-head{padding:0 var(--gutter);display:flex;flex-direction:column;gap:2px}
.col-title{font-size:16px;font-weight:700;line-height:1.3;color:var(--text-primary)}
.col-desc{font-size:11px;letter-spacing:var(--tracking-1);line-height:1.4;color:var(--text-tertiary)}

/* ---------- Footer (Figma 7703:123095) ---------- */
/* 2026-11 업데이트로 다크 배경 → 라이트(subtle gray) 배경으로 바뀌었다 — 로고·SNS
   아이콘 SVG 는 원래부터 고정 회색(#888e9c·#697180)이라 손댈 필요가 없었고,
   텍스트·구분선·SNS 칩 배경 토큰만 라이트 배경에 맞춰 다시 골랐다.
   바깥 px 12 + 내부 px 8 = 좌우 거터 20 (본문과 동일) */
.footer{background:var(--bg-subtle);
  margin-top:56px;                       /* 직전 섹션 여백 28 + 56 = 84 (기존의 3배) */
  display:flex;flex-direction:column;align-items:center}
.ft-divider{width:100%;height:1px;background:var(--gray-150)}
.ft-contents{width:100%;display:flex;flex-direction:column;gap:var(--spacing-16);
  padding:var(--spacing-32) var(--spacing-12) var(--spacing-8)}
.ft-top{display:flex;flex-direction:column;gap:var(--spacing-12)}
.ft-logo{padding-left:var(--spacing-8)}
.ft-logo svg{width:150px;height:40px}
.ft-menu{display:flex;flex-wrap:wrap;align-items:center;gap:var(--spacing-16)}
/* Label/3 — 13 / SemiBold 600 / text-secondary */
.ft-menu-item{padding:var(--spacing-8);font-size:13px;font-weight:600;line-height:1.4;
  letter-spacing:var(--tracking-1);color:var(--text-secondary)}
/* Action/2 — 14 / SemiBold 600 / text-primary (굵기가 아니라 크기·명도로 강조) */
.ft-menu-item--strong{font-size:14px;font-weight:600;line-height:1.5;color:var(--text-primary)}
.ft-info{display:flex;flex-direction:column;gap:var(--spacing-4);padding:0 var(--spacing-8)}
.ft-info-row{display:flex;flex-wrap:wrap;align-items:center;gap:var(--spacing-8)}
.ft-pair{display:flex;align-items:flex-start;gap:var(--spacing-8);
  font-size:13px;line-height:1.4;color:var(--text-secondary)}
/* 구분선을 항목 안쪽에 붙여 줄바꿈 시 줄머리에 남지 않도록 */
.ft-pair:not(:last-child)::after{content:'';flex:none;width:1px;height:8px;margin-top:5px;
  background:var(--gray-200)}
.ft-key{font-weight:600;letter-spacing:var(--tracking-1);flex:none}   /* Label/3 */
.ft-val{font-weight:400}                                              /* Body/4 */
/* Action/underline/3 — 12 / SemiBold 600 / underline */
.ft-link{padding:2px var(--spacing-4);font-size:12px;font-weight:600;line-height:1.5;
  letter-spacing:var(--tracking-1);color:var(--text-tertiary);text-decoration:underline}
.ft-sns{display:flex;gap:var(--spacing-8);padding:0 var(--spacing-8)}
.ft-sns-item{padding:var(--spacing-4);border-radius:var(--rounded-sm);
  background:var(--gray-300);display:flex;align-items:center;justify-content:center}
.ft-sns-item svg{width:24px;height:24px}
.ft-rights{display:flex;flex-direction:column;padding:0 var(--spacing-8)}
/* Caption/2 — 11 / Regular 400 / text-muted */
.ft-copy{padding:var(--spacing-12) 0;text-align:center;
  font-size:11px;font-weight:400;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-muted)}

/* ---------- 하단 고정 영역: CategoryTab(K-POP↔캐릭터) + BottomNavigation ----------
   Figma 5620:56659(pill, bottom:92px) / 5620:56660(nav, bottom:0) 실측 그대로 —
   둘을 한 컨테이너에 세로로 쌓고, 이 컨테이너 전체에 스크롤 숨김 트랜지션을
   걸어서 "바텀 내비게이션과 같이 붙어서 함께 움직이게" 한다 */
.bottom-fixed{
  position:fixed;left:50%;bottom:0;z-index:40;
  width:100%;max-width:var(--maxw);
  display:flex;flex-direction:column;align-items:center;
  pointer-events:none;
  transform:translateX(-50%) translateY(0);
  transition:transform .28s cubic-bezier(.4,0,.2,1);
  will-change:transform;
}
.bottom-fixed.is-hidden{transform:translateX(-50%) translateY(115%)}

/* ---------- CategoryTab (Figma 5612:55057) ---------- */
.genre-switch{pointer-events:auto;display:flex;align-items:center;gap:0;
  margin-bottom:var(--spacing-12);padding:2px;border-radius:var(--rounded-full);
  background:var(--bg-darkgray-strong);
  box-shadow:0 6px 12px rgba(23,28,36,.12),0 4px 8px rgba(23,28,36,.08),0 0 4px rgba(23,28,36,.08)}
.gs-tab{display:flex;align-items:center;justify-content:center;white-space:nowrap;
  padding:6px var(--spacing-8);border-radius:var(--rounded-full);
  font-size:11px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--text-muted)}
.gs-tab.is-active{background:var(--alpha-white24);color:var(--text-inverse)}

/* ---------- BottomNavigation ---------- */
.bottomnav{
  pointer-events:auto;width:100%;
  background:var(--alpha-white80);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
  border-top:1px solid var(--gray-200);
  padding-bottom:env(safe-area-inset-bottom);
}
.bn-items{display:flex;align-items:center;justify-content:center;padding:0 var(--gutter)}
.bn-item{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;gap:2px;
  padding:var(--spacing-8) var(--spacing-12);color:var(--icon-muted)}
.bn-item span{font-size:11px;font-weight:600;letter-spacing:var(--tracking-1);line-height:1.5;
  color:var(--text-tertiary)}
.bn-item.is-active{color:var(--icon-primary)}
.bn-item.is-active span{color:var(--text-primary)}
@media (prefers-reduced-motion:reduce){ .bottomnav{transition:none} }

/* ---------- 어드민 배너 등록 시트 ---------- */
.scrim{position:fixed;inset:0;z-index:50;background:var(--bg-dim);
  opacity:0;transition:opacity .26s ease}
.scrim.is-open{opacity:1}
.sheet{
  position:fixed;left:50%;bottom:0;z-index:51;width:100%;max-width:var(--maxw);
  transform:translateX(-50%) translateY(100%);
  transition:transform .32s cubic-bezier(.32,.72,0,1);
  background:var(--bg-default);border-radius:var(--rounded-lg) var(--rounded-lg) 0 0;
  max-height:92vh;display:flex;flex-direction:column;overflow:hidden;
  box-shadow:0 -8px 32px rgba(23,28,36,.18);
}
.sheet.is-open{transform:translateX(-50%) translateY(0)}
.sheet-grip{width:36px;height:4px;border-radius:var(--rounded-full);
  background:var(--bg-gray-strong,var(--gray-300));margin:var(--spacing-8) auto 0}
.sheet-head{display:flex;align-items:flex-start;gap:var(--spacing-12);
  padding:var(--spacing-12) var(--gutter) var(--spacing-16)}
.sheet-head-text{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.sheet-title{font-size:18px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.sheet-desc{font-size:12px;font-weight:400;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary)}
.sheet-close{flex:none;padding:var(--spacing-8);margin:-8px -8px 0 0;color:var(--icon-secondary)}
.sheet-body{flex:1;min-height:0;overflow-y:auto;padding:0 var(--gutter) var(--spacing-16);
  display:flex;flex-direction:column;gap:var(--spacing-20)}
.field{display:flex;flex-direction:column;gap:var(--spacing-8)}
.field-label{display:flex;align-items:center;gap:var(--spacing-4);
  font-size:13px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-secondary)}
.field-req{padding:1px var(--spacing-4);border-radius:var(--rounded-xxs);
  background:var(--bg-negative);color:var(--text-negative);
  font-size:10px;font-weight:600;line-height:1.5}
.field-hint{font-size:11px;font-weight:400;color:var(--text-muted)}
.field-count{margin-left:auto;font-size:11px;font-weight:400;font-variant-numeric:tabular-nums;
  color:var(--text-muted)}
.field-count.is-near{color:var(--text-warning)}
.field-count.is-full{color:var(--text-negative)}
.bn-preview{position:relative;width:100%;aspect-ratio:375/320;overflow:hidden;
  border-radius:var(--rounded-sm);background:var(--bg-muted)}
/* 실제 배너와 동일한 .mb-bg--* img 규칙(세로 높이 기준 fill)을 그대로 물려받는다 --
   미리보기만 다른 cover 규칙을 두면 실제 적용 결과와 달라 보이는 문제가 있었음 */
.bn-preview .mb-bottom{bottom:20px}
/* 등록 시트의 미리보기는 실제 배너와 달리 정적 목업이라 텍스트+페이지네이션을
   한 줄(flex)로 같이 둔다 -- 실제 배너 쪽의 "고정 오버레이" 분리와는 무관 */
.mb-bottom--preview{align-items:flex-end;gap:var(--spacing-24)}
.mb-pagination-inline{display:flex;align-items:center;justify-content:center;gap:var(--spacing-4);
  padding:2px;font-size:11px;letter-spacing:var(--tracking-1);line-height:1.4;
  font-variant-numeric:tabular-nums;flex:none}
.upload{display:flex;align-items:center;gap:var(--spacing-12);padding:var(--spacing-12);
  border:1px dashed var(--border-default);border-radius:var(--rounded-sm);
  background:var(--bg-subtler);cursor:pointer}
.upload-thumb{flex:none;width:56px;height:48px;border-radius:var(--rounded-xs);
  overflow:hidden;background:var(--bg-gray)}
.upload-thumb img{width:100%;height:100%;object-fit:cover}
.upload-text{display:flex;flex-direction:column;gap:2px;min-width:0}
.upload-title{font-size:13px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.upload-hint{font-size:11px;font-weight:400;line-height:1.4;color:var(--text-muted)}
/* 업로드 이미지 사이즈 자동 체크 결과 */
.upload-check{display:flex;align-items:center;gap:6px;padding:6px var(--spacing-4) 0;
  font-size:12px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1)}
.upload-check .ico{flex:none}
.upload-check--ok{color:var(--text-positive)}
.upload-check--ok .ico{color:var(--icon-positive)}
.upload-check--warn{color:var(--text-warning)}
.upload-check--warn .ico{color:var(--icon-warning,var(--yellow-500))}
.upload-check-dim{font-weight:400;color:var(--text-muted)}
/* 업로드한 이미지는 배경색 없이 배너 전체를 꽉 채운다 -- 세로 높이 기준으로 커버,
   원본 비율은 유지한 채 넘치는 부분만 크롭 */
.mb-bg--custom img{width:100%;height:100%;object-fit:cover}
.input{width:100%;min-height:var(--componentSize-md-height);
  padding:var(--spacing-12);border:1px solid var(--border-default);
  border-radius:var(--rounded-sm);background:var(--bg-default);
  font-family:inherit;font-size:14px;font-weight:400;line-height:1.4;color:var(--text-primary)}
.input::placeholder{color:var(--text-disabled)}
.input:focus{outline:none;border-color:var(--brand1-default);
  box-shadow:0 0 0 3px var(--brand1-soft)}
.input--area{resize:none;line-height:1.5}
.auto-note{padding:var(--spacing-12);border-radius:var(--rounded-md);background:var(--bg-gray);
  display:flex;flex-direction:column;gap:6px}
.auto-note-title{display:flex;align-items:center;gap:var(--spacing-4);
  font-size:13px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-secondary)}
.auto-note-title .ico{color:var(--icon-secondary)}
.auto-note-list{list-style:none;display:flex;flex-direction:column;gap:2px}
.auto-note-list li{position:relative;padding-left:10px;
  font-size:12px;font-weight:400;line-height:1.5;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary)}
.auto-note-list li::before{content:'';position:absolute;left:2px;top:8px;
  width:3px;height:3px;border-radius:var(--rounded-full);background:var(--text-disabled)}
.sheet-foot{display:flex;gap:var(--spacing-8);padding:var(--spacing-12) var(--gutter);
  padding-bottom:calc(var(--spacing-12) + env(safe-area-inset-bottom));
  border-top:1px solid var(--gray-200);background:var(--bg-default)}
.btn{flex:1;height:var(--componentSize-md-height);border-radius:var(--rounded-sm);
  font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1)}
.btn--ghost{background:var(--bg-gray);color:var(--text-secondary)}
.btn--solid{background:var(--brand1-default);color:var(--text-inverse)}
.btn--solid:active{background:var(--brand1-strong)}
.btn--solid:disabled{background:var(--bg-disabled,var(--gray-300));color:var(--text-disabled);
  pointer-events:none}
/* 적용 확인 토스트 */
.bn-toast{position:fixed;left:50%;bottom:28px;z-index:52;transform:translateX(-50%) translateY(8px);
  padding:10px 16px;border-radius:var(--rounded-full);background:var(--bg-darkgray-strong);
  color:var(--text-inverse);font-size:13px;font-weight:600;letter-spacing:var(--tracking-1);
  display:flex;align-items:center;gap:6px;opacity:0;pointer-events:none;
  transition:opacity .22s ease,transform .22s ease;box-shadow:0 8px 24px rgba(23,28,36,.28)}
.bn-toast.is-open{opacity:1;transform:translateX(-50%) translateY(0)}
.bn-toast .ico{color:var(--icon-positive)}
.mb-slide{cursor:pointer}
@media (prefers-reduced-motion:reduce){ .sheet,.scrim{transition:none} }

@media (max-width:374px){
  :root{--gutter:16px}
  .pcard{flex-basis:132px} .pcard-img{width:132px;height:132px}
}

/* =========================================================================
   Desktop 반응형 — Figma Desktop_Default_KR (5461:140412), 1440 기준
   Main Body 실측: 120 거터 | 232 사이드바 | 64 | 520 본문 | 64 | 320 장바구니 | 120 거터
   → 안쪽 폭 1200 을 max-width 로 잡고 가운데 정렬하면 1440 에서 거터가 정확히 120 이 된다.
   ========================================================================= */

/* ---- 헤더의 데스크톱 전용 조각 (기본은 숨김) ---- */
.head-search{display:none}
.head-cta{display:none}
.touch--desktop{display:none}
.hdr-genre{display:none}

@media (min-width:1200px){
  /* 페이지 배경은 시안의 #fcfdff. 모바일에서 쓰던 "휴대폰 카드" 그림자는 걷어낸다 */
  body{background:var(--gray-50);display:block}
  .app{max-width:none;width:100%;box-shadow:none;padding-bottom:0;overflow-x:visible}

  /* ---- 헤더: 풀블리드, 안쪽만 1200 ---- */
  .header{height:80px;padding:0;border-bottom:1px solid var(--gray-200)}
  .header-inner{flex:none;width:min(1200px,calc(100% - 48px));margin-inline:auto;
    gap:var(--spacing-24)}
  .logo{margin-right:0}
  .xm-snow{--h:80px}
  /* Figma TopNavigation(7629:212143) — 로고 옆 K-POP/캐릭터 텍스트 탭 */
  .hdr-genre{display:flex;align-items:center;gap:var(--spacing-8)}
  .hdr-genre-tab{font-size:16px;font-weight:600;line-height:1.5;color:var(--text-muted);
    white-space:nowrap}
  .hdr-genre-tab.is-active{color:var(--brand1-default)}
  .hdr-genre-div{width:1px;height:12px;background:var(--border-default)}
  .head-search{flex:1;max-width:420px;display:flex;align-items:center;gap:var(--spacing-8);
    height:40px;padding:0 var(--spacing-16);border-radius:var(--rounded-sm);
    background:var(--bg-gray);color:var(--text-muted);
    font-size:14px;line-height:1.4}
  .head-search .ico{color:var(--icon-muted)}
  .head-actions{gap:var(--spacing-12)}
  .touch--mobile{display:none}
  .touch--desktop{display:flex}
  .head-cta{display:inline-flex;align-items:center;justify-content:center;
    height:var(--componentSize-sm-height);padding:0 var(--spacing-12);
    border-radius:var(--rounded-xs);background:var(--brand1-default);color:var(--text-inverse);
    font-size:12px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1);
    white-space:nowrap}
  .head-cta:hover{background:var(--brand1-strong)}

  /* 사이드바가 내비게이션을 대신하므로 카테고리 탭바와 하단 탭바(+ 그 위 장르
     스위치 pill)는 감춘다 */
  .tabbar--category{display:none}
  .bottom-fixed{display:none}
  .to-top{right:48px;bottom:40px}
  .lang-menu{width:216px}

  /* ---- Main Body 3단 그리드 ---- */
  .app-body{
    display:grid;
    grid-template-columns:232px minmax(0,520px) 320px;
    column-gap:64px;justify-content:center;align-items:start;
    width:min(1200px,calc(100% - 48px));margin-inline:auto;
    padding:var(--spacing-24) 0 0;
  }

  /* ---- 좌측 사이드바 (스크롤에 따라붙는다) ---- */
  .sidenav{display:flex;flex-direction:column;position:sticky;top:104px}
  .sn-group{padding:0;gap:2px}
  .sn-item{padding:var(--spacing-16) var(--spacing-12)}

  /* ---- 본문 컬럼 520 ---- */
  /* Figma 는 데스크톱(520 폭)에서도 섹션 내부 좌우 여백을 모바일과 같은 20px 로
     유지한다 (Banner Area·ProductCard 등 전부 폭에 관계없이 px-20 고정) — 그래서
     --gutter 를 0으로 지우지 않고 기본값(20px)을 그대로 물려받는다 */
  .app-main{min-width:0}
  /* Figma 데스크톱 시안: 메인 배너/라이브 MD 배너만 라운드, 기획전(Collection)
     히어로와 인라인 배너는 모바일과 동일하게 각진 채로 유지한다 (5461:140412 실측) */
  .mainbanner{border-radius:var(--rounded-md);overflow:hidden}
  .sec--showcase .sb-banner{border-radius:var(--rounded-md) var(--rounded-md) 0 0}
  /* New Arrival 그라디언트 배너도 데스크톱(7703:242059)에서만 둥글다 */
  .newarrival-banner{border-radius:var(--rounded-sm)}
  .footer{margin-top:56px}

  /* 배너: 시안 520x280. 모바일 이미지를 가로로 늘려 채우고 위쪽 기준으로 정렬한다 */
  .mainbanner{height:280px}
  .mb-slide{height:280px}
  .mb-bottom{bottom:24px;width:calc(100% - 40px)}

  /* ---- 우측 장바구니 패널 ---- */
  .cartpanel{display:block;position:sticky;top:104px}
}

/* ---------- 장바구니 패널 (Figma 5477:75370 cart-sidebar-sticky) ---------- */
.cart-sticky{display:flex;flex-direction:column;align-items:center;gap:var(--spacing-20);
  padding:var(--spacing-24);border:1px solid var(--gray-200);border-radius:var(--rounded-lg);
  background:var(--bg-default);box-shadow:0 12px 40px rgba(0,0,0,.03);overflow:hidden}
.cart-head{display:flex;align-items:center;justify-content:space-between;width:100%}
.cart-title-row{display:flex;align-items:center;gap:var(--spacing-8)}
.cart-title{font-size:18px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.cart-count{padding:var(--spacing-2) 6px;border-radius:var(--rounded-xs);
  background:var(--bg-primary);color:var(--brand1-default);
  font-size:12px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.cart-all{display:flex;align-items:center;gap:6px;
  font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary);cursor:pointer}
.cart-check{width:16px;height:16px;border:1px solid var(--gray-300);
  border-radius:var(--rounded-xxs);background:var(--bg-default)}
.cart-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;
  gap:var(--spacing-24);width:100%;padding:var(--spacing-24) var(--spacing-32)}
.cart-empty-icon{display:flex;align-items:center;justify-content:center;
  padding:var(--spacing-12);border-radius:32px;background:var(--bg-subtle);color:var(--icon-fill)}
.cart-empty-text{display:flex;flex-direction:column;align-items:center;gap:var(--spacing-4);
  width:100%;text-align:center}
.cart-empty-title{font-size:16px;font-weight:600;line-height:1.4;color:var(--text-primary)}
.cart-empty-desc{font-size:14px;font-weight:400;line-height:1.4;color:var(--text-tertiary)}
.cart-empty-btn{display:flex;align-items:center;justify-content:center;
  height:var(--componentSize-sm-height);padding:0 var(--spacing-12);
  border-radius:var(--rounded-xs);background:var(--bg-gray);color:var(--text-secondary);
  font-size:12px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.cart-divider{width:100%;height:1px;background:var(--gray-200)}
.cart-summary{display:flex;flex-direction:column;gap:var(--spacing-20);width:100%}
.cart-rows{display:flex;flex-direction:column;gap:var(--spacing-4)}
.cart-row{display:flex;align-items:center;justify-content:space-between;width:100%}
.cart-key{font-size:14px;font-weight:600;line-height:1.4;letter-spacing:var(--tracking-1);
  color:var(--text-tertiary)}
.cart-amount{display:flex;align-items:center;gap:var(--spacing-2);
  font-size:16px;font-weight:600;line-height:1.5;color:var(--text-secondary)}
.cart-row--total .cart-key{font-size:16px;line-height:1.5;color:var(--text-secondary)}
.cart-price{display:flex;align-items:center;gap:var(--spacing-2)}
.cart-price .price-cur{font-size:12px;line-height:1.4}
.cart-price .price-sym{font-size:18px;line-height:1.4}
.cart-price .price-num{font-size:20px;font-weight:700;line-height:1.3}
.cart-actions{display:flex;flex-direction:column;align-items:center;gap:var(--spacing-8);width:100%}
.cart-btn{display:flex;align-items:center;justify-content:center;gap:6px;
  width:100%;height:44px;padding:var(--spacing-12) var(--spacing-16);
  border-radius:var(--rounded-sm);
  font-size:14px;font-weight:600;line-height:1.5;letter-spacing:var(--tracking-1)}
.cart-btn--main{background:var(--gray-200);color:var(--text-disabled);cursor:not-allowed}
.cart-btn--sub{color:var(--text-primary)}
.cart-btn--sub .ico{color:var(--icon-primary)}
"""

# ---------------------------------------------------------------- JS
JS = """
// ----- 가로 스크롤 영역 초기화 -----
// 브라우저가 새로고침 시 중첩 스크롤 컨테이너 위치를 복원하면서
// 첫 카드의 좌측 거터(20px)가 어긋나 보이는 것을 방지
(function(){
  function resetRows(){
    document.querySelectorAll('.prow,.qm-list,.tabs').forEach(function(r){ r.scrollLeft=0; });
  }
  resetRows();
  window.addEventListener('load',resetRows);
})();

// ----- Main banner: Figma 모션 타임라인 그대로 자동 슬라이드 + 스와이프 -----
// Figma 5612:54824 의 16.4s 루프(4장)를 1장 단위로 풀면 4100ms:
//   0 ─ 3300ms 정지 → 3300ms 텍스트/페이지네이션 페이드아웃(200ms, ease-out)
//   → 3500ms 이동(600ms, cubic-bezier(.33,0,.1,1))
//   → 4100ms 새 슬라이드 텍스트 페이드인(300ms, ease-out)
// 이동 구간에는 어느 슬라이드의 텍스트도 보이지 않는 것이 시안의 의도다.
// 되감기 없이 같은 방향으로 계속 흐르도록 앞뒤에 클론 슬라이드를 두고,
// 클론에 도착하면 전환 없이 원본 위치로 옮겨 놓는다.
//
// K-POP↔캐릭터 장르 스위치로 홈 콘텐츠 전체가 갈아 끼워지면서 메인 배너도
// 장르마다 하나씩(총 2개) 존재한다 — initMainBanner() 로 인스턴스마다 독립된
// 컨트롤러를 만들고, window.NoveraBanner 는 그중 "지금 보이는" 장르의 컨트롤러를
// 가리키도록 장르 전환 시 다시 이어준다(아래 "장르 스위치" 블록 참고).
window.NoveraBanners = {};
function initMainBanner(track, box){
  var real=[].slice.call(track.children);
  var n=real.length;
  if(n<2) return null;

  var HOLD=3500, FADE_OUT=200, SLIDE=600;

  var head=real[n-1].cloneNode(true);   // 맨 앞에 마지막 슬라이드 클론
  var tail=real[0].cloneNode(true);     // 맨 뒤에 첫 슬라이드 클론
  head.setAttribute('aria-hidden','true');
  tail.setAttribute('aria-hidden','true');
  track.insertBefore(head, real[0]);
  track.appendChild(tail);

  var idx=1, moving=false, isPaused=false;
  var guard=null, tHold=null, tFade=null;

  function place(k, animate){
    track.style.transition = animate ? '' : 'none';   // '' → CSS 의 600ms 커브
    track.style.transform = 'translateX(-'+(k*100)+'%)';
    if(!animate) void track.offsetWidth;   // reflow 를 강제해 다음 전환이 살아나게
  }
  function sync(){
    track.dataset.active = String(((idx-1)%n+n)%n);
  }
  function clearTimers(){
    [guard,tHold,tFade].forEach(function(t){ if(t) clearTimeout(t); });
    guard=tHold=tFade=null;
  }
  function schedule(){
    clearTimers();
    if(isPaused) return;
    tFade=setTimeout(function(){ track.classList.add('is-fading'); }, HOLD-FADE_OUT);
    tHold=setTimeout(function(){ go(1); }, HOLD);
  }
  function settle(){
    if(!moving) return;                              // transitionend + guard 중복 방지
    moving=false;
    if(idx===n+1){ idx=1; place(idx,false); }        // 마지막 클론 → 첫 원본
    else if(idx===0){ idx=n; place(idx,false); }     // 첫 클론 → 마지막 원본
    sync();
    track.classList.remove('is-fading');             // 새 슬라이드 텍스트가 300ms 동안 떠오른다
    schedule();
  }
  function go(d){
    if(moving) return;
    clearTimers();
    moving=true;
    track.classList.add('is-fading');                // 이동 중에는 텍스트를 감춘다
    idx+=d; place(idx,true);
    guard=setTimeout(settle, SLIDE+120);             // transitionend 미발생 대비
  }
  track.addEventListener('transitionend',function(e){
    if(e.target===track && e.propertyName==='transform') settle();
  });

  // 시트가 열려 있는 등 명시적으로 일시정지된 상태에서는 절대 자동재생을 되살리지 않는다
  function play(){ if(isPaused) return; schedule(); }
  function stop(){ clearTimers(); }

  var x0=null,dx=0,swiped=false;
  box.addEventListener('touchstart',function(e){ x0=e.touches[0].clientX; dx=0; swiped=false; stop(); },{passive:true});
  box.addEventListener('touchmove',function(e){ if(x0!==null){ dx=e.touches[0].clientX-x0; if(Math.abs(dx)>10) swiped=true; } },{passive:true});
  box.addEventListener('touchend',function(){
    if(Math.abs(dx)>40){ go(dx<0?1:-1); } else { play(); }
    x0=null;
  });
  // hover 로는 멈추지 않는다 -- 486px 고정폭 프로토타입이라 데스크탑에서 커서가
  // 배너 위에 얹혀 있는 시간이 길고, 그동안 배너가 완전히 멈춰 고장난 것처럼 보였다
  document.addEventListener('visibilitychange',function(){ document.hidden?stop():play(); });

  place(idx,false); sync();

  // 스와이프로 끝난 제스처는 클릭으로 취급하지 않는다. isPaused 로 시작해 두면
  // (숨겨진 장르의 배너) visibilitychange 로도 자동재생이 살아나지 않는다 —
  // 장르 스위치가 명시적으로 resume() 을 호출해야 돈다.
  isPaused = true;
  return {
    active:function(){ return parseInt(track.dataset.active,10)||0; },
    swiped:function(){ return swiped; },
    pause:function(){ isPaused=true; stop(); },
    resume:function(){ isPaused=false; track.classList.remove('is-fading'); play(); },
    slidesFor:function(k){ return track.querySelectorAll('.mb-slide[data-slide="'+k+'"]'); }
  };
}
(function(){
  document.querySelectorAll('.home-genre').forEach(function(genreEl){
    var track=genreEl.querySelector('.mb-track');
    var box=genreEl.querySelector('.mainbanner');
    if(!track||!box) return;
    var ctrl=initMainBanner(track, box);
    if(ctrl) window.NoveraBanners[genreEl.getAttribute('data-genre')]=ctrl;
  });
  var active=document.querySelector('.home-genre:not([hidden])');
  var activeKey=active?active.getAttribute('data-genre'):'kpop';
  window.NoveraBanner=window.NoveraBanners[activeKey];
  if(window.NoveraBanner) window.NoveraBanner.resume();
})();

// ----- Meet Your Artist Event: 상품 일시(event_at)와 동기화된 카운트다운 -----
// data.json 의 event_at 을 전부 넘겨받아, 볼 때마다 그중 "가장 가까운 미래" 를
// 골라 남은 시간을 센다. 남은 이벤트가 없으면 00 에서 멈추고 종료 상태가 된다.
// 다음 아티스트 칩의 "오늘 오후 8:00" 같은 문구도 같은 시각에서 만들어진다.
(function(){
  var box=document.getElementById('eventCountdown');
  var next=document.getElementById('nextArtists');
  if(!box && !next) return;

  function parseList(el,attr){
    try{
      return (JSON.parse(el.getAttribute(attr)||'[]')||[])
        .map(function(s){ return Date.parse(s); })
        .filter(function(t){ return !isNaN(t); })
        .sort(function(a,b){ return a-b; });
    }catch(e){ return []; }
  }

  var stamps = box ? parseList(box,'data-deadlines') : [];
  var label  = document.getElementById('cdLabelText');
  var cells={};
  if(box) box.querySelectorAll('.cd-num').forEach(function(el){
    cells[el.getAttribute('data-cd')]=el;
  });
  function set(k,v){ if(cells[k]) cells[k].textContent=(v<10?'0':'')+v; }

  // "오늘 오후 8:00" / "내일 오후 8:00" / "9.30 오후 8:00" — 보는 사람의 로컬 시각 기준
  function whenText(ts){
    var d=new Date(ts), now=new Date();
    var a=new Date(now.getFullYear(),now.getMonth(),now.getDate());
    var b=new Date(d.getFullYear(),d.getMonth(),d.getDate());
    var days=Math.round((b-a)/86400000);
    var h=d.getHours();
    var t=(h<12?'오전':'오후')+' '+(h%12||12)+':'+('0'+d.getMinutes()).slice(-2);
    if(days===0) return '오늘 '+t;
    if(days===1) return '내일 '+t;
    return (d.getMonth()+1)+'.'+d.getDate()+' '+t;
  }

  if(next){
    next.querySelectorAll('.na-item').forEach(function(el){
      var ts=Date.parse(el.getAttribute('data-at'));
      var out=el.querySelector('.na-time');
      if(out) out.textContent = isNaN(ts) ? '' : whenText(ts);
    });
  }

  function paint(){
    if(!box) return;
    var now=Date.now(), target=null;
    for(var i=0;i<stamps.length;i++){ if(stamps[i]>now){ target=stamps[i]; break; } }
    if(target===null){
      box.classList.add('is-ended');
      if(label) label.textContent='예정된 이벤트가 없어요';
      set('d',0); set('h',0); set('m',0); set('s',0);
      return;
    }
    box.classList.remove('is-ended');
    if(label) label.textContent='구매 종료까지';
    var left=Math.max(0, Math.floor((target-now)/1000));
    set('d', Math.floor(left/86400));
    set('h', Math.floor(left%86400/3600));
    set('m', Math.floor(left%3600/60));
    set('s', left%60);
  }

  paint();
  setInterval(paint, 1000);
})();

// ----- 하단 고정 영역(장르 스위치 + BottomNavigation): 스크롤 다운 → 내려가며
// 사라짐 / 스크롤 업 → 다시 나타남. 장르 스위치가 바텀 내비게이션과 한 컨테이너에
// 있어(#bottomFixed) 항상 같이 움직인다 -----
(function(){
  var nav=document.getElementById('bottomFixed');
  if(!nav) return;
  var last=window.scrollY, acc=0, ticking=false;
  var THRESHOLD=10;   // 미세한 흔들림 무시
  var TOP_SAFE=80;    // 최상단 근처에서는 항상 노출
  function update(){
    var y=Math.max(0, window.scrollY);
    var d=y-last;
    if(d===0){ ticking=false; return; }
    acc = ((d>0) === (acc>0)) ? acc+d : d;   // 방향이 바뀌면 누적값 리셋
    var atBottom = y + window.innerHeight >= document.body.scrollHeight - 4;
    if(y<=TOP_SAFE || atBottom)      nav.classList.remove('is-hidden');
    else if(acc >  THRESHOLD)        nav.classList.add('is-hidden');
    else if(acc < -THRESHOLD)        nav.classList.remove('is-hidden');
    last=y; ticking=false;
  }
  window.addEventListener('scroll',function(){
    if(!ticking){ ticking=true; requestAnimationFrame(update); }
  },{passive:true});
})();

// ----- 메인 배너 클릭 → 어드민 배너 등록 시트 -----
// 배경 이미지 + 라벨/타이틀만 입력하면 딤·타이포·페이지네이션은 자동 합성된다.
(function(){
  var sheet=document.getElementById('bnSheet'), scrim=document.getElementById('bnScrim');
  if(!sheet||!scrim) return;
  var elFile=document.getElementById('bnFile'), elThumb=document.getElementById('bnThumb'),
      elCheck=document.getElementById('bnCheck'),
      elLabel=document.getElementById('bnLabel'), elTitle=document.getElementById('bnTitle'),
      elLink=document.getElementById('bnLink'),
      elLabelCount=document.getElementById('bnLabelCount'), elTitleCount=document.getElementById('bnTitleCount'),
      pvImg=document.getElementById('bnPvImg'), pvLabel=document.getElementById('bnPvLabel'),
      pvTitle=document.getElementById('bnPvTitle'), pvPage=document.getElementById('bnPvPage'),
      preview=document.getElementById('bnPreview'),
      toast=document.getElementById('bnToast'), toastMsg=document.getElementById('bnToastMsg');
  var target=0, uploaded=null, lastFocus=null, toastTimer=null;

  // Foundation/Icon — CircleCheckFill / CircleInfoFill (14px)
  var ICON_OK='<svg class="ico" width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path fill="currentColor" d="M12 2C17.52 2 22 6.48 22 12C22 17.52 17.52 22 12 22C6.48 22 2 17.52 2 12C2 6.48 6.48 2 12 2ZM16.53 8.86C16.24 8.56 15.76 8.56 15.47 8.86L10.66 13.65L8.53 11.52C8.24 11.23 7.76 11.23 7.47 11.52C7.18 11.81 7.18 12.29 7.47 12.58L10.13 15.24C10.43 15.54 10.9 15.54 11.19 15.24L16.53 9.92C16.82 9.63 16.82 9.15 16.53 8.86Z"/></svg>';
  var ICON_WARN='<svg class="ico" width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path fill="currentColor" d="M12 2C17.52 2 22 6.48 22 12C22 17.52 17.52 22 12 22C6.48 22 2 17.52 2 12C2 6.48 6.48 2 12 2ZM12 10.25C11.59 10.25 11.25 10.59 11.25 11V16C11.25 16.41 11.59 16.75 12 16.75C12.42 16.75 12.75 16.41 12.75 16V11C12.75 10.59 12.42 10.25 12 10.25ZM12 7.25C11.58 7.25 11.25 7.59 11.25 8C11.25 8.41 11.58 8.75 12 8.75H12C12.42 8.75 12.75 8.41 12.75 8C12.75 7.59 12.42 7.25 12 7.25H12Z"/></svg>';

  var REC_W=750, REC_H=640, REC_RATIO=REC_W/REC_H;   // Main Banner @2x 권장 사이즈

  function esc(t){ var d=document.createElement('div'); d.textContent=t; return d.innerHTML; }
  var NL=String.fromCharCode(10), BR=new RegExp('<br\\s*/?>','gi');
  function titleHtml(v){ return esc(v).split(NL).slice(0,2).join('<br>'); }
  // 배너의 innerHTML("ZO&amp;FRIENDS<br>...")을 그대로 읽으면 엔티티가 풀리지 않은 채
  // textarea 값에 들어가 "ZO&amp;FRIENDS" 처럼 깨져 보인다. 임시 노드에 파싱시켜
  // textContent 로 꺼내면 엔티티 디코딩과 태그 제거가 한 번에 된다.
  function htmlToText(html){
    var d=document.createElement('div');
    d.innerHTML=html.replace(BR,NL);
    return (d.textContent||'');
  }

  function paint(){
    pvLabel.textContent = elLabel.value;
    pvTitle.innerHTML = titleHtml(elTitle.value);
    pvPage.textContent = String(target+1).padStart(2,'0');
  }

  function formatBytes(n){
    if(n<1024) return n+'B';
    if(n<1024*1024) return Math.round(n/1024)+'KB';
    return (n/1024/1024).toFixed(1)+'MB';
  }

  // 업로드된 이미지의 실제 해상도·비율·용량을 읽어 배너 권장 규격과 비교
  function checkImage(file){
    var url=URL.createObjectURL(file);
    var img=new Image();
    img.onload=function(){
      var w=img.naturalWidth, h=img.naturalHeight;
      var sizeTxt=w+'×'+h+'px · '+formatBytes(file.size);
      var lowRes=(w<REC_W||h<REC_H);
      var offRatio=Math.abs((w/h)-REC_RATIO)/REC_RATIO>0.12;
      var icon,label,cls;
      if(lowRes){
        cls='upload-check upload-check--warn';
        icon=ICON_WARN; label='해상도가 낮아요 · 권장 '+REC_W+'×'+REC_H+'px 이상';
      }else if(offRatio){
        cls='upload-check upload-check--warn';
        icon=ICON_WARN; label='비율이 달라요 · 배너를 꽉 채우며 넘치는 부분이 크롭돼요';
      }else{
        cls='upload-check upload-check--ok';
        icon=ICON_OK; label='적합한 이미지예요';
      }
      elCheck.className=cls;
      elCheck.innerHTML=icon+'<span>'+label+' · <span class="upload-check-dim">'+sizeTxt+'</span></span>';
      elCheck.hidden=false;
      URL.revokeObjectURL(url);
    };
    img.src=url;
  }

  function updateCount(el,counter,max){
    var n=el.value.length;
    counter.textContent=n+'/'+max;
    counter.classList.toggle('is-near', n>=Math.round(max*0.85)&&n<max);
    counter.classList.toggle('is-full', n>=max);
  }

  function showToast(msg){
    toastMsg.textContent=msg;
    toast.classList.add('is-open');
    clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){ toast.classList.remove('is-open'); },1800);
  }

  function open(k){
    target=k;
    var src=window.NoveraBanner.slidesFor(k)[0];
    if(!src) return;
    // 현재 배너 값으로 폼 프리필
    var bg=src.querySelector('.mb-bg');
    var img=bg.querySelector('img');
    elLabel.value=(src.querySelector('.mb-label').textContent||'').trim();
    elTitle.value=htmlToText(src.querySelector('.mb-title').innerHTML||'').trim();
    elLink.value=src.getAttribute('data-href')||'';
    uploaded=null;
    elCheck.hidden=true;
    updateCount(elLabel, elLabelCount, 24);
    updateCount(elTitle, elTitleCount, 60);
    var pvBg=preview.querySelector('.mb-bg');
    pvBg.className='mb-bg '+[].filter.call(bg.classList,function(c){return c!=='mb-bg'}).join(' ');
    pvBg.style.cssText=bg.style.cssText;
    pvImg.src=img?img.src:''; elThumb.src=img?img.src:'';
    pvImg.style.cssText=img?img.style.cssText:'';
    paint();

    lastFocus=document.activeElement;
    scrim.hidden=false; sheet.hidden=false;
    void sheet.offsetWidth;
    scrim.classList.add('is-open'); sheet.classList.add('is-open');
    document.body.style.overflow='hidden';
    window.NoveraBanner.pause();
    elLabel.focus({preventScroll:true});
  }
  function close(){
    scrim.classList.remove('is-open'); sheet.classList.remove('is-open');
    document.body.style.overflow='';
    window.NoveraBanner.resume();
    setTimeout(function(){ scrim.hidden=true; sheet.hidden=true; },320);
    if(lastFocus&&lastFocus.focus) lastFocus.focus({preventScroll:true});
  }
  function apply(){
    var slides=window.NoveraBanner.slidesFor(target);   // 원본 + 클론 함께 갱신
    [].forEach.call(slides,function(sl){
      sl.querySelector('.mb-label').textContent=elLabel.value;
      sl.querySelector('.mb-title').innerHTML=titleHtml(elTitle.value);
      if(elLink.value) sl.setAttribute('data-href',elLink.value);
      var bg=sl.querySelector('.mb-bg');
      if(uploaded){
        bg.classList.add('mb-bg--custom');              // 배경색 없이 이미지가 배너 전체를 커버
        bg.style.background='';
        var im=bg.querySelector('img');
        if(!im){ im=document.createElement('img'); im.alt=''; bg.appendChild(im); }
        im.src=uploaded; im.style.cssText='';
      }
    });
    showToast('배너가 적용되었어요');
    close();
  }

  elFile.addEventListener('change',function(){
    var f=elFile.files&&elFile.files[0];
    if(!f) return;
    checkImage(f);
    var r=new FileReader();
    r.onload=function(){
      uploaded=r.result;
      elThumb.src=uploaded;
      var pvBg=preview.querySelector('.mb-bg');
      pvBg.classList.add('mb-bg--custom');
      pvBg.style.background='';
      pvImg.src=uploaded; pvImg.style.cssText='';
    };
    r.readAsDataURL(f);
  });
  elLabel.addEventListener('input',function(){ paint(); updateCount(elLabel, elLabelCount, 24); });
  elTitle.addEventListener('input',function(){ paint(); updateCount(elTitle, elTitleCount, 60); });

  document.getElementById('bnClose').addEventListener('click',close);
  document.getElementById('bnCancel').addEventListener('click',close);
  document.getElementById('bnApply').addEventListener('click',apply);
  scrim.addEventListener('click',close);
  document.addEventListener('keydown',function(e){ if(e.key==='Escape'&&!sheet.hidden) close(); });

  document.querySelectorAll('.mb-slide').forEach(function(sl){
    // data-go 가 있는 배너(디즈니)는 등록 화면 대신 연결된 페이지로 이동한다
    function act(){
      var to=sl.getAttribute('data-go');
      if(to){ location.href=to; return; }
      open(parseInt(sl.getAttribute('data-slide'),10)||0);
    }
    sl.addEventListener('click',function(){
      if(window.NoveraBanner.swiped()) return;        // 스와이프 제스처는 무시
      act();
    });
    sl.addEventListener('keydown',function(e){
      if(e.key==='Enter'||e.key===' '){ e.preventDefault(); act(); }
    });
  });
})();

// ----- Quick Menu: 아이콘 → 라벨 순으로 좌에서 우로 등장 (장르마다 하나씩) -----
document.querySelectorAll('.qm-list').forEach(function(list){
  if(!('IntersectionObserver' in window)){ list.classList.add('is-in'); return; }
  new IntersectionObserver(function(entries,obs){
    entries.forEach(function(en){
      if(!en.isIntersecting) return;
      list.classList.add('is-in');
      obs.disconnect();                 // 한 번만 재생
    });
  },{threshold:.3}).observe(list);
});

// ----- New Arrival 배너: 글자가 좌→우로 촤라락 훑고 지나가며 등장 -----
document.querySelectorAll('.newarrival-banner').forEach(function(banner){
  if(!('IntersectionObserver' in window)){ banner.classList.add('is-in'); return; }
  new IntersectionObserver(function(entries,obs){
    entries.forEach(function(en){
      if(!en.isIntersecting) return;
      banner.classList.add('is-in');
      obs.disconnect();
    });
  },{threshold:.3}).observe(banner);
});

// ----- 크리스마스 로고: ?xmas=symbol|o|snow|off 로 시안 비교 -----
(function(){
  var logo=document.querySelector('.logo[data-xmas]');
  var v=new URLSearchParams(location.search).get('xmas');
  if(!logo || ['symbol','o','snow','off'].indexOf(v)<0) return;
  if(v!=='off'){ logo.setAttribute('data-xmas',v); return; }
  logo.removeAttribute('data-xmas');
  logo.querySelectorAll('.xm-snow,.xm-art').forEach(function(el){ el.remove(); });
})();

// ----- Fan's Pick: 순위가 순차적으로 차오르는 인터랙션 -----
document.querySelectorAll('.podium').forEach(function(podium){
  var stands=[].slice.call(podium.querySelectorAll('.stand'));
  var reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var timers=[];
  function countUp(stand){
    var el=stand.querySelector('.count');
    var to=parseInt(el.getAttribute('data-to'),10)||0;
    var delay=parseInt(stand.getAttribute('data-delay'),10)||0;
    if(reduce){ el.textContent=to.toLocaleString(); return; }
    var dur=900, t0=null;
    function step(ts){
      if(t0===null) t0=ts;
      var p=Math.min(1,(ts-t0)/dur);
      el.textContent=Math.round(to*(1-Math.pow(1-p,3))).toLocaleString();  // easeOutCubic
      if(p<1) requestAnimationFrame(step);
    }
    timers.push(setTimeout(function(){ requestAnimationFrame(step); }, delay));
  }
  function run(){
    if(podium.classList.contains('is-in')) return;
    podium.classList.add('is-in');
    stands.forEach(countUp);
  }
  function reset(){
    podium.classList.remove('is-in');
    timers.forEach(clearTimeout); timers=[];
    stands.forEach(function(s){ s.querySelector('.count').textContent='0'; });
  }
  if(!('IntersectionObserver' in window)){ run(); return; }
  new IntersectionObserver(function(entries){
    entries.forEach(function(en){
      if(en.isIntersecting) run();
      else if(en.boundingClientRect.top > 0) reset();  // 아래로 벗어나면 리셋 → 재진입 시 재생
    });
  },{threshold:.35}).observe(podium);
});

// ----- Collection 탭 -----
// 장르별로 섹션이 따로 있으므로(sec--collection 두 개) 탭·패널을 그 섹션 안에서만 묶는다.
document.querySelectorAll('.sec--collection').forEach(function(sec){
  var tabs=[].slice.call(sec.querySelectorAll('.tabbar--collection .tab'));
  var panels=sec.querySelectorAll('.col-panel');
  tabs.forEach(function(t){
    t.addEventListener('click',function(){
      var key=t.getAttribute('data-col');
      tabs.forEach(function(x){ x.classList.toggle('is-active', x===t); });
      panels.forEach(function(p){ p.classList.toggle('is-active', p.getAttribute('data-col')===key); });
      t.scrollIntoView({behavior:'smooth',block:'nearest',inline:'center'});
    });
  });
});

// ----- 장르 스위치 (CategoryTab, Figma 5612:55057 / 5620:56659) -----
// K-POP ↔ 캐릭터 전환 시 홈 콘텐츠 전체(메인 배너·퀵메뉴·Fan's Pick·Now Trending·
// New Arrival·인라인 배너·NOVERA Collection)를 갈아 끼운다. Collection 은 장르별로
// 노출 세트가 달라 각 홈이 이미 자신의 섹션을 갖고 있어(홈 전환과 함께 hidden) 별도
// DOM 이동이 필요 없다.
(function(){
  var sw=document.getElementById('genreSwitch');
  var hdrSw=document.getElementById('hdrGenreSwitch');
  if(!sw && !hdrSw) return;
  var tabs=[].slice.call(document.querySelectorAll('.gs-tab, .hdr-genre-tab'));
  var genres=[].slice.call(document.querySelectorAll('.home-genre, .home-genre-nav'));

  function setGenre(g){
    tabs.forEach(function(t){ t.classList.toggle('is-active', t.getAttribute('data-genre')===g); });
    genres.forEach(function(el){ el.hidden = el.getAttribute('data-genre')!==g; });

    var next=window.NoveraBanners && window.NoveraBanners[g];
    if(window.NoveraBanner && window.NoveraBanner!==next) window.NoveraBanner.pause();
    if(next){ window.NoveraBanner=next; next.resume(); }
  }

  tabs.forEach(function(t){
    t.addEventListener('click',function(){
      var g=t.getAttribute('data-genre');
      if(t.classList.contains('is-active')) return;
      setGenre(g);
      window.scrollTo(0,0);
    });
  });

  setGenre('kpop');   // 초기 상태
})();

// ----- 사이드바·드로어 ALBUM/MD 아코디언 -----
document.querySelectorAll('.sn-accordion-trigger, .dw-accordion-trigger').forEach(function(btn){
  var wrap=btn.parentElement;
  var sub=wrap.querySelector('.sn-sub, .dw-sub');
  if(!sub) return;
  btn.addEventListener('click',function(){
    var open=!sub.hidden;
    sub.hidden=open;
    wrap.classList.toggle('is-open', !open);
    btn.setAttribute('aria-expanded', String(!open));
  });
});

// ----- 상단 카테고리 탭 -----
// 장르별로 탭 구성이 달라(캐릭터는 LIVE MD 없음·ARTIST 대신 브랜드) nav 가 두 개라,
// 활성 상태 토글도 그 nav 안에서만 묶는다.
document.querySelectorAll('.tabbar--category').forEach(function(bar){
  var tabs=[].slice.call(bar.querySelectorAll('button.tab'));   // 링크 탭(SPHERE)은 새 탭으로 열리므로 뺀다
  tabs.forEach(function(t){
    t.addEventListener('click',function(){
      tabs.forEach(function(x){ x.classList.toggle('is-active', x===t); });
      t.scrollIntoView({behavior:'smooth',block:'nearest',inline:'center'});
      if(t.textContent.trim()==='HOME') window.scrollTo({top:0,behavior:'smooth'});
    });
  });
});

// ----- 언어 메뉴 -----
(function(){
  var wrap=document.getElementById('langWrap'), btn=document.getElementById('langBtn'),
      menu=document.getElementById('langMenu');
  if(!wrap||!btn||!menu) return;
  function set(open){ menu.hidden=!open; btn.setAttribute('aria-expanded', String(open)); }
  btn.addEventListener('click',function(){ set(menu.hidden); });
  menu.addEventListener('click',function(){ set(false); });
  document.addEventListener('click',function(e){ if(!wrap.contains(e.target)) set(false); });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape') set(false); });
})();

// ----- 맨 위로 -----
(function(){
  var btn=document.getElementById('toTop');
  if(!btn) return;
  function update(){ btn.classList.toggle('is-on', window.scrollY>300); }
  window.addEventListener('scroll',update,{passive:true}); update();
  btn.addEventListener('click',function(){ window.scrollTo({top:0,behavior:'smooth'}); });
})();

// ----- 상단 고지 배너 닫기 -----
(function(){
  var bar=document.getElementById('noticeBar'), btn=document.getElementById('noticeClose');
  if(!bar||!btn) return;
  btn.addEventListener('click',function(){ bar.classList.add('is-closed'); });
})();

// ----- 좌측 사이드 드로어 -----
(function(){
  var drawer=document.getElementById('drawer'), scrim=document.getElementById('dwScrim'),
      openBtn=document.getElementById('dwOpen'), closeBtn=document.getElementById('dwClose');
  if(!drawer||!scrim||!openBtn) return;
  var lastFocus=null;

  function open(){
    lastFocus=document.activeElement;
    scrim.hidden=false; drawer.hidden=false;
    void drawer.offsetWidth;                       // 트랜지션 시작점 확정
    scrim.classList.add('is-open'); drawer.classList.add('is-open');
    drawer.setAttribute('aria-hidden','false');
    openBtn.setAttribute('aria-expanded','true');
    document.body.style.overflow='hidden';
    closeBtn.focus({preventScroll:true});
  }
  function close(){
    scrim.classList.remove('is-open'); drawer.classList.remove('is-open');
    drawer.setAttribute('aria-hidden','true');
    openBtn.setAttribute('aria-expanded','false');
    document.body.style.overflow='';
    setTimeout(function(){ scrim.hidden=true; drawer.hidden=true; },300);
    if(lastFocus&&lastFocus.focus) lastFocus.focus({preventScroll:true});
  }

  openBtn.addEventListener('click',open);
  closeBtn.addEventListener('click',close);
  scrim.addEventListener('click',close);
  drawer.querySelectorAll('a').forEach(function(a){ a.addEventListener('click',close); });
  document.addEventListener('keydown',function(e){ if(e.key==='Escape'&&!drawer.hidden) close(); });
})();

// ----- 툴팁 (탭으로 열고 닫기) -----
(function(){
  var wraps=document.querySelectorAll('.tooltip-wrap');
  wraps.forEach(function(w){
    w.addEventListener('click',function(e){
      e.stopPropagation();
      var open=w.classList.contains('is-open');
      wraps.forEach(function(x){ x.classList.remove('is-open'); });
      if(!open) w.classList.add('is-open');
    });
  });
  document.addEventListener('click',function(){
    wraps.forEach(function(x){ x.classList.remove('is-open'); });
  });
})();

// ----- 찜 토글 -----
document.querySelectorAll('.pcard-wish').forEach(function(b){
  b.addEventListener('click',function(e){
    e.preventDefault(); e.stopPropagation();
    var on=b.classList.toggle('is-on');
    b.style.color = on ? 'var(--red-500)' : 'var(--icon-inverse)';
  });
});

// ----- 아티스트 찜하기 (나의 최애 아티스트를 찜해 보세요!) -----
// 버튼을 실제로 눌렀을 때만 하트가 채워지는 신규 인터렉션 — 카드째 is-liked 를
// 토글해 테두리·버튼 배경·라벨·하트 아이콘·찜 수치가 한번에 바뀐다. 같은 아티스트가
// "당신의 최애는?" 순위(.stand)에도 있으면 그쪽 찜 수치도 함께 업카운트된다.
function awishBumpStand(key, delta){
  var stand=document.querySelector('.stand[data-key="'+key+'"]');
  if(!stand) return;
  var el=stand.querySelector('.count');
  if(!el) return;
  var to=(parseInt(el.getAttribute('data-to'),10)||0) + delta;
  el.setAttribute('data-to', to);
  var podium=stand.closest('.podium');
  // 시상대가 이미 화면에 들어와 카운트업을 마친 상태라면(.is-in) 관전자가 보는 그 자리에서
  // 바로 새 숫자로 짧게 틱 애니메이션 — 아직 안 들어왔다면 data-to 만 갱신해 두고
  // IntersectionObserver 가 처음 들어올 때 새 합계로 카운트업하게 둔다.
  if(podium && podium.classList.contains('is-in')){
    var from=parseInt((el.textContent||'0').replace(/[^0-9]/g,''),10) || 0;
    var dur=400, t0=null;
    function step(ts){
      if(t0===null) t0=ts;
      var p=Math.min(1,(ts-t0)/dur);
      el.textContent=Math.round(from+(to-from)*(1-Math.pow(1-p,3))).toLocaleString('ko-KR');
      if(p<1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
}
document.querySelectorAll('.awish-btn').forEach(function(btn){
  var card=btn.closest('.awish-card');
  if(!card) return;
  var key=card.getAttribute('data-key');
  var base=parseInt(card.getAttribute('data-count'),10) || 0;
  var num=card.querySelector('.awish-count-num');
  var label=btn.querySelector('.awish-label');
  btn.addEventListener('click',function(){
    var on=card.classList.toggle('is-liked');
    btn.setAttribute('aria-pressed', String(on));
    if(label) label.textContent = on ? '찜 완료!' : '찜하기';
    if(num) num.textContent = (base + (on ? 1 : 0)).toLocaleString('ko-KR');
    if(key) awishBumpStand(key, on ? 1 : -1);
  });
});
"""


# ---------------------------------------------------------------- 조립
def build() -> str:
    inline_banner = datauri(ASSETS / "banner" / "inline.jpg")

    body = f"""<div class="app">
  {build_notice_bar()}
  <header class="header">
    <div class="header-inner">
      <a class="logo" href="https://shop.novera.town/" target="_blank" rel="noreferrer"{f' data-xmas="{XMAS_LOGO}"' if XMAS_LOGO else ''}>{header_logo()}</a>
      {build_header_genre_switch()}
      <a class="head-search" href="https://shop.novera.town/search" target="_blank" rel="noreferrer">{icon('Search', 20)}<span>검색어를 입력해 주세요</span></a>
      <div class="head-actions">
        <div class="head-icons">
          <a class="touch touch--mobile" href="https://shop.novera.town/search" target="_blank" rel="noreferrer" aria-label="검색">{icon('Search', 20)}</a>
          <a class="touch touch--desktop" href="https://shop.novera.town/mypage/likes" target="_blank" rel="noreferrer" aria-label="좋아요">{icon('Heart', 20)}</a>
          <a class="touch" href="https://shop.novera.town/carts" target="_blank" rel="noreferrer" aria-label="장바구니">{icon('Bag', 20)}<span class="push-badge">2</span></a>
        </div>
        {build_lang_menu()}
        <a class="head-cta" href="https://shop.novera.town/sign-in" target="_blank" rel="noreferrer">회원가입 | 로그인</a>
      </div>
    </div>
  </header>

  <div class="app-body">
  {build_sidenav(SIDENAV_KPOP, "kpop")}
  {build_sidenav(SIDENAV_CHARACTER, "character")}
  <main class="app-main">
  {build_cat_tabs(CAT_TABS_KPOP, "kpop")}
  {build_cat_tabs(CAT_TABS_CHARACTER, "character")}

  <div class="home-genre" data-genre="kpop" id="homeKpop">
  <section class="mainbanner">
    <div class="mb-track">{build_banners()}</div>
  </section>

  <section class="sec sec--quickmenu">
    {build_quickmenu()}
  </section>

  {build_event_showcase()}

  <section class="sec">
    {section_header("지금 가장 인기 있어요", "지금 이 순간, 핫한 인기 상품들만 모았어요")}
    {product_row(S['trend'])}
  </section>

  <section class="sec sec--rank">
    {section_header(None, "팬들이 선택한 최애 TOP 3를 확인해 보세요", "찜하러 가기",
                     title_html='당신의 <span class="accent">최애는?</span>')}
    {build_podium()}
    <div class="notice-box">
      <p class="notice-head">아티스트 랭킹 정보
        <span class="tooltip-wrap" tabindex="0">
          {icon('CircleInfoFill', 14)}
          <span class="tooltip-bubble" role="tooltip">Last update 2026.08.18 14:00 (KST)</span>
        </span>
      </p>
      <p class="notice-body">팬들이 직접 참여한 찜하기 수치 기준 데이터예요.<br>좋아하는 최애에 아낌없이 찜해보세요!</p>
    </div>
  </section>

  {build_artist_wish()}

  <section class="sec">
    {section_header("PRE-ORDER", "지금 가장 핫한 블로키 신상 피규어를 만나보세요")}
    {product_row(S['preorder'])}
  </section>

  <section class="sec sec--newarrival">
    <div class="newarrival-banner">
      <p class="newarrival-title">{cascade_text("오늘의 신상품, 새로 들어왔어요", "na-ch")}</p>
      <p class="newarrival-sub">{cascade_text("따끈따끈 새로운 상품을 먼저 만나보세요!", "na-ch", start_ms=620)}</p>
    </div>
    {product_row(S['new'])}
  </section>

  <div class="inline-banner">
    <a class="banner-frame" href="#"><img src="{inline_banner}" alt="&lt;귀멸의 칼날: 전집중展&gt; 전시 2026년 6월 27일 ~ 9월 27일"></a>
  </div>

  {build_collections(COLLECTIONS_KPOP, "kpop")}
  </div>

  <div class="home-genre" data-genre="character" id="homeCharacter" hidden>
  {build_character_home(inline_banner)}
  </div>
  </main>
  {build_cart_panel()}
  </div>

  {build_footer()}
  <div class="bottom-fixed" id="bottomFixed">
    {build_genre_switch()}
    {build_bottom_nav()}
  </div>
  {build_to_top()}
  {build_banner_sheet()}
</div>
{build_drawer()}"""

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>NOVERA shop · 홈 개편 프로토타입 (Mobile)</title>
<link rel="preconnect" href="https://cdn.jsdelivr.net">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>{CSS}</style>
</head>
<body>
{body}
<script>{JS}</script>
</body>
</html>"""


if __name__ == "__main__":
    out = ROOT / "NOVERA_shop_home_mobile.html"
    doc = build()
    out.write_text(doc, encoding="utf-8")
    print("wrote", out, f"({len(doc.encode('utf-8')) / 1024:.0f} KB)")
