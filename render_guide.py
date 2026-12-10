"""Generate a self-contained offline guide; build dependency only."""
from pathlib import Path
import markdown
root=Path(__file__).resolve().parent
body=markdown.markdown((root/'USER_GUIDE.md').read_text(),extensions=['tables','fenced_code'])
(root/'User-Guide.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Dying Light 2 Workshop — User Guide</title><style>body{font:16px/1.65 system-ui;max-width:900px;margin:35px auto;padding:0 25px;background:#101713;color:#edf4eb}h1,h2,h3{color:#b9e26c}a{color:#c8e894}table{border-collapse:collapse;width:100%}td,th{border:1px solid #526254;padding:9px;text-align:left}code,pre{background:#243127;padding:3px;overflow-wrap:anywhere}pre{padding:12px}</style>'+body+'</html>')
