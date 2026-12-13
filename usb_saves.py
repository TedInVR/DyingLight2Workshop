"""Bounded Dying Light 2 USB discovery; browser requests use opaque IDs."""
import hashlib,json,os,re,sys
from pathlib import Path
import backup_storage,ps4_backups
TITLE='CUSA12584'
class USBError(ValueError):pass

def mounted_roots():
    override=os.environ.get('DL2_WORKSHOP_SCAN_ROOTS')
    if override:
        value=json.loads(override)
        if not isinstance(value,list) or len(value)>64 or any(not isinstance(p,str) for p in value):raise USBError('Invalid scan roots.')
        return [Path(p) for p in value]
    if sys.platform=='darwin':
        try:return [p for p in Path('/Volumes').iterdir() if p.is_dir() and not p.is_symlink()]
        except OSError:return []
    if sys.platform=='win32':
        import ctypes
        from ctypes import wintypes
        api=ctypes.WinDLL('kernel32',use_last_error=True)
        api.GetLogicalDrives.restype=wintypes.DWORD
        api.GetDriveTypeW.argtypes=[wintypes.LPCWSTR];api.GetDriveTypeW.restype=wintypes.UINT
        mask=api.GetLogicalDrives()
        return [Path(chr(65+i)+':\\') for i in range(26) if mask&(1<<i) and api.GetDriveTypeW(chr(65+i)+':\\') in (2,3)]
    return []

def profile_names():
    base=backup_storage.folder().parent
    result={}
    for file in [base.parent/'Dead Island 2 Workshop'/'profile-names.json',base/'profile-names.json']:
        try:
            value=json.loads(file.read_text());value=value.get('profiles',value)
            for key,name in value.items():
                if re.fullmatch('[0-9a-fA-F]{16}',key) and isinstance(name,str) and 0<len(name.strip())<=64 and not any(ord(c)<32 for c in name):result[key.lower()]=name.strip()
        except (OSError,ValueError,TypeError,AttributeError):pass
    return result

def key_for(path):return hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:32]
def scan(extra_roots=()):
    result=[];seen=set();names=profile_names();warnings=[]
    for root in list(mounted_roots())+list(extra_roots):
        root=Path(root)
        if root.is_symlink() or not root.is_dir():continue
        savedata=root/'PS4'/'SAVEDATA'
        if (root/'PS4').is_symlink() or savedata.is_symlink():continue
        try:
            if not savedata.is_dir():continue
            for account in sorted(savedata.iterdir())[:512]:
                if account.is_symlink() or not account.is_dir() or not re.fullmatch('[0-9a-fA-F]{16}',account.name):continue
                game=account/TITLE
                if game.is_symlink() or not game.is_dir():continue
                data=game/'DATA';sealed=game/'DATA.bin'
                if data.is_symlink() or sealed.is_symlink() or not data.is_file() or not sealed.is_file():continue
                if not 0<data.stat().st_size<=128*1024*1024 or sealed.stat().st_size!=96:continue
                if not sealed.read_bytes().startswith(b'pfsSKKey'):continue
                key=key_for(data)
                if key in seen:continue
                seen.add(key)
                result.append(dict(key=key,drive_root=str(root),path=str(data),bin_path=str(sealed),account_id=account.name.lower(),title_id=TITLE,filename='DATA',drive=root.name or str(root),profile=names.get(account.name.lower(),'PlayStation profile ending '+account.name[-4:]),modified=data.stat().st_mtime))
        except OSError:warnings.append('Workshop could not read one of the connected drives. You can choose the USB drive manually.')
    return result,warnings

class Registry:
    def __init__(self):self.extra=[]
    def add_root(self,path):
        path=Path(path)
        if not path.is_dir() or path.is_symlink():raise USBError('Choose the USB drive itself.')
        if path not in self.extra:self.extra.append(path)
    def entries(self):return scan(self.extra)
    def public(self):
        entries,warnings=self.entries()
        return dict(saves=[{k:e[k] for k in ('key','drive','profile','modified')} for e in entries],warnings=warnings)
    def find(self,key):
        if not isinstance(key,str) or not re.fullmatch('[0-9a-f]{32}',key):raise USBError('Choose your save from the USB list.')
        entries,_=self.entries();entry=next((e for e in entries if e['key']==key),None)
        if not entry:raise USBError('Your USB save is no longer available. Reconnect the drive and try again.')
        expected=ps4_backups.target_folder(entry['drive_root'],entry['account_id'],entry['title_id'],'DATA')
        if expected.resolve()!=Path(entry['path']).parent.resolve():raise USBError('The USB save location changed. Refresh the list.')
        return entry
    def pair(self,key):
        entry=self.find(key)
        files={'DATA':ps4_backups.read_file(entry['path']),'DATA.bin':ps4_backups.read_file(entry['bin_path'])}
        if len(files['DATA.bin'])!=96 or not files['DATA.bin'].startswith(b'pfsSKKey'):raise USBError('That USB save is incomplete. Copy it from your PlayStation again.')
        return entry,files

def fingerprints(files):return {name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
