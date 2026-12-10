"""Native Mac/Windows shell. Bundled builds include their own Python runtime."""
import base64, json, os, sys, threading, uuid, webbrowser
from pathlib import Path
import server, backup_storage

RELEASES='https://github.com/TedInVR/DyingLight2Workshop/releases'
class DesktopAPI:
    def __init__(self,webview):self.webview=webview;self.window=None
    def save_file(self,name,data):
        try:
            if name!=Path(name).name or '/' in name or '\\' in name:raise ValueError('Invalid export filename.')
            raw=base64.b64decode(data,validate=True)
            if len(raw)>server.MAX:raise ValueError('Export exceeds 128 MB.')
            chosen=self.window.create_file_dialog(self.webview.FileDialog.SAVE,save_filename=name)
            if not chosen:return {'message':'Export canceled; staged edits are still available.'}
            path=Path(chosen[0] if isinstance(chosen,(list,tuple)) else chosen)
            if backup_storage.protects(path):raise ValueError('Choose another folder; automatic backups are protected.')
            if path.is_symlink():raise ValueError('Choose a regular destination file.')
            if path.exists():backup_storage.snapshot(path.read_bytes(),'opened',path.name)
            temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
            try:
                with temporary.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
                os.replace(temporary,path)
            finally:temporary.unlink(missing_ok=True)
            self.window.evaluate_js("document.getElementById('status').textContent="+json.dumps('Saved '+path.name+'.'))
            return {'message':'Saved '+path.name,'saved':True}
        except Exception as exc:
            self.window.evaluate_js("document.getElementById('status').textContent="+json.dumps(str(exc)))
            return {'error':str(exc)}
    def close_app(self):
        self.window.destroy()
    def open_site(self,url):
        allowed={'https://garlicsaves.com/','https://garlicsaves.com/contribute',RELEASES}
        if url in allowed:webbrowser.open(url)
    def open_backups(self):
        folder=backup_storage.folder();folder.mkdir(parents=True,exist_ok=True)
        if sys.platform=='win32':os.startfile(folder)
        elif sys.platform=='darwin':
            import subprocess
            subprocess.Popen(['open',str(folder)])
    def closing(self):
        if server.app.running:
            self.window.create_confirmation_dialog('GarlicSaves is processing','Keep Workshop open until the operation finishes. Closing now could leave a remote job unfinished.')
            return False
        try:
            if self.window.evaluate_js('window.workshopDirty === true'):
                return self.window.create_confirmation_dialog('Quit Workshop?','Unexported selections are kept only in memory. Quit and discard them?')
        except Exception:pass
        return True

def self_test(path=None):
    for name in ('index.html','User-Guide.html','README.md','USER_GUIDE.md','THIRD_PARTY_NOTICES.md'):
        if not (server.ROOT/name).is_file():raise RuntimeError('Missing resource: '+name)
    import garlic_client
    context=garlic_client.tls_context()
    assert context.check_hostname and context.verify_mode==__import__('ssl').CERT_REQUIRED
    assert context.cert_store_stats()['x509_ca']>0
    assert garlic_client.unpack(garlic_client.make_zip({'test':b'check'}))=={'test':b'check'}
    if sys.platform=='win32':
        import windows_runtime
        windows_runtime.unblock_bundled_assemblies();windows_runtime.runtime_probe()
    result=json.dumps({'status':'ok','version':server.VERSION,'platform':sys.platform})
    if path:Path(path).write_text(result)
    else:print(result)

def main():
    if '--network-smoke' in sys.argv:
        import garlic_client
        i=sys.argv.index('--network-smoke');result=json.dumps(garlic_client.public_tls_probe())
        if len(sys.argv)>i+1:Path(sys.argv[i+1]).write_text(result)
        else:print(result)
        return
    if '--self-test' in sys.argv:
        i=sys.argv.index('--self-test');self_test(sys.argv[i+1] if len(sys.argv)>i+1 else None);return
    if sys.platform=='win32':
        import windows_runtime
        windows_runtime.unblock_bundled_assemblies();windows_runtime.runtime_probe()
    import webview
    from webview.menu import Menu,MenuAction,MenuSeparator
    http,url=server.launch();threading.Thread(target=http.serve_forever,daemon=True).start()
    api=DesktopAPI(webview)
    window=webview.create_window('Dying Light 2 Workshop',url,js_api=api,width=1200,height=900,min_size=(850,650),background_color='#101713')
    api.window=window;window.events.closing+=api.closing
    def page(name):window.evaluate_js('page('+json.dumps(name)+')')
    def fit():window.evaluate_js("document.body.style.zoom='100%'")
    menu=[Menu('File',[MenuAction('Open Save',lambda:page('saves')),MenuAction('Backups',api.open_backups),MenuSeparator(),MenuAction('Close',window.destroy)]),Menu('View',[MenuAction('Fit to Window',fit)]),Menu('Help',[MenuAction('User Guide',lambda:page('guide')),MenuAction('Check for Updates',lambda:api.open_site(RELEASES)),MenuAction('About Dying Light 2 Workshop',lambda:window.create_confirmation_dialog('Dying Light 2 Workshop '+server.VERSION,'Free experimental save editor. See the User Guide for tested features, restoration, credits and limitations.'))])]
    try:webview.start(menu=menu,debug=False)
    finally:http.shutdown()

if __name__=='__main__':
    try:main()
    except Exception as exc:
        if sys.platform=='win32':
            import windows_runtime
            path=windows_runtime.startup_report(exc)
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,'Workshop could not start. Details: '+str(path),'Dying Light 2 Workshop',16)
        else:raise
