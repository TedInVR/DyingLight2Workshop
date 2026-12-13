"""Build platform-native release archives with a strict public-file allowlist."""
import hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
from server import VERSION
ROOT=Path(__file__).resolve().parent
NAME='Dying Light 2 Workshop'
PUBLIC=['README.md','USER_GUIDE.md','User-Guide.html','THIRD_PARTY_NOTICES.md','LICENSE','CHANGELOG.md','AGENTS.md','DEVELOPMENT.md','desktop.py','updater.py','test_updater.py','test_native_quit.py','test_update_install.py','server.py','usb_saves.py','test_guided.py','save_editor.py','save_reader.py','credential_store.py','backup_storage.py','ps4_backups.py','garlic_client.py','windows_runtime.py','index.html','build.py','requirements-desktop.txt','test_workshop.py','test_ui.cjs','package.json','package-lock.json','render_guide.py','check_docs.py','RELEASE_NOTES.md','Install-Mac.command','Bootstrap-Mac.command','Install-Windows.cmd','Install-Windows.ps1']

def main():
    if sys.platform not in ('win32','darwin'):raise SystemExit('Run builds on the target operating system.')
    assets=ROOT/'build-assets';assets.mkdir(exist_ok=True)
    im=Image.new('RGBA',(1024,1024),'#101713');d=ImageDraw.Draw(im)
    d.rounded_rectangle((70,70,954,954),radius=170,fill='#1a251e',outline='#b9e26c',width=25)
    d.polygon([(220,710),(515,230),(630,230),(370,710)],fill='#b9e26c')
    d.line([(350,750),(710,250)],fill='#edf4eb',width=45)
    d.polygon([(260,715),(420,805),(470,650),(350,590)],fill='#b9e26c')
    icon=assets/('Workshop.ico' if sys.platform=='win32' else 'Workshop.icns');im.save(icon)
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--noupx','--name',NAME,'--icon',str(icon),'--collect-data','certifi','--collect-data','webview','--copy-metadata','pywebview']
    for file in ['index.html','User-Guide.html','README.md','USER_GUIDE.md','THIRD_PARTY_NOTICES.md','LICENSE','CHANGELOG.md']:
        args+=['--add-data',str(ROOT/file)+os.pathsep+'.']
    # Include distribution licenses for all installed runtime/build dependencies.
    import importlib.metadata
    licenses=assets/'third_party_licenses';licenses.mkdir(exist_ok=True)
    for dist in importlib.metadata.distributions():
        for f in dist.files or []:
            if any(x in str(f).lower() for x in ('license','copying','notice')) and f.name.lower().endswith(('.txt','.md','.rst','license','copying','notice')):
                src=Path(dist.locate_file(f))
                if src.is_file():
                    dst=licenses/(dist.metadata['Name'].replace('/','_')+'-'+dist.version)/str(f).replace('..','_')
                    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    args+=['--add-data',str(licenses)+os.pathsep+'third_party_licenses']
    if sys.platform=='win32':
        args+=['--hidden-import','clr','--hidden-import','pythonnet','--collect-submodules','clr_loader','--copy-metadata','pythonnet','--hidden-import','webview.platforms.winforms','--hidden-import','webview.platforms.edgechromium']
    else:args+=['--osx-bundle-identifier','local.ted.dl2workshop','--hidden-import','webview.platforms.cocoa']
    args.append(str(ROOT/'desktop.py'));subprocess.run(args,cwd=ROOT,check=True)
    stage=ROOT/'release-stage';shutil.rmtree(stage,ignore_errors=True);stage.mkdir()
    label='Windows-x64' if sys.platform=='win32' else 'Mac-'+('AppleSilicon' if platform.machine()=='arm64' else 'Intel')
    if sys.platform=='darwin':
        app=ROOT/'dist'/(NAME+'.app')
        import plistlib
        info=app/'Contents'/'Info.plist';meta=plistlib.loads(info.read_bytes());meta.update(CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,NSHighResolutionCapable=True,CFBundleDisplayName=NAME)
        info.write_bytes(plistlib.dumps(meta))
        (app/'Contents/Resources/workshop-version.json').write_text(json.dumps({'version':VERSION,'platform':label,'app_id':'local.ted.dl2workshop'}))
        subprocess.run(['codesign','--force','--deep','--sign','-',str(app)],check=True)
        shutil.copytree(app,stage/app.name,symlinks=True);shutil.copy2(ROOT/'Install-Mac.command',stage);os.chmod(stage/'Install-Mac.command',0o755)
    else:
        (ROOT/'dist'/NAME/'workshop-version.json').write_text(json.dumps({'version':VERSION,'platform':label,'app_id':'local.ted.dl2workshop'}))
        shutil.copytree(ROOT/'dist'/NAME,stage/NAME);shutil.copy2(ROOT/'Install-Windows.cmd',stage);shutil.copy2(ROOT/'Install-Windows.ps1',stage)
    dev=stage/(NAME+' Development');dev.mkdir()
    for name in PUBLIC:shutil.copy2(ROOT/name,dev/name)
    out=ROOT/'release-assets';out.mkdir(exist_ok=True)
    stem='DyingLight2Workshop-'+VERSION+'-'+label
    if sys.platform=='darwin':
        path=out/(stem+'.zip');subprocess.run(['ditto','-c','-k','--sequesterRsrc','--keepParent',str(stage),str(path)],check=True)
    else:path=Path(shutil.make_archive(str(out/stem),'zip',stage))
    digest=hashlib.sha256(path.read_bytes()).hexdigest();(out/(stem+'-SHA256.txt')).write_text(digest+'  '+path.name+'\n')
    print(path)

if __name__=='__main__':main()
