"""Public tests synthesize all save records; no player saves or keys are fixtures."""
import base64, copy, io, json, os, socket, ssl, struct, tempfile, threading, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from urllib import request, error
from save_editor import Save, FormatError, encode, record
import garlic_client as garlic
import server

class CredentialLifecycleTests(unittest.TestCase):
    def test_launch_does_not_read_keychain_and_first_online_use_caches_key(self):
        from unittest.mock import Mock
        app=server.App();app.store=Mock();app.store.load.return_value='synthetic-worker-key'
        app.initialize();app.store.load.assert_not_called()
        app.client();app.client();app.store.load.assert_called_once()
        self.assertTrue(app.key_checked)
    def test_loopback_server_startup_does_not_resolve_dns(self):
        with patch('socket.getfqdn',side_effect=AssertionError('No reverse DNS for loopback')):
            http=server.LoopbackServer(('127.0.0.1',0),server.Handler)
            try:self.assertGreater(http.server_port,0)
            finally:http.server_close()
    def test_mac_reads_secret_without_requesting_item_access(self):
        from unittest.mock import Mock
        import credential_store
        store=credential_store.MacStore.__new__(credential_store.MacStore)
        store.find=Mock(return_value=('synthetic',None))
        self.assertEqual(store.load(),'synthetic')
        store.find.assert_called_once_with(item_ref=False)
    def test_mac_save_looks_up_item_without_reading_old_secret(self):
        from unittest.mock import Mock
        import credential_store
        store=credential_store.MacStore.__new__(credential_store.MacStore)
        store.find=Mock(return_value=(None,123));store.sec=Mock();store.cf=Mock()
        store.sec.SecKeychainItemModifyAttributesAndData.return_value=0
        store.save('synthetic');store.find.assert_called_once_with(read=False)

def component(definitions,objects):
    defs=[]
    for ident,(name,fields) in enumerate(definitions):
        p=struct.pack('<QI',ident,0)+encode(name,12)+struct.pack('<I',len(fields))+b''.join(encode(n,12)+struct.pack('<H',c) for n,c in fields)
        defs.append(b'SGDd'+struct.pack('<II',1,len(p))+p)
    d=b''.join(defs);parts=[]
    for ident,typ,values,tail in objects:
        fields=definitions[typ][1]
        payload=b''.join(encode(values[n],c) for n,c in fields if n in values)+tail
        parts.append(record(ident,typ,payload))
    o=b''.join(parts)
    chunk=b'SGDD'+struct.pack('<II',1,len(d))+d+b'SGDm'+struct.pack('<IIQ',1,8,objects[0][0])+b'SGDS'+struct.pack('<II',1,len(o))+o
    inner=struct.pack('<II',2,len(chunk)+5)+b'\1'+struct.pack('<I',len(chunk))+chunk+struct.pack('<II',3,1)+b'\0'
    return struct.pack('<II',1,len(inner))+inner

def fixture(broom=False):
    sd=[('Savegame::SkillsState',[('m_Skills',86),('m_Buffs',86),('m_TimedBuffs',86),('m_EmbeddedElements',25)]),('Skills::SkillInstance',[('m_NameId',12),('m_SkillLevel',3),('m_SkillSlot',2),('m_LearnMethod',20)]),('Buffs::BuffInstance',[('m_NameId',12),('m_StackCount',3)])]
    names=['height_jump','AntizinCapacityUpgradeHealth','AntizinCapacityUpgradeStamina']
    so=[(1,0,dict(m_Skills=[10,11,12],m_Buffs=[20,21,22],m_TimedBuffs=[]),b'OPAQUE-ROOT-TAIL')]
    for n,name in enumerate(names):
        so.append((10+n,1,dict(m_NameId=name,m_SkillLevel=1,m_SkillSlot=0,m_LearnMethod={'value':0,'name':'Learned'}),b''))
        so.append((20+n,2,dict(m_NameId=name+'_skill',m_StackCount=1),b''))
    hd=[('Savegame::HealthState',[('m_Health',9),('m_AntizinLevel',9),('m_EmbeddedElements',25)])]
    ho=[(1,0,dict(m_Health=85.,m_AntizinLevel=1.37),b'HEALTH-OPAQUE')]
    pd=[('Savegame::ProgressionState::Bucket',[('m_Type',20),('m_Level',6),('m_Points',8)])]
    po=[(i,0,dict(m_Type={'value':i,'name':name},m_Level=3,m_Points=4000),b'') for i,name in [(1,'Combat'),(2,'Traversal')]]
    inv=[('Savegame::Inventory::Group',[('m_Type',20),('m_ItemContainers',86),('m_Collectables',86),('m_Cash',5),('m_Antizin',9)]),('Savegame::Inventory::ItemContainer',[('m_Type',20),('m_SubType',20),('m_Items',86)]),('Savegame::Inventory::Item',[('m_Id',85),('m_Count',5),('m_Condition',9)]),('Savegame::Inventory::ItemId',[('m_NameId',12),('m_Id',5)])]
    io=[(1,0,dict(m_Type={'value':0,'name':'Main'},m_ItemContainers=[10],m_Collectables=[],m_Cash=47,m_Antizin=0.),b''),(10,1,dict(m_Type={'value':4,'name':'Main'},m_SubType={'value':2,'name':'Equipment'},m_Items=[30] if broom else []),b'')]
    if broom:io += [(30,2,dict(m_Id=31,m_Count=1,m_Condition=25.),b''),(31,3,dict(m_NameId='EasterEgg_Broom',m_Id=123),b'')]
    # Target contains the same item schemas even when it has no items.
    raw=b'EVersion::Patch30_v141'.ljust(42,b'\0')+b'PH\0\0\0\0'+b'\0'*4
    raw+=component(sd,so)+component(hd,ho)+component(pd,po)+component(inv,io)
    raw=raw[:48]+struct.pack('<I',len(raw)-52)+raw[52:]
    return raw

