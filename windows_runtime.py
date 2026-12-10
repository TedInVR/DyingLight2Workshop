"""Windows runtime diagnostics; scoped to Workshop's own installation."""
import json,os,platform,sys,traceback
from pathlib import Path
import backup_storage

def unblock_bundled_assemblies(root=None):
    """Clear the download mark only on bundled managed/native DLL dependencies."""
    if sys.platform!='win32':return []
    root=Path(root or getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
    changed=[]
    for p in root.rglob('*.dll'):
        if p.is_symlink() or not p.is_file():continue
        try:
            Path(str(p)+':Zone.Identifier').unlink();changed.append(p.relative_to(root).as_posix())
        except FileNotFoundError:pass
        except OSError:pass # Preserve the real loader exception in the diagnostic log.
    return changed

def runtime_probe():
    if sys.platform=='win32':
        import clr # Exercise the actual pythonnet loader; the old self-test did not.
    return True

def startup_report(error):
    folder=backup_storage.folder().parent;folder.mkdir(parents=True,exist_ok=True)
    p=folder/'windows-startup.log'
    details={'os':platform.platform(),'architecture':platform.machine(),'python':sys.version,'frozen':bool(getattr(sys,'frozen',False)),'exception_type':type(error).__name__}
    # No save/credential/session objects are logged. The native traceback may contain install paths.
    p.write_text(json.dumps(details,indent=2)+'\n\n'+''.join(traceback.format_exception(type(error),error,error.__traceback__)),encoding='utf-8')
    return p
