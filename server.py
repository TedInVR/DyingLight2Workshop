"""Loopback-only desktop backend. No source-save overwrite endpoints."""
import argparse, base64, hashlib, json, os, re, secrets, struct, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
import backup_storage, credential_store
from save_editor import Save
import garlic_client as garlic

ROOT=Path(__file__).resolve().parent
VERSION='0.2.0'
MAX=128*1024*1024

class App:
    def __init__(self):
        self.lock=threading.RLock(); self.files={}; self.baselines={}; self.selected=None
        self.donor=None; self.output=None; self.report=None; self.undo=None
        self.complete=False; self.source_paths=set(); self.result=None
        self.running=False; self.message='Ready.'; self.error=None; self.started=None
        self.store=credential_store.default_store(); self.key=None
        self.terms=False
    def require(self):
        if not self.terms:raise ValueError('Accept the first-use experimental-app agreement to continue.')
    def view(self):
        with self.lock:
            return dict(version=VERSION,files=list(self.baselines),selected=self.selected,
                        summary=Save(self.baselines[self.selected]).summary() if self.selected else None,
                        donor=self.donor is not None,complete=self.complete,report=self.report,
                        running=self.running,message=self.message,error=self.error,
                        elapsed=int(time.monotonic()-self.started) if self.running else 0,
                        key_saved=bool(self.key),result=bool(self.result),terms=self.terms,
                        restoration=self.undo)
    def accept(self):
        self.terms=True
        folder=backup_storage.folder().parent;folder.mkdir(parents=True,exist_ok=True)
        (folder/'agreement-v1.txt').write_text('Accepted experimental save editing and optional GarlicSaves uploads.\n')
    def initialize(self):
        self.terms=(backup_storage.folder().parent/'agreement-v1.txt').exists()
        try:
            self.key=self.store.load()
            if not self.key:
                previous=credential_store.default_store(b'local.ted.di2workshop.garlicsaves').load()
                if previous:self.store.save(previous);self.key=previous
        except credential_store.CredentialError:
            self.message='Secure key unavailable. Allow credential-store access or enter your worker key in GarlicSaves.'
    def set_files(self,files,complete=False):
        candidates={n:v for n,v in files.items() if re.fullmatch(r'save_main_[0-9]+\.sav',PurePosixPath(n).name,re.I) or (not complete and b'EVersion::Patch' in v[:256])}
        if not candidates:raise ValueError('No recognized decrypted character files were found. Decrypt the PS4 container externally or use GarlicSaves first.')
        for raw in candidates.values():Save(raw)
        self.files=dict(files);self.baselines=candidates;self.selected=sorted(candidates)[0]
        self.complete=complete;self.output=None;self.report=None;self.undo=None;self.result=None;self.error=None
    def upload(self,items,kind='save'):
        self.require()
        if self.running:raise ValueError('Wait for the current service operation to finish.')
        files={}
        for item in items:
            name=item['name']
            if not isinstance(name,str) or name!=PurePosixPath(name).name or '\\' in name or ':' in name or any(ord(c)<32 for c in name):raise ValueError('Invalid filename.')
            raw=base64.b64decode(item['data'],validate=True)
            if len(raw)>MAX or sum(map(len,files.values()))+len(raw)>MAX:raise ValueError('Input exceeds 128 MB.')
            if name in files:raise ValueError('Duplicate filenames.')
            files[name]=raw
        if kind=='donor':
            if len(files)!=1:raise ValueError('Choose one decrypted donor save.')
            self.donor=Save(next(iter(files.values())));return
        if kind=='restore':
            if len(files)!=1:raise ValueError('Choose one restoration JSON file.')
            obj=json.loads(next(iter(files.values())))
            if obj.get('format')!='DL2W-restore-1' or not isinstance(obj.get('entries'),list):raise ValueError('This is not a Workshop restoration record.')
            self.undo=obj;return
        if len(files)==1 and next(iter(files)).lower().endswith('.zip'):
            unpacked=garlic.unpack(next(iter(files.values())))
            has_sfo=any(n.lower().endswith('sce_sys/param.sfo') for n in unpacked)
            if has_sfo:
                package=garlic.package_files(unpacked)
                account,title=garlic.package_identity(package)
                if title not in ('CUSA12584',):raise ValueError('This game region is not yet supported. Do not rename the title folder.')
                backup_storage.snapshot(garlic.make_zip(package),'opened','decrypted-package.zip')
                self.set_files(package,True)
            else:
                # External tools often return only the decrypted game-data files.
                # No SFO or API key is needed for local editing and raw export.
                backup_storage.snapshot(next(iter(files.values())),'opened','external-decrypted-files.zip')
                self.set_files(unpacked,False)
        else:
            for name,raw in files.items():
                Save(raw);backup_storage.snapshot(raw,'opened',name)
            self.set_files(files)
    def select(self,name):
        if self.running:raise ValueError('Wait for GarlicSaves to finish.')
        if name not in self.baselines:raise ValueError('Select a character from this package.')
        self.selected=name;self.output=None;self.report=None
    def preview(self,options):
        self.require()
        if self.running:raise ValueError('Wait for GarlicSaves to finish.')
        if not self.selected:raise ValueError('Open a decrypted save first.')
        self.output,self.report=Save(self.baselines[self.selected]).edit(options,self.donor)
        return self.report
    def export(self,kind):
        self.require()
        if self.running:raise ValueError('Wait for GarlicSaves to finish.')
        if kind=='result':
            if not self.result:raise ValueError('No verified encrypted result is available.')
            return 'Dying-Light-2-USB-Verified.zip',self.result
        if self.output is None:raise ValueError('Preview and validate your selected edits first.')
        if kind=='restore':return 'DL2W-Restore-'+PurePosixPath(self.selected).stem+'.json',json.dumps(Save(self.baselines[self.selected]).restoration(self.output),indent=2).encode()
        if kind=='package':
            if not self.complete:raise ValueError('This file lacks sce_sys metadata. Decrypt the original DATA pair through GarlicSaves or open a complete decrypted ZIP.')
            files=dict(self.files);files[self.selected]=self.output
            raw=garlic.make_zip(files);name='Dying-Light-2-Edited-Decrypted.zip'
        else:raw=self.output;name=PurePosixPath(self.selected).name
        snapshot=backup_storage.snapshot(raw,'exported',name)
        restoration=Save(self.baselines[self.selected]).restoration(self.output)
        garlic.write_new(Path(snapshot['path']).with_suffix('.restore.json'),json.dumps(restoration,indent=2).encode())
        return name,raw
    def start(self,task):
        self.require()
        if self.running:raise ValueError('A service operation is already running.')
        self.running=True;self.error=None;self.result=None;self.started=time.monotonic()
        def run():
            try:task()
            except Exception as exc:
                with self.lock:self.error=str(exc);self.message='Operation stopped. Original inputs and backups are unchanged.'
            finally:
                with self.lock:self.running=False
        threading.Thread(target=run,daemon=True).start()
    def notify(self,message):
        with self.lock:self.message=message
    def client(self):
        if not self.key:raise ValueError('Enter your GarlicSaves worker key first.')
        return garlic.Client(self.key)
    def decrypt(self,items):
        self.require()
        files={i['name']:base64.b64decode(i['data'],validate=True) for i in items}
        if set(files)!={'DATA','DATA.bin'}:raise ValueError('Select the matching DATA and DATA.bin files together.')
        garlic.validate_pair(files['DATA'],files['DATA.bin'])
        client=self.client()
        def task():
            backup_storage.snapshot(garlic.make_zip(files),'opened','Original-encrypted-DATA.zip')
            self.notify('Uploading DATA and DATA.bin for decryption…')
            job=client.submit('decrypt',list(files.items()))
            raw=client.result(job,self.notify)
            folder=backup_storage.folder().parent/'ServiceResults'/secrets.token_hex(12)
            garlic.write_new(folder/'Decrypted-Result.zip',raw)
            package=garlic.package_files(garlic.unpack(raw));_,title=garlic.package_identity(package)
            if title not in ('CUSA12584',):raise ValueError('The decrypted title is not a supported Dying Light 2 region.')
            with self.lock:self.set_files(package,True)
            self.notify('Decrypted package opened. Select the character to edit; all other package files will be preserved.')
        self.start(task)
    def encrypt(self):
        self.require()
        _,raw=self.export('package');files=garlic.package_files(garlic.unpack(raw))
        account,title=garlic.package_identity(files);client=self.client()
        folder=backup_storage.folder().parent/'ServiceResults'/secrets.token_hex(12)
        def task():
            folder.mkdir(parents=True,exist_ok=False)
            pair,_=garlic.verified_encrypt(client,files,account,title,'DATA',folder,self.notify)
            with self.lock:self.result=garlic.make_zip(pair)
            self.notify('Encrypted result verified by a fresh decryption: account, both character files, other game data and keystone match. Save the USB ZIP.')
        self.start(task)

