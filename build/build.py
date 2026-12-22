import json, re, sys, pathlib, html
import markdown

ROOT = pathlib.Path(sys.argv[1])
SRC = ROOT / "src"
OUT = ROOT / "index.html"

META = {
    "00-intro": ("들어가며", "intro", "시험 구성과 읽는 법"),
    "01-gukgi": ("국세기본법", "gukgi", "4문항 · 불복, 세무조사, 성립·확정, 제척기간"),
    "02-gukjing": ("국세징수법", "gukjing", "4문항 · 압류, 체납 제재, 공매"),
    "03-jocheo": ("조세범 처벌법", "jocheo", "2문항 · 조세포탈, 형량표"),
    "04-sodeuk": ("소득세법", "sodeuk", "10문항 · 금융, 양도, 기타, 근로"),
    "05-beobin": ("법인세법", "beobin", "10문항 · 기업업무추진비, 감가상각, 기부금"),
    "06-bugase": ("부가가치세법", "bugase", "8문항 · 공급의제, 과세표준, 영세율·면세"),
    "07-gukjo": ("국제조세조정법", "gukjo", "2문항 · 이전가격, 과소자본, CFC"),
    "11-sangjeung": ("상속세 및 증여세법", "sangjeung", "2차 · 상속세, 증여세, 재산평가"),
    "12-gaeso": ("개별소비세법", "gaeso", "2차 · 과세대상, 과세시기, 미납세반출"),
    "13-jibang": ("지방세법", "jibang", "2차 · 취득세, 등록면허세, 재산세"),
    "14-joteuk": ("조세특례제한법", "joteuk", "2차 · 중소기업, 구조조정, 근로장려"),
    "08-burok": ("부록", "burok", "10년 출제표, 만든 방법, 확인할 것"),
}


LIST = re.compile(r"^\s*(?:[-*]|\d+\.)\s")


def pre(text):
    """문단 바로 뒤에 붙은 목록 앞에 빈 줄을 넣는다(없으면 목록이 문단으로 뭉개짐)."""
    out, prev = [], ""
    for line in text.split("\n"):
        m = re.match(r"^@ (\d+) (.+?)( ★)?(?: \(([^()]*전부)\))?$", line)
        if m:
            out.append(f'<div class="chp"><span class="cno"><i>CHAPTER</i>{m.group(1)}</span><span class="ctt">{m.group(2)}{" <b>★</b>" if m.group(3) else ""}{f"<small>({m.group(4)} 기출)</small>" if m.group(4) else ""}</span></div>')
            prev = ""; continue
        if (LIST.match(line) and prev.strip() and not LIST.match(prev)
                and not prev.startswith((">", "|", " ", "\t"))):
            out.append("")
        if re.match(r"^>\s*\(\d+\)", line) and prev.startswith(">") and prev.strip() != ">":
            out.append(">")
        out.append(line)
        prev = line
    return "\n".join(out)


def _h2(m, n=[0]):
    n[0] += 1
    body = m.group(1).strip()
    star = ""
    if body.startswith("★"):
        star = '<span class="star">★</span>'; body = body[1:].strip()
    no = f"{n[0]:02d}"
    k = re.match(r"(.*?)\[(\d\d(?:\.\d)?|--)\]\s*(.*)$", body, flags=re.S)
    if k:
        no, body = k.group(2), k.group(1) + k.group(3)
    yrs = ""
    y = re.search(r"\s*\(([^()]*)\)$", body)
    if y:
        body = body[:y.start()]
        v = y.group(1)
        yrs = f'<span class="yrs">({v} 기출)</span>' if re.fullmatch(r"(?:1차 )?(?:\d\d[·・])*\d\d(?: / 2차 (?:\d\d[·・])*\d\d)?|2차 (?:\d\d[·・])*\d\d", v) else f'<span class="yrs">({v})</span>'
    sn = "" if no == "--" else f'<span class="sn"><i>SECTION</i>{no}</span>'
    return f'<h2{"" if sn else ' class="ns"'}>{sn}<span class="st">{body}</span>{star}{yrs}</h2>'


