"""Fail source updates that omit the owner's required documentation updates."""
import os, subprocess
before=os.environ.get('DOCS_BASE','HEAD^')
try:
    changed=set(subprocess.check_output(['git','diff','--name-only',before,'HEAD'],text=True).splitlines())
except subprocess.CalledProcessError:
    raise SystemExit('Could not compare documentation changes; fetch the parent commit.')
code={p for p in changed if p.endswith(('.py','.html','.cjs','.command','.ps1','.cmd','.yml')) and p!='User-Guide.html'}
required={'README.md','USER_GUIDE.md','User-Guide.html','CHANGELOG.md'}
if code and not required.issubset(changed):
    raise SystemExit('Source changed; also update '+', '.join(sorted(required-changed)))
print('Documentation maintenance check passed.')
