"""Native CI validates a real packaged update in an isolated install folder."""
import json, subprocess, tempfile
from pathlib import Path
import updater
from server import VERSION

def main():
    label=updater.platform_label();archive=next(Path('release-assets').glob('*-'+label+'.zip'))
    with tempfile.TemporaryDirectory(prefix='dl2-real-update-') as temp:
        base=Path(temp);stage=base/'unpacked';updater.extract(archive,stage)
        manifest={'version':VERSION,'label':label};app,dev=updater.payload(stage,manifest);updater.verify_application(app,label)
        target=base/'Applications'/updater.bundle_name(label)
        target.mkdir(parents=True);(target/'prior-version-marker').write_text('old')
        backups=base/'Support'/'Backups';backups.mkdir(parents=True);(backups/'keep.sav').write_bytes(b'synthetic-save-unchanged')
        updater.install_payload(app,dev,target)
        updater.verify_application(target,label)
        executable=target/('Contents/MacOS/'+updater.NAME if label.startswith('Mac-') else updater.NAME+'.exe')
        report=base/'smoke.json'
        subprocess.run([str(executable),'--self-test',str(report)],check=True,timeout=90)
        assert json.loads(report.read_text())['version']==VERSION
        assert (backups/'keep.sav').read_bytes()==b'synthetic-save-unchanged'
        assert not (target/'prior-version-marker').exists()
        assert (target.parent/(updater.NAME+' Development')/'User-Guide.html').is_file()
        print('Real packaged update extraction, installation and executable checks passed: '+label)

if __name__=='__main__':main()