def _fx(m):
    rows = [re.sub(r"^산식:\s*", "", r).strip() for r in m.group(1).split("\n") if r.strip()]
    return '<div class="fx">' + "".join(f"<div>{r}</div>" for r in rows) + "</div>"


# 긴 합성어는 뜻 단위(종합소득|과세표준에)에서 줄을 바꿀 수 있게 표시한다. 낱말 한가운데서는 끊지 않는다
try:
    from kiwipiepy import Kiwi
    _kiwi = Kiwi()
except ImportError:
    _kiwi = None
    print("경고: kiwipiepy가 없어 합성어 줄바꿈 표시를 넣지 못함", file=__import__("sys").stderr)
_wc = {}


def _wbr_word(w):
    if w in _wc:
        return _wc[w]
    cut = set()
    if len(w) >= 4:
        prev = None
        for t in _kiwi.tokenize(w):
            if prev and prev.tag in ("NNG", "NNP", "NR", "XSN") and t.tag in ("NNG", "NNP") and t.start >= 2 and len(w) - t.start >= 2 and t.start == prev.start + prev.len and t.len >= 2:
                cut.add(t.start)
            prev = t
    _wc[w] = "".join(("<wbr>" if i in cut else "") + c for i, c in enumerate(w))
    return _wc[w]


def wbr(h):
    if _kiwi is None:
        return h

    def block(m):
        out = []
        for x in re.split(r"(<[^>]+>)", m.group(0)):
            if x and not x.startswith("<"):
                x = re.sub(r"(?<=[가-힣])·(?=[가-힣]{2})", "·<wbr>", x)
                x = re.sub(r"(?<=[가-힣]{2})\((?=[^)]{4})", "<wbr>(", x)
                x = re.sub(r"[가-힣]+", lambda k: _wbr_word(k.group(0)), x)
                x = re.sub(r"([가-힣A-Za-z0-9)])·", r'<span class="nb">\1·</span>', x)   # 줄 첫머리에 가운뎃점이 오지 않게
            out.append(x)
        return "".join(out)
    h = re.sub(r"<(h[2-5])[ >].*?</\1>", lambda m: "".join(x if x.startswith("<") else re.sub(r"([가-힣)])·", r'<span class="nb">\1·</span>', x) for x in re.split(r"(<[^>]+>)", m.group(0))), h, flags=re.S)
    h = h.replace("</strong>·", "</strong>&#8288;·")
    h = re.sub(r"<p(?: class=\"gq[^>]*)?>.*?</p>", block, h, flags=re.S)
    return re.sub(r"<(li|td)(?: class=\"c\")?>(?:(?!<(?:p|ol|ul|li|table)\b).)*", block, h, flags=re.S)


def post(h):
    h = _post(h)
    h = re.sub(r"(당시 정답 [①-⑤]) (?=\S)", "\\1\u00a0", h)   # 정답 번호와 금액은 한 줄에
    h = re.sub(r"<p>\((\d+)\) ", r'<p class="nl"><span class="nn">(\1)</span>', h)
    return wbr(h)


