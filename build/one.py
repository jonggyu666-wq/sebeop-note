"""7세목 한 권(해설 없음): python3 -I build/one.py <폴더> → one/index.html"""
import re, sys, pathlib, html, json
import markdown
ROOT = pathlib.Path(sys.argv[1])
ns = {}
exec(compile((ROOT/"build"/"build.py").read_text(encoding="utf-8").split("\nchapters = []")[0], "b", "exec"), ns)
META, pre, post = ns["META"], ns["pre"], ns["post"]
ch = []
for f in sorted((ROOT/"src").glob("0[1-7]-*.md")):
    title, slug, sub = META[f.stem]
    text = f.read_text(encoding="utf-8")
    ch.append((slug, title, sub, post(markdown.markdown(pre(text), extensions=["tables"]))))
toc = "\n".join(f'<li><a href="#{s}"><span class="no">{i+1}</span><span class="tt">{html.escape(t)}</span><span class="sb">{html.escape(sub)}</span></a></li>' for i,(s,t,sub,_) in enumerate(ch))
secs = "\n".join(f'<section class="chap" id="c-{s}" data-slug="{s}" data-title="{html.escape(t)}" hidden><h1 class="ct">{html.escape(t)}</h1>{b}</section>' for s,t,sub,b in ch)
tpl = (ROOT/"build"/"template.html").read_text(encoding="utf-8")
out = tpl.replace("%%TOC%%", toc).replace("%%SECTIONS%%", secs).replace("%%ORDER%%", json.dumps([c[0] for c in ch]))
out = re.sub(r'<p class="lede">.*?</p>', '<p class="lede">세무사 1차 세법학개론 · 2026년 12월 15일 현행 법령 기준</p>', out, flags=re.S)
out = re.sub(r'<p class="howto">.*?</p>', '', out, flags=re.S)
out = out.replace('const KEY = "sbgn-ebook-v1";', 'const KEY = "sbgn-one-v1";')
(ROOT/"one").mkdir(exist_ok=True)
(ROOT/"one"/"index.html").write_text(out, encoding="utf-8")
print(len(out))
