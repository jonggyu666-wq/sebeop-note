"""세목별 분철: python3 -I build/split.py <폴더> → vol/<slug>.html 7권.
해설 상자(입법취지·출제 포인트·왜·헷갈리는 짝)는 뺀다."""
import re, sys, pathlib, html, json, importlib.util
import markdown

ROOT = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("b", ROOT / "build" / "build.py")
src = (ROOT / "build" / "build.py").read_text(encoding="utf-8").split("\nchapters = []")[0]
ns = {}
exec(compile(src, "build.py", "exec"), ns)
META, pre, post = ns["META"], ns["pre"], ns["post"]

DROP = re.compile(r"^> \*\*(입법취지|출제 포인트|헷갈리는 짝|왜[^*]*)\*\*")


def strip(text):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        if lines[i].startswith(">"):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            block = lines[i:j]
            # 상자 안에서 해설 문단만 지운다
            paras, cur = [], []
            for l in block:
                if l.strip() == ">":
                    paras.append(cur); cur = []
                else:
                    cur.append(l)
            paras.append(cur)
            keep = [p for p in paras if p and not DROP.match(p[0])]
            for k, p in enumerate(keep):
                if k: out.append(">")
                out.extend(p)
            i = j
        else:
            out.append(lines[i]); i += 1
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))


tpl = (ROOT / "build" / "template.html").read_text(encoding="utf-8")
(ROOT / "vol").mkdir(exist_ok=True)
SHORT = {"gukgi": "국기", "gukjing": "국징", "jocheo": "조처", "sodeuk": "소득", "beobin": "법인", "bugase": "부가", "gukjo": "국조", "sangjeung": "상증", "gaeso": "개소", "jibang": "지방", "joteuk": "조특"}
PART = {k: i for i, k in enumerate(SHORT, 1)}
for f in [x for x in sorted((ROOT / "src").glob("*.md")) if META[x.stem][1] in SHORT]:
    title, slug, sub = META[f.stem]
    tabs = "".join(f'<i class="on">{v}</i>' if k == slug else f"<i>{v}</i>" for k, v in SHORT.items())
    body = post(markdown.markdown(pre(strip(f.read_text(encoding="utf-8"))), extensions=["tables"]))
    # 숫자 비교표는 길어서 쪽을 넘어 행 단위로 나뉘게 한다
    body = re.sub(r'<div class="tw">(?=<table>(?:(?!</table>).)*</table></div>\s*<h3>듣기용 문장</h3>)', '<div class="tw cut">', body, flags=re.S)
    part = PART[slug]
    sec = (f'<section class="chap" id="c-{slug}" data-slug="{slug}" data-title="{html.escape(title)}" data-part="{part}" data-short="{SHORT[slug]}" hidden>'
           f'<h1 class="ct"><span class="tabs">{tabs}</span><span class="pt">Part <b>{part:02d}</b></span><span class="cn">{html.escape(title)}</span></h1>{body}</section>')
    full = f"{'세법학' if PART[slug] > 7 else '세법학개론'} 암기노트 · {title}"
    out = tpl.replace("%%TOC%%", "").replace("%%SECTIONS%%", sec).replace("%%ORDER%%", json.dumps([slug]))
    out = out.replace("<title>세법학개론 암기노트</title>", f"<title>{full}</title>")
    out = re.sub(r'(<meta name="claude:search" content=")[^"]*(")',
                 lambda m: m.group(1) + (f"세무사 2차 세법학 {title} 암기노트 e북." if PART[slug] > 7 else f"세무사 1차 세법학개론 {title} 암기노트 e북.") + f" {sub.split(' · ')[1]} 등 요건과 숫자, 조문 링크. 흰 바탕 두 쪽 보기로 넘겨 읽는다." + m.group(2), out)
    out = out.replace('const KEY = "sbgn-ebook-v1";', f'const KEY = "sbgn-ebook-v1-{slug}";')
    out = out.replace("if (h && ORDER.indexOf(h) >= 0) openChapter(h); else showHome();", "openChapter(ORDER[0]);")
    out = out.replace("</style>", "#bHome{display:none}\n</style>", 1)
    assert "openChapter(ORDER[0]);" in out and "blockquote class=\"why\"><p><strong>입법" not in out
    (ROOT / "vol" / f"{slug}.html").write_text(out, encoding="utf-8")
    print(slug, len(out), out.count("<blockquote"))
