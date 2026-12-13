"""Opt-in GarlicSaves API client. Credentials are stored privately in the operating system credential store."""
import hashlib,io,json,os,re,stat,struct,threading,time,uuid,zipfile,socket,ssl
from pathlib import Path,PurePosixPath
from urllib import request,error
import backup_storage
import credential_store
import ps4_backups

BASE='https://garlicsaves.com/api/v1'
LIMIT=128*1024*1024
class ServiceError(ValueError):pass

def tls_context():
    """Use bundled public roots; never rely on a build machine's CA path."""
    try:
        import certifi
        context=ssl.create_default_context(cafile=certifi.where())
    except (ImportError,OSError,ssl.SSLError):
        raise ServiceError('Workshop could not load its bundled HTTPS certificates. Reinstall the current app release. [TLS_CA_BUNDLE]') from None
    # Retain any additional OS/Python-configured roots where available.
    try:context.load_default_certs()
    except (OSError,ssl.SSLError):pass
    return context

def connection_error(exc):
    reason=exc.reason if isinstance(exc,error.URLError) else exc
    if isinstance(reason,ssl.SSLCertVerificationError):
        return ServiceError('The HTTPS certificate for GarlicSaves could not be verified. Your key was not authenticated. Install the current Workshop release; if this persists, check whether a VPN/proxy or security software is intercepting HTTPS. [TLS_CERTIFICATE]')
    if isinstance(reason,ssl.SSLError):
        return ServiceError('The secure HTTPS connection to GarlicSaves failed before authentication. Your key has not been rejected. [TLS_HANDSHAKE]')
    if isinstance(reason,socket.gaierror):
        return ServiceError('Could not resolve garlicsaves.com. Check your DNS/network or VPN connection, then retry. [DNS_LOOKUP]')
    if isinstance(reason,TimeoutError):
        return ServiceError('The connection to GarlicSaves timed out. The service or network may be busy; this does not establish whether your key is valid. [NETWORK_TIMEOUT]')
    if isinstance(reason,(ConnectionRefusedError,ConnectionResetError)):
        return ServiceError('The connection to GarlicSaves was refused or reset. Check service availability or your network/VPN, then retry. [NETWORK_CONNECTION]')
    return ServiceError('Could not reach the GarlicSaves HTTPS endpoint. Authentication was not confirmed. Check your network/VPN and retry. [NETWORK_UNREACHABLE]')

def public_tls_probe():
    """Connectivity only: sends no key, cookies, account data or save files."""
    opener=request.build_opener(NoRedirect(),request.HTTPSHandler(context=tls_context()))
    req=request.Request(BASE+'/jobs',headers={'User-Agent':'DyingLight2Workshop-ConnectivityCheck','Accept':'application/json'})
    try:
        with opener.open(req,timeout=30) as response:status=response.status
    except error.HTTPError as exc:
        status=exc.code;exc.close()
    except (error.URLError,TimeoutError,OSError) as exc:raise connection_error(exc) from None
    return {'status':'ok','https_response':status,'authenticated':False,'save_uploaded':False}

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ServiceError('GarlicSaves redirected the request. No credentials were forwarded. Please check service availability.')

def validate_pair(save,sealed):
    if not save or len(save)>LIMIT:raise ServiceError('The encrypted save is empty or larger than 128 MB.')
    if len(sealed)!=96 or not sealed.startswith(b'pfsSKKey'):raise ServiceError('Choose the matching 96-byte PS4 .bin key file.')

