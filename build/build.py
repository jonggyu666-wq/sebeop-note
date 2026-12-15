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
    "08-burok": ("부록", "burok", "10년 출제표, 만든 방법, 확인할 것"),
}


LIST = re.compile(r"^\s*(?:[-*]|\d+\.)\s")


def pre(text):
    """문단 바로 뒤에 붙은 목록 앞에 빈 줄을 넣는다(없으면 목록이 문단으로 뭉개짐)."""
    out, prev = [], ""
    for line in text.split("\n"):
        if (LIST.match(line) and prev.strip() and not LIST.match(prev)
                and not prev.startswith((">", "|", " ", "\t"))):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def post(h):
    h = re.sub(r"<h1>.*?</h1>\s*", "", h, count=1)
    # year lists in headings
    h = re.sub(r"(<h2>)(.*?)(\s*)\(((?:\d\d[·・])*\d\d)\)(.*?)(</h2>)",
               lambda m: f'{m.group(1)}{m.group(2)}{m.group(5)} <span class="yrs">{m.group(4)}</span>{m.group(6)}', h)
    h = h.replace("〔개정〕", '<span class="tag kai">개정</span>')
    h = h.replace("〔2027〕", '<span class="tag y27">2027</span>')
    h = h.replace("〔2026 개정〕", '<span class="tag kai">2026 개정</span>')
    h = h.replace("〔2024 개정〕", '<span class="tag kai">2024 개정</span>')
    h = re.sub(r"<h2>★\s*", '<h2><span class="star">★</span> ', h)
    h = re.sub(r"<p>근거: ", '<p class="law">근거 ', h)
    h = re.sub(r"<blockquote>\s*<p><strong>(헷갈리는 짝)</strong>",
               r'<blockquote class="pair"><p><strong>\1</strong>', h)
    h = re.sub(r"<blockquote>\s*<p><strong>(왜[^<]*)</strong>",
               r'<blockquote class="why"><p><strong>\1</strong>', h)
    h = re.sub(r"<blockquote>\s*<p><strong>(입법취지|특가법 가중)</strong>",
               r'<blockquote class="why"><p><strong>\1</strong>', h)
    h = h.replace("<blockquote>", '<blockquote class="why">')
    h = h.replace('<a href="http', '<a target="_blank" rel="noopener" href="http')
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