def sfo(account='1122334455667788',title='CUSA12584'):
    fields=[('ACCOUNT_ID',bytes.fromhex(account)[::-1]),('TITLE_ID',title.encode()+b'\0')]
    keys=b'';data=b'';entries=[]
    for name,value in fields:
        entries.append(struct.pack('<HHIII',len(keys),0,len(value),len(value),len(data)))
        keys+=name.encode()+b'\0';data+=value
    offset=20+16*len(fields)
    return struct.pack('<4sIIII',b'\0PSF',0x101,offset,offset+len(keys),len(fields))+b''.join(entries)+keys+data

class WriterTests(unittest.TestCase):
    def setUp(self):self.raw=fixture();self.save=Save(self.raw)
    def test_no_edit_and_unknown_tails(self):
        out,_=self.save.edit({});self.assertEqual(out,self.raw)
        self.assertIn(b'OPAQUE-ROOT-TAIL',out)
    def test_stat_changes_and_exact_restoration(self):
        opts=dict(health=True,stamina=True,jump=True,immunity=True,combat_levels=1,parkour_levels=1,inhibitors=3)
        out,report=self.save.edit(opts);check=Save(out)
        self.assertEqual(check.summary()['buffs']['height_jump_skill'],255)
        self.assertEqual(check.summary()['skills']['AntizinCapacityUpgradeStamina'],1169)
        self.assertEqual(check.summary()['health']['m_Health'],85.)
        self.assertIn(b'OPAQUE-ROOT-TAIL',out);self.assertIn(b'HEALTH-OPAQUE',out)
        entries=self.save.restoration(out)['entries'];restored,_=check.edit({'restore':entries})
        self.assertEqual(restored,self.raw)
        self.assertEqual(self.save.raw,self.raw)
    def test_broom_closure_and_glider_addition(self):
        out,_=self.save.edit(dict(broom=True,paraglider=True),Save(fixture(True)))
        check=Save(out)
        self.assertTrue(check.summary()['broom'])
        self.assertEqual(check.summary()['skills']['Paraglider'],1)
        self.assertEqual(check.summary()['buffs']['Paraglider_skill'],1)
        self.assertEqual(check.summary()['cash'],47)
        with self.assertRaisesRegex(FormatError,'already has'):check.edit({'broom':True},Save(fixture(True)))
    def test_guards(self):
        for opts in ({'combat_levels':24},{'inhibitors':127},{'random':1},{'broom':True},{'restore':[{'field':'arbitrary'}]}):
            with self.assertRaises(ValueError):self.save.edit(opts)
        old=Save(self.raw.replace(b'Patch30_v141',b'Patch28_v138'))
        with self.assertRaisesRegex(FormatError,'Writing'):old.edit({'jump':True})
        broken=self.raw.replace(b'SGDs',b'FAIL',1)
        with self.assertRaises(FormatError):Save(broken)
    def test_restore_conflict_rejected(self):
        out,_=self.save.edit({'stamina':True})
        with self.assertRaisesRegex(FormatError,'Uncheck'):Save(out).edit({'stamina':True,'restore':self.save.restoration(out)['entries']})

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{'DL2_WORKSHOP_BACKUP_DIR':self.temp.name+'/Backups'});self.env.start();self.addCleanup(self.env.stop)
        self.files={'sce_sys/param.sfo':sfo(),'sce_sys/keystone':b'synthetic','save_main_0.sav':fixture(True),'save_main_1.sav':fixture(),'other.dat':b'untouched'}
    def test_only_selected_character_changes(self):
        a=server.App();a.terms=True;a.set_files(self.files,True);a.select('save_main_1.sav');a.preview({'stamina':True})
        name,raw=a.export('package');result=garlic.unpack(raw)
        for n,v in self.files.items():
            if n!='save_main_1.sav':self.assertEqual(result[n],v)
        self.assertNotEqual(result['save_main_1.sav'],self.files['save_main_1.sav'])
        self.assertEqual(a.files,self.files)
    def test_external_data_zip_and_extensionless_file_need_no_key(self):
        for files in [dict(name='DATA-decrypted',data=base64.b64encode(fixture()).decode()),dict(name='external.zip',data=base64.b64encode(garlic.make_zip({'decrypted/save_main_1.sav':fixture(),'readme.txt':b'external tool'})).decode())]:
            a=server.App();a.terms=True
            with patch.object(garlic,'Client',side_effect=AssertionError('Offline editing must not create a service client')):
                a.upload([files]);a.preview({'stamina':True});name,raw=a.export('save')
                self.assertEqual(Save(raw).summary()['buffs']['AntizinCapacityUpgradeStamina_skill'],1169)
            self.assertIsNone(a.key);self.assertFalse(a.complete)
            with self.assertRaisesRegex(ValueError,'lacks sce_sys'):a.export('package')
    def test_renamed_export_and_automatic_restore_record(self):
        a=server.App();a.terms=True
        a.set_files({'save_main_1_BROOM_TEST.sav':fixture()})
        a.preview({'stamina':True});a.export('save')
        records=list(Path(self.temp.name).rglob('*.restore.json'))
        self.assertEqual(len(records),1)
        self.assertEqual(len(json.loads(records[0].read_text())['entries']),2)
    def test_standalone_and_agreement_guards(self):
        a=server.App();a.set_files({'save_main_1.sav':fixture()})
        with self.assertRaisesRegex(ValueError,'agreement'):a.preview({'jump':True})
        a.terms=True;a.preview({})
        with self.assertRaisesRegex(ValueError,'lacks sce_sys'):a.export('package')
    def test_verified_encryption_and_mismatch(self):
        files=self.files;client=MockClient(files)
        folder=Path(self.temp.name)/'results';folder.mkdir()
        pair,_=garlic.verified_encrypt(client,files,'1122334455667788','CUSA12584','DATA',folder,lambda _:None)
        self.assertEqual(set(pair),{'PS4/SAVEDATA/1122334455667788/CUSA12584/DATA','PS4/SAVEDATA/1122334455667788/CUSA12584/DATA.bin'})
        self.assertEqual(client.ops,['encrypt','decrypt'])
        folder=Path(self.temp.name)/'bad';folder.mkdir();client=MockClient(dict(files,**{'other.dat':b'changed'}))
        with self.assertRaisesRegex(ValueError,'preserve'):garlic.verified_encrypt(client,files,'1122334455667788','CUSA12584','DATA',folder,lambda _:None)
    def test_unsafe_zip_and_missing_metadata(self):
        raw=garlic.make_zip({'../escape':b'no'})
        with self.assertRaisesRegex(ValueError,'Unsafe'):garlic.unpack(raw)
        with self.assertRaises(ValueError):garlic.package_files({'save_main_1.sav':fixture()})
    def test_local_http_token_and_origin(self):
        http=server.LoopbackServer(('127.0.0.1',0),server.Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start();self.addCleanup(http.server_close);self.addCleanup(http.shutdown)
        url='http://127.0.0.1:'+str(http.server_port)
        with request.urlopen(url) as response:
            self.assertNotIn("'unsafe-eval'",response.headers['Content-Security-Policy'])
        with patch.object(server,'DESKTOP',True):
            with request.urlopen(url) as response:
                policy=response.headers['Content-Security-Policy']
                self.assertIn("'unsafe-eval'",policy)
                self.assertIn("connect-src 'self'",policy)
                self.assertIn("object-src 'none'",policy)
        with self.assertRaises(error.HTTPError):request.urlopen(url+'/state')
        req=request.Request(url+'/state',headers={'X-Workshop-Token':server.TOKEN})
        self.assertIn('version',json.load(request.urlopen(req)))
        req=request.Request(url+'/accept',data=b'{}',headers={'X-Workshop-Token':server.TOKEN,'Origin':'https://example.org'})
        with self.assertRaises(error.HTTPError):request.urlopen(req)

class ConnectionTests(unittest.TestCase):
    def test_bundled_roots_ignore_missing_default_path_and_keep_verification(self):
        with patch.dict(os.environ,{'SSL_CERT_FILE':'/nonexistent/workshop-test-ca.pem','SSL_CERT_DIR':'/nonexistent/workshop-test-ca-dir'}):
            context=garlic.tls_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
        self.assertGreater(context.cert_store_stats()['x509_ca'],0)
    def test_client_uses_explicit_https_context_and_safe_diagnostics(self):
        for reason,code in [(ssl.SSLCertVerificationError(1,'synthetic failure'),'TLS_CERTIFICATE'),(ssl.SSLError(1,'synthetic failure'),'TLS_HANDSHAKE'),(socket.gaierror(-2,'synthetic failure'),'DNS_LOOKUP'),(TimeoutError(),'NETWORK_TIMEOUT'),(ConnectionResetError(),'NETWORK_CONNECTION'),(OSError('proxy-user:synthetic-secret@example'),'NETWORK_UNREACHABLE')]:
            with self.subTest(code=code), patch.object(garlic.request,'build_opener') as build:
                client=garlic.Client('synthetic-worker-key-0001')
                https=[h for h in build.call_args.args if isinstance(h,request.HTTPSHandler)]
                self.assertEqual(len(https),1)
                self.assertTrue(https[0]._context.check_hostname)
                build.return_value.open.side_effect=error.URLError(reason)
                with self.assertRaises(garlic.ServiceError) as caught:client.test()
                message=str(caught.exception)
                self.assertIn(code,message)
                for secret in ['synthetic-worker-key-0001','synthetic-secret','proxy-user']:self.assertNotIn(secret,message)
    def test_public_probe_has_no_key_or_upload(self):
        with patch.object(garlic.request,'build_opener') as build:
            build.return_value.open.side_effect=error.HTTPError(garlic.BASE+'/jobs',401,'Unauthorized',{},None)
            result=garlic.public_tls_probe()
            req=build.return_value.open.call_args.args[0]
            self.assertEqual(req.get_method(),'GET');self.assertIsNone(req.data)
            self.assertFalse(req.has_header('X-worker-key'));self.assertFalse(req.has_header('Cookie'))
            self.assertEqual(result['https_response'],401)
            self.assertFalse(result['authenticated']);self.assertFalse(result['save_uploaded'])
    def test_service_errors_distinguish_queue_closure_from_general_server_failure(self):
        import io
        for status,body,expected in [(503,b'{"detail":"Free submissions are closed until further notice."}','FREE_QUEUE_CLOSED'),(500,b'{"error":"synthetic internal failure with synthetic-secret"}','SERVICE_HTTP_500'),(403,b'{"error":"general save API access disabled"}','denied access')]:
            with self.subTest(status=status),patch.object(garlic.request,'build_opener') as build:
                client=garlic.Client('synthetic-worker-key-0001')
                build.return_value.open.side_effect=error.HTTPError(garlic.BASE+'/jobs',status,'synthetic',{},io.BytesIO(body))
                with self.assertRaises(garlic.ServiceError) as caught:client.test()
                self.assertIn(expected,str(caught.exception));self.assertNotIn('synthetic-secret',str(caught.exception))
        self.assertFalse(garlic.free_queue_closed(b'Free queue is not closed.'))
    def test_http_auth_rejection_is_distinct_from_connection_failure(self):
        with patch.object(garlic.request,'build_opener') as build:
            client=garlic.Client('synthetic-worker-key-0001')
            build.return_value.open.side_effect=error.HTTPError(garlic.BASE+'/jobs',401,'Unauthorized',{},None)
            with self.assertRaisesRegex(garlic.ServiceError,'rejected this worker key'):client.test()


class MockClient:
    def __init__(self,files):self.files=files;self.ops=[]
    def submit(self,op,files,account=None):self.ops.append(op);return op
    def result(self,job,progress):
        if job=='encrypt':return garlic.make_zip({'DATA':b'synthetic-encrypted','DATA.bin':b'pfsSKKey'+bytes(88)})
        return garlic.make_zip(self.files)

if __name__=='__main__':unittest.main()