def unpack(raw):
    if len(raw)>LIMIT:raise ServiceError('Result ZIP exceeds 128 MB.')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if len(z.infolist())>2048:raise ServiceError('Too many files in result ZIP.')
            total=0;result={};seen=set()
            for entry in z.infolist():
                name=entry.orig_filename;p=PurePosixPath(name)
                if not name or '\\' in name or p.is_absolute() or '..' in p.parts or ':' in name or '\x00' in name or any(ord(c)<32 for c in name):raise ServiceError('Unsafe path in result ZIP.')
                if stat.S_ISLNK(entry.external_attr>>16) or entry.flag_bits&1:raise ServiceError('Links or encrypted entries are not supported in result ZIPs.')
                if entry.is_dir():continue
                normalized=p.as_posix();fold=normalized.casefold()
                if fold in seen:raise ServiceError('Duplicate file paths in result ZIP.')
                seen.add(fold);total+=entry.file_size
                if total>LIMIT:raise ServiceError('Expanded result exceeds 128 MB.')
                result[normalized]=z.read(entry)
            if not result:raise ServiceError('The result ZIP contains no files.')
            return result
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as e:raise ServiceError('GarlicSaves returned an unreadable ZIP.') from e

def make_zip(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,value in files.items():z.writestr(name,value)
    return out.getvalue()

def write_new(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def package_files(files):
    names=[n for n,v in files.items() if n.endswith('sce_sys/param.sfo') and v.startswith(b'\0PSF')]
    if len(names)!=1:raise ServiceError('Choose a ZIP containing exactly one complete decrypted save with sce_sys/param.sfo.')
    prefix=names[0][:-len('sce_sys/param.sfo')]
    if any(not n.startswith(prefix) for n in files):raise ServiceError('The ZIP contains files outside the selected save folder.')
    return {n[len(prefix):]:v for n,v in files.items()}

def package_identity(files):
    raw=files['sce_sys/param.sfo']
    try:
        magic,version,keys,data,count=struct.unpack_from('<4sIIII',raw)
        if magic!=b'\0PSF' or not 0<count<=256 or not 20+16*count<=keys<=data<=len(raw):raise ValueError()
        fields={}
        for i in range(count):
            k,fmt,length,maximum,offset=struct.unpack_from('<HHIII',raw,20+16*i)
            start=keys+k;end=raw.index(b'\0',start,data)
            if start<keys or length>maximum or data+offset+length>len(raw):raise ValueError()
            name=raw[start:end].decode('ascii');fields[name]=raw[data+offset:data+offset+length]
        actual_title=fields['TITLE_ID'].rstrip(b'\0').decode('ascii')
        aid=fields['ACCOUNT_ID']
        if len(aid)!=8:raise ValueError()
        actual_account=f'{int.from_bytes(aid,"little"):016x}'
    except (ValueError,KeyError,struct.error,UnicodeError):raise ServiceError('The decrypted param.sfo account/game metadata could not be validated. The result ZIP is retained for inspection.') from None
    return actual_account,actual_title

def validate_identity(files,account,title):
    if package_identity(files)!=(account,title):raise ServiceError('The decrypted metadata identifies a different PSN account or game. The result ZIP is retained; Workshop did not open or re-encrypt it.')

def verified_encrypt(client,files,account,title,savename,folder,message):
    """Inspect the actual encrypted result through a fresh decrypt job before release.

    Some service workers reverse the account bytes. Retry only that exact,
    observed mismatch with the wire value reversed; never trust a folder name
    as proof of ownership. Both attempts must preserve the submitted game data.
    """
    package=make_zip(files)
    wire_account=account
    expected={n:v for n,v in files.items() if not n.lower().startswith('sce_sys/')}
    for attempt in (1,2):
        message('Uploading the validated save for re-encryption…' if attempt==1 else 'Correcting the service account byte order and re-encrypting…')
        job=client.submit('encrypt',[('decrypted_save.zip',package)],wire_account)
        write_new(folder/('encrypt-job.json' if attempt==1 else 'encrypt-retry-job.json'),json.dumps({'job_id':job,'account_id':account,'wire_account_id':wire_account,'title_id':title}).encode())
        result=client.result(job,message)
        write_new(folder/('Encrypted-Attempt-'+str(attempt)+'.zip'),result)
        pair=encrypted_files(unpack(result),account,title,savename)
        message('Verifying the encrypted result: checking the PSN account and saved edits…')
        check_job=client.submit('decrypt',[(PurePosixPath(n).name,v) for n,v in pair.items()])
        write_new(folder/('verification-job-'+str(attempt)+'.json'),json.dumps({'job_id':check_job,'encrypt_job_id':job}).encode())
        check=client.result(check_job,message)
        write_new(folder/('Verification-Decrypted-'+str(attempt)+'.zip'),check)
        checked=package_files(unpack(check))
        actual_account,actual_title=package_identity(checked)
        actual={n:v for n,v in checked.items() if not n.lower().startswith('sce_sys/')}
        if actual!=expected or checked.get('sce_sys/keystone')!=files.get('sce_sys/keystone'):
            raise ServiceError('The encrypted result did not preserve the submitted game data or keystone. Diagnostic results were retained; no USB-ready save was released.')
        if actual_title!=title:raise ServiceError('The encrypted result identifies a different game. Diagnostic results were retained; no USB-ready save was released.')
        if actual_account==account:
            write_new(folder/'Encrypted-Result.zip',result)
            write_new(folder/'Ownership-Verified.json',json.dumps({'account_id':account,'title_id':title,'encrypt_job_id':job,'verification_job_id':check_job,'package_sha256':hashlib.sha256(package).hexdigest(),'account_byte_order_corrected':attempt==2}).encode())
            return pair,job
        reversed_account=bytes.fromhex(account)[::-1].hex()
        if attempt==1 and actual_account==reversed_account:
            wire_account=reversed_account
            continue
        raise ServiceError('The encrypted result belongs to a different PSN account. Diagnostic results were retained; no USB-ready save was released.')

def encrypted_files(files,account,title,savename='DATA'):
    found=[n for n in files if PurePosixPath(n).name==savename]
    if len(found)!=1 or found[0]+'.bin' not in files:raise ServiceError('The encrypted result did not contain one matching PS4 save pair. The ZIP has been kept for inspection.')
    name=found[0];parts=PurePosixPath(name).parts
    if 'SAVEDATA' in parts:
        i=parts.index('SAVEDATA')
        if len(parts)<=i+2 or parts[i+1].lower()!=account or parts[i+2]!=title:raise ServiceError('The result folder identifies a different account or game. Workshop did not prepare it for USB copying.')
    validate_pair(files[name],files[name+'.bin'])
    base='PS4/SAVEDATA/'+account+'/'+title+'/'
    return {base+savename:files[name],base+savename+'.bin':files[name+'.bin']}

def free_queue_closed(raw):
    # Inspect bounded error text only to select a fixed message; never echo it.
    text=raw.decode('utf-8','ignore').lower()
    if re.search(r'(not|no longer)\s+(?:currently\s+)?closed',text):return False
    return bool(re.search(r'free.{0,50}(queue|submissions?).{0,100}(closed|disabled|paused|suspended)',text))

class Client:
    def __init__(self,key):
        if not isinstance(key,str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,256}',key.strip()):raise ServiceError('Enter the worker key issued by GarlicSaves.')
        self.key=key.strip();self.opener=request.build_opener(NoRedirect(),request.HTTPSHandler(context=tls_context()))
    def call(self,path,data=None,ctype=None,binary=False):
        if not re.fullmatch(r'/jobs(?:/[A-Za-z0-9_-]{1,100}(?:/result)?)?',path):raise ServiceError('Invalid service endpoint.')
        headers={'X-Worker-Key':self.key,'Accept':'application/zip' if binary else 'application/json','User-Agent':'DyingLight2Workshop'}
        if ctype:headers['Content-Type']=ctype
        req=request.Request(BASE+path,data=data,headers=headers)
        try:
            with self.opener.open(req,timeout=60) as response:
                raw=response.read((LIMIT if binary else 1024*1024)+1)
                if len(raw)>(LIMIT if binary else 1024*1024):raise ServiceError('Service response exceeds the size limit.')
                return raw if binary else json.loads(raw)
        except error.HTTPError as e:
            try:body=e.read(16384)
            except (OSError,ValueError,AttributeError):body=b''
            if free_queue_closed(body):raise ServiceError('GarlicSaves says its free queue is closed. Try again later, or open a file already decrypted with Save Wizard or another tool. Your key has not been confirmed or rejected by this response. [FREE_QUEUE_CLOSED]') from None
            if 500<=e.code<=599:raise ServiceError('GarlicSaves could not complete this request because its server returned an error. If you submitted a save, check its job on the website before trying again. This response does not confirm or reject your key. [SERVICE_HTTP_'+str(e.code)+']') from None
            if e.code==401:raise ServiceError('GarlicSaves rejected this worker key. Check the key and that it is active.') from None
            if e.code==403:raise ServiceError('GarlicSaves denied access. Check your worker key. If it is valid, ask GarlicSaves administrators to enable general save-job API access for this key.') from None
            if e.code==429:raise ServiceError('GarlicSaves is busy or rate-limiting requests. Please try later.') from None
            raise ServiceError('GarlicSaves returned HTTP '+str(e.code)+'. Check the job on the GarlicSaves website.') from None
        except (error.URLError,TimeoutError,OSError) as exc:raise connection_error(exc) from None
        except (ValueError,UnicodeError):raise ServiceError('GarlicSaves returned an unexpected response.') from None
    def test(self):
        value=self.call('/jobs')
        if not isinstance(value,list):raise ServiceError('Unexpected connection-test response.')
        return {'message':'Connected to GarlicSaves. The worker key was accepted. No save files were sent. This connection test does not confirm permission to submit jobs; new keys may need general save-job API access enabled by GarlicSaves administrators.'}
    def submit(self,operation,files,account=None):
        boundary='Workshop'+uuid.uuid4().hex;chunks=[]
        fields={'operation':operation}
        if operation=='decrypt':fields['include_sce_sys']='true'
        elif operation in ('encrypt','resign'):fields['account_id']=account
        else:raise ServiceError('Unsupported operation.')
        for name,value in fields.items():chunks.append(('--'+boundary+'\r\nContent-Disposition: form-data; name="'+name+'"\r\n\r\n'+str(value)+'\r\n').encode())
        for name,raw in files:
            if not re.fullmatch(r'[A-Za-z0-9._ -]+',name):raise ServiceError('Invalid upload filename.')
            chunks.extend([('--'+boundary+'\r\nContent-Disposition: form-data; name="files"; filename="'+name+'"\r\nContent-Type: application/octet-stream\r\n\r\n').encode(),raw,b'\r\n'])
        chunks.append(('--'+boundary+'--\r\n').encode());data=b''.join(chunks)
        if len(data)>LIMIT+1048576:raise ServiceError('Upload exceeds the size limit.')
        result=self.call('/jobs',data,'multipart/form-data; boundary='+boundary)
        job=result.get('job_id') if isinstance(result,dict) else None
        if not isinstance(job,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',job):raise ServiceError('GarlicSaves did not return a valid job ID. Check the website before retrying.')
        return job
    def result(self,job,progress):
        started=time.monotonic();deadline=started+1800
        while True:
            value=self.call('/jobs/'+job);state=value.get('status') if isinstance(value,dict) else None
            if state=='done':return self.call('/jobs/'+job+'/result',binary=True)
            if state=='failed':raise ServiceError('GarlicSaves reported that the job failed. View its details on the GarlicSaves website. Job: '+job)
            if state not in ('queued','running'):raise ServiceError('Unexpected job status. Check GarlicSaves. Job: '+job)
            elapsed=max(0,int(time.monotonic()-started));duration=str(elapsed//60)+'m '+str(elapsed%60)+'s'
            message=('Waiting in GarlicSaves queue; decryption/processing has not started.' if state=='queued' else 'GarlicSaves is processing your save.')
            progress(message+' Waited '+duration+'. Last server response: '+time.strftime('%H:%M:%S')+'. Keep Workshop open. Job: '+job)
            if time.monotonic()>=deadline:raise ServiceError('Stopped waiting after 30 minutes. The remote job may still finish; check GarlicSaves before retrying. Job: '+job)
            time.sleep(5)