app=App()
TOKEN=secrets.token_hex(32)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,data,ctype='application/json'):
        raw=json.dumps(data,allow_nan=False).encode() if ctype=='application/json' else data
        self.send_response(status);self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(raw)
    def valid_host(self):return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
    def do_GET(self):
        if not self.valid_host():self.reply(403,{'error':'Invalid host.'});return
        if self.path=='/':self.reply(200,(ROOT/'index.html').read_bytes().replace(b'__TOKEN__',TOKEN.encode()),'text/html; charset=utf-8')
        elif self.path=='/guide':self.reply(200,(ROOT/'User-Guide.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/state' and self.headers.get('X-Workshop-Token')==TOKEN:self.reply(200,app.view())
        else:self.reply(404,{'error':'Not found.'})
    def do_POST(self):
        if not self.valid_host() or self.headers.get('X-Workshop-Token')!=TOKEN:self.reply(403,{'error':'Invalid local session.'});return
        origin=self.headers.get('Origin')
        if origin and origin!='http://127.0.0.1:'+str(self.server.server_port):self.reply(403,{'error':'Invalid origin.'});return
        try:
            count=int(self.headers.get('Content-Length','0'))
            if not 0<count<MAX*4//3+1024*1024:raise ValueError('Invalid request size.')
            body=json.loads(self.rfile.read(count))
            with app.lock:
                if self.path=='/accept':app.accept();result={}
                elif self.path=='/upload':app.upload(body['files'],body.get('kind','save'));result={}
                elif self.path=='/select':app.select(body['name']);result={}
                elif self.path=='/preview':result=app.preview(body['options'])
                elif self.path=='/export':
                    name,raw=app.export(body.get('kind','save'));result=dict(name=name,data=base64.b64encode(raw).decode())
                elif self.path=='/key':
                    app.require()
                    if app.running:raise ValueError('Wait for the current operation to finish.')
                    key=garlic.Client(body['key']).key;app.store.save(key);app.key=key;result={}
                elif self.path=='/test':app.start(lambda:app.notify(app.client().test()['message']));result={}
                elif self.path=='/decrypt':app.decrypt(body['files']);result={}
                elif self.path=='/encrypt':app.encrypt();result={}
                else:raise ValueError('Unknown action.')
            self.reply(200,result)
        except (ValueError,KeyError,TypeError,OSError,struct.error) as exc:self.reply(400,{'error':str(exc)})

def launch(ready=None):
    app.initialize();http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    url='http://127.0.0.1:'+str(http.server_port)+'/'
    if ready:Path(ready).write_text(url)
    return http,url

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--ready-file');args=parser.parse_args()
    http,url=launch(args.ready_file)
    if not args.ready_file:webbrowser.open(url)
    http.serve_forever()
