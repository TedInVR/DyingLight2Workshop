"""Credential-free GitHub updates for the installed Mac and Windows apps.
Downloaded applications are checked before a detached copy of the old app
waits for the editor to exit and replaces only the application/development dirs.
"""
import hashlib, json, os, platform, plistlib, re, shutil, stat, subprocess, sys, tempfile, threading, time, uuid, zipfile
from pathlib import Path, PurePosixPath
from urllib import request, error, parse
import backup_storage

REPO='TedInVR/DyingLight2Workshop'
NAME='Dying Light 2 Workshop'
APP_ID='local.ted.dl2workshop'
MAX_DOWNLOAD=128*1024*1024
MAX_EXPANDED=768*1024*1024
class UpdateError(ValueError):pass

def root():return backup_storage.folder().parent/'Updates'
def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
def read_json(path):
    try:
        value=json.loads(Path(path).read_text(encoding='utf-8'))
        return value if isinstance(value,dict) else {}
    except (ValueError,OSError):return {}
def automatic():return read_json(root()/'settings.json').get('automatic',True) is True
def set_automatic(enabled):atomic_json(root()/'settings.json',{'automatic':bool(enabled)})
def version(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d+\.\d+\.\d+',value):raise UpdateError('The update version is invalid.')
    return tuple(int(x) for x in value.split('.'))
def platform_label():
    if sys.platform=='darwin':return 'Mac-AppleSilicon' if platform.machine()=='arm64' else 'Mac-Intel'
    if sys.platform=='win32':return 'Windows-x64'
    raise UpdateError('Automatic installation requires the Mac or Windows desktop app.')
def bundle_name(label):return NAME+'.app' if label.startswith('Mac-') else NAME
def metadata_path(app,label):return Path(app)/('Contents/Resources/workshop-version.json' if label.startswith('Mac-') else 'workshop-version.json')
def installed_app():
    if not getattr(sys,'frozen',False):raise UpdateError('Run the installed desktop app to install updates. Source development copies are not replaced.')
    app=Path(sys.executable).resolve().parents[2] if sys.platform=='darwin' else Path(sys.executable).resolve().parent
    if app.name!=bundle_name(platform_label()):raise UpdateError('The application installation folder could not be identified.')
    if sys.platform=='darwin' and app.parent not in (Path('/Applications'),Path.home()/'Applications'):
        raise UpdateError('Install Workshop in Applications before using in-app updates.')
    return app

class FileLock:
    def __init__(self,path):self.path=Path(path);self.file=None
    def acquire(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);self.file=self.path.open('a+b')
        try:
            if sys.platform=='win32':
                import msvcrt
                self.file.seek(0);self.file.write(b'0');self.file.flush();self.file.seek(0);msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:self.file.close();self.file=None;return False
        return True
    def release(self):
        if self.file:
            if sys.platform=='win32':
                import msvcrt
                self.file.seek(0);msvcrt.locking(self.file.fileno(),msvcrt.LK_UNLCK,1)
            self.file.close();self.file=None
    def __enter__(self):
        if not self.acquire():raise UpdateError('Another update operation is already running. Try again shortly.')
        return self
    def __exit__(self,*args):self.release()

def allowed_url(url):
    p=parse.urlsplit(url)
    return p.scheme=='https' and p.hostname in ('api.github.com','github.com','release-assets.githubusercontent.com','objects.githubusercontent.com') and not p.username and not p.password and p.port in (None,443)
class Redirect(request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed_url(newurl):raise UpdateError('GitHub redirected the update outside the allowed HTTPS hosts.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def open_url(url):
    if not allowed_url(url):raise UpdateError('Invalid update URL.')
    import garlic_client
    try:
        opener=request.build_opener(Redirect(),request.HTTPSHandler(context=garlic_client.tls_context()))
        return opener.open(request.Request(url,headers={'User-Agent':'DyingLight2Workshop-Updater','Accept':'application/vnd.github+json' if 'api.github.com' in url else 'application/octet-stream'}),timeout=30)
    except error.HTTPError as exc:raise UpdateError('GitHub update request failed (HTTP '+str(exc.code)+'). Try again later.') from None
    except (error.URLError,OSError):raise UpdateError('Could not connect securely to GitHub for updates. Check your connection and retry.') from None

def release_manifest(releases,current,label):
    version(current)
    if not isinstance(releases,list):raise UpdateError('GitHub returned an unexpected update response.')
    found=[]
    for release in releases:
        if release.get('draft'):continue
        tag=release.get('tag_name','')
        if not re.fullmatch(r'v\d+\.\d+\.\d+',tag):continue
        candidate=tag[1:]
        if version(candidate)<=version(current):continue
        assets={a.get('name'):a for a in release.get('assets',[]) if a.get('state')=='uploaded'}
        # A release is offered only after all supported platform ZIPs are present.
        if any('DyingLight2Workshop-'+candidate+'-'+p+'.zip' not in assets for p in ('Mac-AppleSilicon','Mac-Intel','Windows-x64')):continue
        name='DyingLight2Workshop-'+candidate+'-'+label+'.zip';asset=assets.get(name)
        if not asset:continue
        url='https://github.com/'+REPO+'/releases/download/'+tag+'/'+name
        digest=asset.get('digest','')
        if asset.get('browser_download_url')!=url or not re.fullmatch(r'sha256:[0-9a-f]{64}',digest):raise UpdateError('The update is missing a trusted download checksum.')
        size=asset.get('size')
        if not isinstance(size,int) or not 0<size<=MAX_DOWNLOAD:raise UpdateError('Invalid update download size.')
        found.append(dict(version=candidate,label=label,name=name,url=url,sha256=digest[7:],size=size,notes=str(release.get('body',''))[:12000]))
    return max(found,key=lambda x:version(x['version'])) if found else None

def latest(current,label):
    with open_url('https://api.github.com/repos/'+REPO+'/releases?per_page=30') as response:
        raw=response.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise UpdateError('The update list exceeds its size limit.')
    try:return release_manifest(json.loads(raw),current,label)
    except (TypeError,KeyError,json.JSONDecodeError):raise UpdateError('The update list could not be read.') from None

def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def archive_for(manifest):return root()/('package-'+manifest['version']+'-'+manifest['label']+'.zip')
def download(manifest,notify):
    path=archive_for(manifest);path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_file() and path.stat().st_size==manifest['size'] and digest(path)==manifest['sha256']:return path
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.part');total=0;h=hashlib.sha256()
    try:
        with open_url(manifest['url']) as response,tmp.open('xb') as f:
            while True:
                chunk=response.read(256*1024)
                if not chunk:break
                total+=len(chunk)
                if total>manifest['size'] or total>MAX_DOWNLOAD:raise UpdateError('The update download exceeded the expected size.')
                h.update(chunk);f.write(chunk);notify('Downloading update… '+str(total*100//manifest['size'])+'%')
            f.flush();os.fsync(f.fileno())
        if total!=manifest['size'] or h.hexdigest()!=manifest['sha256']:raise UpdateError('The update checksum did not match. Nothing was installed.')
        os.replace(tmp,path);return path
    finally:tmp.unlink(missing_ok=True)

def extract(archive,destination):
    """Preserve Mac framework symlinks, but reject links outside the package."""
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist()
        if len(entries)>30000 or sum(x.file_size for x in entries)>MAX_EXPANDED:raise UpdateError('Expanded update exceeds its size limit.')
        seen=set();links={};regular=[]
        for entry in entries:
            name=entry.orig_filename;p=PurePosixPath(name)
            if not name or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name or any(ord(c)<32 for c in name) or entry.flag_bits&1:raise UpdateError('Unsafe update archive path.')
            if p.parts[0]=='__MACOSX':continue
            key=p.as_posix().casefold()
            if key in seen:raise UpdateError('Duplicate update paths.')
            seen.add(key)
            mode=entry.external_attr>>16
            if stat.S_ISLNK(mode):
                target=z.read(entry).decode('utf-8');tp=PurePosixPath(target)
                if tp.is_absolute() or '\\' in target or ':' in target or any(ord(c)<32 for c in target):raise UpdateError('Unsafe symbolic link in update.')
                resolved=(destination/p.as_posix()).parent.joinpath(target).resolve()
                if not resolved.is_relative_to(destination.resolve()):raise UpdateError('An update link escapes its package.')
                links[p.as_posix()]=target
            elif stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR):raise UpdateError('Unsupported archive file type.')
            else:regular.append((entry,p,mode))
        for name in [x[1].as_posix() for x in regular]+list(links):
            if any(parent.as_posix() in links for parent in PurePosixPath(name).parents if str(parent)!='.'):
                raise UpdateError('An update entry is nested beneath a symbolic link.')
        for entry,p,mode in regular:
            target=destination/p.as_posix()
            if entry.is_dir():target.mkdir(parents=True,exist_ok=True);continue
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(entry) as source,target.open('xb') as output:shutil.copyfileobj(source,output)
            if mode&0o111:target.chmod(0o755)
        for name,target in links.items():
            path=destination/name;path.parent.mkdir(parents=True,exist_ok=True);path.symlink_to(target)
        # Resolve link chains too, including cycles and chains escaping via another link.
        for name in links:
            try:resolved=(destination/name).resolve(strict=True)
            except (OSError,RuntimeError):raise UpdateError('Broken or cyclic update link.') from None
            if not resolved.is_relative_to(destination.resolve()):raise UpdateError('An update link escapes its package.')

def payload(extracted,manifest):
    label=manifest['label'];name=bundle_name(label)
    candidates=[p for p in Path(extracted).rglob(name) if p.is_dir() and p.name==name]
    if len(candidates)!=1:raise UpdateError('The update must contain exactly one application.')
    app=candidates[0];dev=app.parent/(NAME+' Development')
    if not dev.is_dir() or not (dev/'README.md').is_file() or not (dev/'USER_GUIDE.md').is_file():raise UpdateError('The update is missing its development files or guide.')
    meta=read_json(metadata_path(app,label))
    if meta!={'version':manifest['version'],'platform':label,'app_id':APP_ID}:raise UpdateError('The update application version or platform does not match.')
    binary=app/('Contents/MacOS/'+NAME if label.startswith('Mac-') else NAME+'.exe')
    if not binary.is_file():raise UpdateError('The updated application executable is missing.')
    if label.startswith('Mac-'):
        with (app/'Contents/Info.plist').open('rb') as f:info=plistlib.load(f)
        if info.get('CFBundleIdentifier')!=APP_ID or info.get('CFBundleShortVersionString')!=manifest['version']:raise UpdateError('The Mac application identity does not match.')
    return app,dev

def verify_application(app,label):
    if label.startswith('Mac-') and sys.platform=='darwin':
        result=subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(app)],capture_output=True,timeout=60)
        if result.returncode:raise UpdateError('The downloaded Mac application failed signature verification. Nothing was installed.')

def install_payload(source_app,source_dev,target):
    """Swap app and development directories together; roll both back on failure."""
    target=Path(target);source_app=Path(source_app);source_dev=Path(source_dev)
    if target.name not in (NAME,NAME+'.app') or target.is_symlink() or target.parent.is_symlink():raise UpdateError('Invalid application installation path.')
    target.parent.mkdir(parents=True,exist_ok=True)
    stamp=uuid.uuid4().hex
    incoming=target.parent/('.DL2W-new-'+stamp);incoming_dev=target.parent/('.DL2W-dev-new-'+stamp)
    old=target.parent/('.DL2W-old-'+stamp);dev=target.parent/(NAME+' Development');old_dev=target.parent/('.DL2W-dev-old-'+stamp)
    moved_old=False;moved_dev=False;installed=False;installed_dev=False
    try:
        shutil.copytree(source_app,incoming,symlinks=True);shutil.copytree(source_dev,incoming_dev,symlinks=True)
        if target.exists():os.replace(target,old);moved_old=True
        if dev.exists():os.replace(dev,old_dev);moved_dev=True
        os.replace(incoming,target);installed=True
        os.replace(incoming_dev,dev);installed_dev=True
    except Exception as exc:
        if installed_dev:shutil.rmtree(dev)
        if installed:shutil.rmtree(target)
        if moved_old:os.replace(old,target)
        if moved_dev:os.replace(old_dev,dev)
        raise UpdateError('Update installation failed; the prior app and development folder were restored. '+type(exc).__name__) from None
    finally:
        for p in (incoming,incoming_dev):
            if p.exists():shutil.rmtree(p)
    for p in (old,old_dev):
        if p.exists():shutil.rmtree(p,ignore_errors=True)

def parent_exited(pid):
    if sys.platform=='win32':
        import ctypes
        api=ctypes.WinDLL('kernel32',use_last_error=True)
        api.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];api.OpenProcess.restype=ctypes.c_void_p
        api.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];api.CloseHandle.argtypes=[ctypes.c_void_p]
        handle=api.OpenProcess(0x1000,False,pid)
        if not handle:return ctypes.get_last_error()==87
        try:
            result=ctypes.c_ulong()
            if not api.GetExitCodeProcess(handle,ctypes.byref(result)):return False
            return result.value!=259
        finally:api.CloseHandle(handle)
    try:os.kill(pid,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False

def apply_plan(path):
    path=Path(path).resolve()
    if path.parent!=root().resolve():raise UpdateError('The update plan is outside Workshop storage.')
    plan=read_json(path);manifest=plan.get('manifest',{});version(manifest.get('version'));label=platform_label()
    target=Path(plan.get('target',''));archive=archive_for(manifest)
    if manifest.get('label')!=label or target.name!=bundle_name(label) or not target.is_absolute():raise UpdateError('Invalid update installation plan.')
    if sys.platform=='darwin' and target.parent not in (Path('/Applications'),Path.home()/'Applications'):raise UpdateError('Updates must target Applications.')
    pid=plan.get('parent_pid')
    if not isinstance(pid,int) or pid<=0:raise UpdateError('Invalid editor process.')
    deadline=time.monotonic()+180
    while not parent_exited(pid):
        if time.monotonic()>deadline:raise UpdateError('The editor stayed open. The downloaded update is still queued.')
        time.sleep(0.25)
    with FileLock(root()/'application.lock'):
        if not archive.is_file() or digest(archive)!=manifest.get('sha256'):raise UpdateError('The queued update failed its checksum check.')
        with tempfile.TemporaryDirectory(prefix='install-',dir=root()) as temp:
            stage=Path(temp)/'package';extract(archive,stage);app,dev=payload(stage,manifest);verify_application(app,label)
            install_payload(app,dev,target)
        atomic_json(root()/'last-install.json',{'version':manifest['version'],'status':'installed','message':'Installed '+manifest['version']+'.','time':time.time()})
        (root()/'pending.json').unlink(missing_ok=True);path.unlink(missing_ok=True)
    if plan.get('reopen'):
        if sys.platform=='darwin':subprocess.Popen(['/usr/bin/open','-n',str(target)])
        else:subprocess.Popen([str(target/(NAME+'.exe'))],cwd=target)

class Controller:
    def __init__(self,current,on_state=lambda state:None):
        self.current=current;self.on_state=on_state;self.lock=threading.RLock();self.busy=False
        self.state={'status':'idle','message':'Updates are checked automatically every 15 minutes.','automatic':automatic(),'version':current,'ready':False}
        self.pending=read_json(root()/'pending.json')
        if self.pending and version(self.pending.get('version','0.0.0'))>version(current):
            archive=archive_for(self.pending)
            if archive.is_file() and digest(archive)==self.pending.get('sha256'):self.state.update(status='ready',message='Downloaded update '+self.pending['version']+' is ready to install.',version=self.pending['version'],ready=True)
        last=read_json(root()/'last-install.json')
        if last.get('status')=='error':self.state.update(status='error',message=last.get('message','The last update did not finish.'))
    def view(self):
        with self.lock:return dict(self.state,automatic=automatic(),busy=self.busy)
    def notify(self,message,**fields):
        with self.lock:self.state.update(message=message,**fields);state=self.view()
        self.on_state(state)
    def check(self,download_now=False):
        with self.lock:
            if self.busy:return self.view()
            self.busy=True
        try:
            with FileLock(root()/'download.lock'):
                self.notify('Checking GitHub for updates…',status='checking')
                manifest=latest(self.current,platform_label())
                if manifest is None:
                    self.pending={};(root()/'pending.json').unlink(missing_ok=True)
                    self.notify('You have the latest complete release ('+self.current+').',status='current',ready=False,version=self.current);return self.view()
                if not (automatic() or download_now):
                    self.notify('Update '+manifest['version']+' is available.',status='available',version=manifest['version'],notes=manifest['notes']);return self.view()
                self.notify('Downloading update '+manifest['version']+'…',status='downloading',version=manifest['version'],ready=False)
                archive=download(manifest,lambda message:self.notify(message))
                with tempfile.TemporaryDirectory(prefix='validate-',dir=root()) as temp:
                    stage=Path(temp)/'package';extract(archive,stage);app,_=payload(stage,manifest);verify_application(app,manifest['label'])
                atomic_json(root()/'pending.json',manifest);self.pending=manifest
                self.notify('Update '+manifest['version']+' is downloaded and verified. Choose Quit & Install Update, or it will install when you quit with automatic updates enabled.',status='ready',version=manifest['version'],ready=True,notes=manifest['notes'])
        except Exception as exc:self.notify(str(exc) if isinstance(exc,UpdateError) else 'The update check failed. Retry Check for Updates.',status='error')
        finally:
            with self.lock:self.busy=False
            self.on_state(self.view())
        return self.view()
    def launch_installer(self,reopen):
        if not self.state.get('ready') or not self.pending:raise UpdateError('No verified update is ready.')
        target=installed_app();label=platform_label()
        helper=root()/('helper-'+uuid.uuid4().hex)/target.name
        helper.parent.mkdir(parents=True,exist_ok=False)
        shutil.copytree(target,helper,symlinks=True)
        binary=helper/('Contents/MacOS/'+NAME if label.startswith('Mac-') else NAME+'.exe')
        plan=root()/('install-'+uuid.uuid4().hex+'.json')
        atomic_json(plan,{'manifest':self.pending,'target':str(target),'parent_pid':os.getpid(),'reopen':bool(reopen)})
        args=[str(binary),'--apply-update',str(plan)]
        kwargs={'cwd':str(helper.parent),'stdin':subprocess.DEVNULL,'stdout':subprocess.DEVNULL,'stderr':subprocess.DEVNULL}
        if sys.platform=='win32':kwargs['creationflags']=0x00000008|0x00000200
        else:kwargs['start_new_session']=True
        subprocess.Popen(args,**kwargs)
