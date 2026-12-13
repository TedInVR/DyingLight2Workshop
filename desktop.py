"""Native Mac/Windows shell. Bundled builds include their own Python runtime."""
import base64, json, os, sys, threading, uuid, webbrowser
from pathlib import Path
import server, backup_storage, updater

RELEASES='https://github.com/TedInVR/DyingLight2Workshop/releases'
class DesktopAPI:
    def __init__(self,webview):
        self.webview=webview;self.window=None;self.update=None
        self.reopen_update=False;self.update_handoff=False;self.close_preapproved=False;self.update_stop=threading.Event()
    def update_state(self,state):
        try:self.window.evaluate_js('renderUpdateState('+json.dumps(state)+')')
        except Exception:pass
    def initialize_updates(self,*args):
        if self.update is not None:return
        self.update=updater.Controller(server.VERSION,self.update_state)
        self.update_state(self.update.view())
        def automatic_loop():
            if updater.automatic():self.update.check()
            while not self.update_stop.wait(900):
                if updater.automatic():self.update.check()
        threading.Thread(target=automatic_loop,daemon=True).start()
    def check_updates(self):
        if self.update is None:self.initialize_updates()
        threading.Thread(target=self.update.check,daemon=True).start()
        return self.update.view()
    def download_update(self):
        if self.update is None:self.initialize_updates()
        threading.Thread(target=lambda:self.update.check(download_now=True),daemon=True).start()
        return self.update.view()
    def automatic_updates(self,enabled):
        updater.set_automatic(bool(enabled))
        if self.update:self.update_state(self.update.view())
        if enabled:self.check_updates()
        return {'automatic':updater.automatic()}
    def install_update(self):
        if server.app.running:
            return {'error':'Wait for GarlicSaves to finish before installing the update.'}
        if self.update is None or not self.update.view().get('ready'):
            return {'error':'No verified update is ready yet.'}
        self.reopen_update=True;self.close_app()
        return {'message':'Preparing to quit and install the update.'}
    def scan_usb_saves(self):
        try:
            server.app.require()
            with server.app.lock:return server.app.usb.public()
        except Exception as exc:return {'error':str(exc)}
    def choose_usb_drive(self):
        try:
            server.app.require()
            chosen=self.window.create_file_dialog(self.webview.FileDialog.FOLDER,allow_multiple=False)
            if not chosen:return {'canceled':True}
            path=chosen[0] if isinstance(chosen,(list,tuple)) else chosen
            with server.app.lock:
                server.app.usb.add_root(path)
                return server.app.usb.public()
        except Exception as exc:return {'error':str(exc)}
    def open_usb_save(self,key):
        try:
            with server.app.lock:server.app.decrypt_usb(key)
            return {'started':True}
        except Exception as exc:return {'error':str(exc)}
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
        # Cocoa Window.close() bypasses windowShouldClose_; run guards explicitly.
        if self.closing():
            self.close_preapproved=True;self.window.destroy()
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
        if self.close_preapproved:return True
        if server.app.running:
            self.window.create_confirmation_dialog('GarlicSaves is processing','Keep Workshop open until the operation finishes. Closing now could leave a remote job unfinished.')
            return False
        try:
            if self.window.evaluate_js('window.workshopDirty === true'):
                if not self.window.create_confirmation_dialog('Quit Workshop?','Unexported selections are kept only in memory. Quit and discard them?'):
                    self.reopen_update=False;return False
        except Exception:pass
        if self.update and self.update.view().get('ready') and (self.reopen_update or updater.automatic()) and not self.update_handoff:
            try:
                self.update.launch_installer(reopen=self.reopen_update)
                self.update_handoff=True
            except Exception as exc:
                self.reopen_update=False
                self.update.notify(str(exc),status='error')
                return False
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
    if '--apply-update' in sys.argv:
        path=Path(sys.argv[sys.argv.index('--apply-update')+1])
        try:updater.apply_plan(path)
        except Exception as exc:
            message=str(exc) if isinstance(exc,updater.UpdateError) else 'Update installation stopped. The prior app was retained.'
            updater.atomic_json(updater.root()/'last-install.json',{'status':'error','message':message})
            plan=updater.read_json(path);target=Path(plan.get('target',''))
            if plan.get('reopen') and target.is_dir() and target.name in (updater.NAME,updater.NAME+'.app'):
                import subprocess
                if sys.platform=='darwin':subprocess.Popen(['/usr/bin/open','-n',str(target)])
                else:subprocess.Popen([str(target/(updater.NAME+'.exe'))],cwd=target)
            raise SystemExit(1)
        return
    if '--update-smoke' in sys.argv:
        label=updater.platform_label();result=updater.latest(server.VERSION,label)
        report=json.dumps({'status':'ok','platform':label,'available':result['version'] if result else None})
        i=sys.argv.index('--update-smoke')
        if len(sys.argv)>i+1:Path(sys.argv[i+1]).write_text(report)
        else:print(report)
        return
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
    app_lock=updater.FileLock(updater.root()/'application.lock')
    if not app_lock.acquire():raise RuntimeError('Workshop is already running, or an update is installing. Try again shortly.')
    http,url=server.launch();threading.Thread(target=http.serve_forever,daemon=True).start()
    api=DesktopAPI(webview)
    window=webview.create_window('Dying Light 2 Workshop',url,js_api=api,width=1200,height=900,min_size=(850,650),background_color='#101713')
    api.window=window;window.events.closing+=api.closing;window.events.loaded+=api.initialize_updates
    def page(name):window.evaluate_js('page('+json.dumps(name)+')')
    def fit():window.evaluate_js("document.body.style.zoom='100%'")
    menu=[Menu('File',[MenuAction('Open Save',lambda:page('start')),MenuAction('Backups',api.open_backups),MenuSeparator(),MenuAction('Close',api.close_app)]),Menu('View',[MenuAction('Fit to Window',fit)]),Menu('Help',[MenuAction('User Guide',lambda:page('guide')),MenuAction('Check for Updates',lambda:(page('updates'),api.check_updates())),MenuAction('About Dying Light 2 Workshop',lambda:window.create_confirmation_dialog('Dying Light 2 Workshop '+server.VERSION,'Free experimental save editor. See the User Guide for tested features, restoration, credits and limitations.'))])]
    try:webview.start(menu=menu,debug=False)
    finally:api.update_stop.set();http.shutdown();app_lock.release()

if __name__=='__main__':
    try:main()
    except Exception as exc:
        if any(flag in sys.argv for flag in ('--self-test','--network-smoke','--update-smoke')):
            if sys.stderr:print(type(exc).__name__+': '+str(exc),file=sys.stderr)
            raise SystemExit(1)
        if sys.platform=='win32':
            import windows_runtime
            path=windows_runtime.startup_report(exc)
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,'Workshop could not start. Details: '+str(path),'Dying Light 2 Workshop',16)
        else:raise