def _post(h):
    h = re.sub(r"<h1>.*?</h1>\s*", "", h, count=1)
    _h2.__defaults__[0][0] = 0
    h = re.sub(r"<h2>(.*?)</h2>", _h2, h)
    h = re.sub(r"(<h[345]>.*?)\s*\(((?:\d\d[·・])*\d\d)\)(.*?</h[345]>)",
               r'\1 <span class="yrs">(\2 기출)</span>\3', h)
    h = re.sub(r"(<h[345]>)(.*?)(</h[345]>)",
               lambda m: m.group(1) + re.sub(r"\s*\[([^\]<]+)\]", r' <span class="art">\1</span>', m.group(2)) + m.group(3), h)
    def _gq(m):
        yr, no, sym, ox, t, note = m.groups()
        cls = {"O": "o", "X": "x", "계산": "c"}[ox]
        note = note or ""
        mq = re.match(r"물음: ?(.*)$", note, flags=re.S)
        n = f'<span class="gn">{note}</span>' if note and not mq else ""
        pre_q = f'<span class="gw">[{mq.group(1)}]</span> ' if mq else ""
        t = re.sub(r"\s*→ 전원정답$", "", re.sub(r"^\* ", "", t))
        return (f'<p class="gq {cls}"><span class="gs">{yr}년 {no}번 {"" if sym == "-" else sym}</span>'
                f'<b class="ox">{ox}</b>{pre_q}{t}{n}</p>')
    h = re.sub(r"<p>출제 (\d\d)-(\d\d) (\S+) (O|X|계산): (.*?)(?: ※ ([^<]*?))?</p>", _gq, h, flags=re.S)
    h = h.replace("〔개정〕", '<span class="tag kai">개정</span>')
    h = h.replace("〔2027〕", '<span class="tag y27">2027</span>')
    h = h.replace("〔2026 개정〕", '<span class="tag kai">2026 개정</span>')
    h = h.replace("〔2024 개정〕", '<span class="tag kai">2024 개정</span>')
    h = re.sub(r"<p>근거: ", '<p class="law">근거 ', h)
    h = re.sub(r"<p>(산식:.*?)</p>", _fx, h, flags=re.S)
    h = re.sub(r"</div>\s*<div class=\"fx\">", "", h)
    h = re.sub(r"<blockquote>\s*<p><strong>(기출 문장|관련판례|참고|개정취지|제도의 취지)</strong>\s*</p>",
               r'<blockquote class="case"><div class="lb"><i></i>\1</div>', h)
    h = re.sub(r"<blockquote>\s*<p><strong>(기출 문장|관련판례|참고|개정취지|제도의 취지)</strong>\s*",
               r'<blockquote class="case"><div class="lb"><i></i>\1</div><p>', h)
    h = h.replace("<blockquote>", '<blockquote class="why">')
    h = h.replace('<a href="http', '<a target="_blank" rel="noopener" href="http')
    def _row(m):
        cells = re.findall(r"<td>(.*?)</td>", m.group(0), flags=re.S)
        out = m.group(0)
        for i, c in enumerate(cells):
            plain = re.sub(r"<[^>]+>", "", c).strip()
            if i and len(plain) <= 12:
                out = out.replace(f"<td>{c}</td>", f'<td class="c">{c}</td>', 1)
        return out
    h = re.sub(r"<tr>\s*<td>.*?</tr>", _row, h, flags=re.S)
    h = re.sub(r"<table>", '<div class="tw"><table>', h)
    h = re.sub(r"</table>", "</table></div>", h)
    return h


chapters = []
for f in sorted(SRC.glob("*.md")):
    title, slug, sub = META[f.stem]
    text = f.read_text(encoding="utf-8")
    body = post(markdown.markdown(pre(text), extensions=["tables"]))
    stars = len(re.findall(r"^## ★", text, flags=re.M))
    topics = len(re.findall(r"^## ", text, flags=re.M))
    chapters.append({"slug": slug, "title": title, "sub": sub, "html": body,
                     "stars": stars, "topics": topics})

toc_items = []
for i, c in enumerate(chapters):
    extra = f'<span class="cnt">쟁점 {c["topics"]} · ★ {c["stars"]}</span>' if c["stars"] else ""
    toc_items.append(
        f'<li><a href="#{c["slug"]}"><span class="no">{i if 0 < i < len(chapters)-1 else ""}</span>'
        f'<span class="tt">{html.escape(c["title"])}</span>'
        f'<span class="sb">{html.escape(c["sub"])}</span>{extra}</a></li>')

sections = "\n".join(
    f'<section class="chap" id="c-{c["slug"]}" data-slug="{c["slug"]}" data-title="{html.escape(c["title"])}" hidden>'
    f'<h1 class="ct">{html.escape(c["title"])}</h1>{c["html"]}</section>' for c in chapters)

order = json.dumps([c["slug"] for c in chapters])

tpl = (ROOT / "build" / "template.html").read_text(encoding="utf-8")
out = tpl.replace("%%TOC%%", "\n".join(toc_items)).replace("%%SECTIONS%%", sections).replace("%%ORDER%%", order)
OUT.write_text(out, encoding="utf-8")
print("ok", OUT, len(out))
for c in chapters:
    print(c["slug"], c["topics"], c["stars"])
