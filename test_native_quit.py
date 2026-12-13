"""Exercise the packaged GUI event loop with a bounded parent-process timeout."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
name='Dying Light 2 Workshop'
exe=Path('dist')/(name+'.app')/'Contents/MacOS'/name if sys.platform=='darwin' else Path('dist')/name/(name+'.exe')
with tempfile.TemporaryDirectory() as folder:
    for mode in (('native','terminate','keyboard') if sys.platform=='darwin' else ('native','keyboard')):
        report=Path(folder)/(mode+'.json')
        env=dict(os.environ,DL2_WORKSHOP_BACKUP_DIR=str(Path(folder)/mode/'Backups'))
        try:subprocess.run([str(exe.resolve()),'--quit-smoke',mode,str(report)],env=env,check=True,timeout=35)
        except Exception:
            trace=report.with_suffix('.trace')
            if trace.exists():print(trace.read_text(),flush=True)
            raise
        assert json.loads(report.read_text())['status']=='ok'
        print('Native quit passed:',mode,flush=True)
