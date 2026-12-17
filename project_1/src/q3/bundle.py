"""Build the local classroom replay, with no keys, API calls or external assets."""
from pathlib import Path

src = Path(__file__).resolve().parent / 'static'
out = src.parents[2] / 'data/q3/replay.html'
out.parent.mkdir(parents=True, exist_ok=True)
page = (src / 'index.html').read_text()
css = (src / 'style.css').read_text()
js = (src / 'app.js').read_text()
frames = (src / 'replay.json').read_text().replace('<', r'\u003c')
page = page.replace('<link rel="stylesheet" href="/static/style.css">', '<style>'+css+'</style>')
page = ''.join(line for line in page.splitlines(keepends=True)
               if line.strip() != '<script defer src="/static/app.js"></script>')
page = page.replace('</body>', '<script type="application/json" id="offline-data">'+frames+
                    '</script>\n<script>'+js+'</script>\n</body>')
out.write_text(page)
print(out)
