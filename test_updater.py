"""Synthetic updater packages. No real app installs, saves or credentials."""
import hashlib, json, os, stat, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import updater
from desktop import DesktopAPI
import server

class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)
        self.env=patch.dict(os.environ,{'DL2_WORKSHOP_BACKUP_DIR':str(self.base/'Support'/'Backups')});self.env.start();self.addCleanup(self.env.stop)
    def release(self,value='0.3.0'):
        assets=[]
        for label in ('Mac-AppleSilicon','Mac-Intel','Windows-x64'):
            name='DyingLight2Workshop-'+value+'-'+label+'.zip'
            assets.append(dict(name=name,state='uploaded',browser_download_url='https://github.com/'+updater.REPO+'/releases/download/v'+value+'/'+name,size=100,digest='sha256:'+'a'*64))
        return dict(tag_name='v'+value,draft=False,prerelease=True,body='Preview update',assets=assets)
    def package(self,label='Windows-x64',value='0.3.0'):
        name=updater.bundle_name(label);prefix='release-stage/'+name
        data={prefix+'/workshop-version.json':json.dumps({'version':value,'platform':label,'app_id':updater.APP_ID}).encode(),prefix+'/'+updater.NAME+'.exe':b'synthetic executable','release-stage/'+updater.NAME+' Development/README.md':b'readme','release-stage/'+updater.NAME+' Development/USER_GUIDE.md':b'guide'}
        out=self.base/('package-'+str(len(list(self.base.glob('package*'))))+'.zip')
        with zipfile.ZipFile(out,'w') as z:
            for path,raw in data.items():z.writestr(path,raw)
        return out
    def test_release_selection_includes_complete_previews_and_correct_architecture(self):
        release=self.release();m=updater.release_manifest([release],'0.2.0','Mac-AppleSilicon')
        self.assertEqual(m['version'],'0.3.0');self.assertIn('AppleSilicon',m['name'])
        release['assets'].pop();self.assertIsNone(updater.release_manifest([release],'0.2.0','Mac-Intel'))
        self.assertIsNone(updater.release_manifest([self.release('0.1.0')],'0.2.0','Windows-x64'))
    def test_wrong_url_checksum_and_redirect_guards(self):
        release=self.release();release['assets'][0]['browser_download_url']='https://example.org/app.zip'
        with self.assertRaises(updater.UpdateError):updater.release_manifest([release],'0.2.0','Mac-AppleSilicon')
        for url in ['http://github.com/x','https://github.com.evil.example/x','https://user:secret@github.com/x','https://github.com:444/x']:
            self.assertFalse(updater.allowed_url(url))
        self.assertTrue(updater.allowed_url('https://release-assets.githubusercontent.com/file'))
    def test_archive_traversal_and_link_escape_rejected(self):
        for name,target in [('../escape',None),('root/link','../../escape'),('root/link','/absolute')]:
            archive=self.base/'bad.zip'
            with zipfile.ZipFile(archive,'w') as z:
                if target is None:z.writestr(name,b'no')
                else:
                    item=zipfile.ZipInfo(name);item.create_system=3;item.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(item,target)
            with self.assertRaises(updater.UpdateError):updater.extract(archive,self.base/('out-'+os.urandom(4).hex()))
    @unittest.skipIf(os.name=='nt','Creating symlinks can require Windows developer privileges.')
    def test_mac_internal_links_and_execute_modes_survive_extraction(self):
        archive=self.base/'links.zip'
        with zipfile.ZipFile(archive,'w') as z:
            f=zipfile.ZipInfo('root/Versions/A/binary');f.create_system=3;f.external_attr=(stat.S_IFREG|0o755)<<16;z.writestr(f,b'program')
            link=zipfile.ZipInfo('root/current');link.create_system=3;link.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(link,'Versions/A/binary')
        dest=self.base/'links';updater.extract(archive,dest)
        self.assertTrue((dest/'root/current').is_symlink());self.assertEqual((dest/'root/current').read_bytes(),b'program')
        self.assertTrue((dest/'root/current').stat().st_mode&0o111)
    def test_payload_version_platform_and_missing_development_guards(self):
        archive=self.package();dest=self.base/'valid';updater.extract(archive,dest)
        m={'version':'0.3.0','label':'Windows-x64'};app,dev=updater.payload(dest,m)
        self.assertTrue(app.is_dir());self.assertTrue(dev.is_dir())
        with self.assertRaises(updater.UpdateError):updater.payload(dest,dict(m,version='0.4.0'))
        (dev/'USER_GUIDE.md').unlink()
        with self.assertRaises(updater.UpdateError):updater.payload(dest,m)
    def test_transaction_replaces_both_and_preserves_user_storage(self):
        archive=self.package();dest=self.base/'valid';updater.extract(archive,dest);app,dev=updater.payload(dest,{'version':'0.3.0','label':'Windows-x64'})
        installed=self.base/'Applications'/updater.NAME;installed.mkdir(parents=True);(installed/'old.txt').write_text('old')
        user=self.base/'Support'/'Backups';user.mkdir(parents=True);(user/'personal.sav').write_bytes(b'untouched')
        updater.install_payload(app,dev,installed)
        self.assertTrue((installed/(updater.NAME+'.exe')).exists());self.assertFalse((installed/'old.txt').exists())
        self.assertEqual((user/'personal.sav').read_bytes(),b'untouched')
        self.assertTrue((installed.parent/(updater.NAME+' Development')/'USER_GUIDE.md').exists())
    def test_failed_swap_rolls_back_app_and_development_folder(self):
        archive=self.package();dest=self.base/'valid';updater.extract(archive,dest);app,dev=updater.payload(dest,{'version':'0.3.0','label':'Windows-x64'})
        installed=self.base/'Applications'/updater.NAME;installed.mkdir(parents=True);(installed/'old.txt').write_text('old app')
        olddev=installed.parent/(updater.NAME+' Development');olddev.mkdir();(olddev/'old.txt').write_text('old dev')
        real=updater.os.replace
        def fail(source,target):
            if Path(source).name.startswith('.DL2W-dev-new-'):raise OSError('synthetic replacement failure')
            return real(source,target)
        with patch.object(updater.os,'replace',side_effect=fail):
            with self.assertRaises(updater.UpdateError):updater.install_payload(app,dev,installed)
        self.assertEqual((installed/'old.txt').read_text(),'old app');self.assertEqual((olddev/'old.txt').read_text(),'old dev')
    def test_download_hash_mismatch_never_becomes_pending(self):
        manifest=updater.release_manifest([self.release()],'0.2.0','Windows-x64')
        import io
        with patch.object(updater,'open_url',return_value=io.BytesIO(b'wrong')):
            with self.assertRaises(updater.UpdateError):updater.download(manifest,lambda _:None)
        self.assertFalse(updater.archive_for(manifest).exists())
    def test_check_stages_compatible_payload_without_browser_or_install(self):
        archive=self.package();raw=archive.read_bytes();manifest={'version':'0.3.0','label':'Windows-x64','name':'synthetic.zip','url':'https://github.com/'+updater.REPO+'/synthetic','size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'notes':'test'}
        import io
        controller=updater.Controller('0.2.0')
        with patch.object(updater,'platform_label',return_value='Windows-x64'),patch.object(updater,'latest',return_value=manifest),patch.object(updater,'open_url',return_value=io.BytesIO(raw)):
            result=controller.check()
        self.assertTrue(result['ready']);self.assertEqual(result['status'],'ready');self.assertFalse(result['busy'])
        self.assertTrue((updater.root()/'pending.json').exists())
        again=updater.Controller('0.2.0');self.assertTrue(again.view()['ready'])
    def close_and_wait(self,api,native=False):
        import time
        if native:self.assertFalse(api.closing())
        else:api.close_app()
        limit=time.monotonic()+3
        while api.close_pending and time.monotonic()<limit:time.sleep(.005)
        self.assertFalse(api.close_pending,'close worker did not finish')
    def test_close_guards_and_update_handoff_run_in_worker(self):
        from unittest.mock import Mock
        api=DesktopAPI(Mock());api.window=Mock();api.window.evaluate_js.return_value=0;api.update=Mock();api.update.view.return_value={'ready':True}
        api.window.evaluate_js.return_value=0
        with patch.object(server.app,'running',True):self.close_and_wait(api,native=True)
        api.update.launch_installer.assert_not_called();api.window.destroy.assert_not_called()
        api.dirty=True;api.window.create_confirmation_dialog.return_value=False
        with patch.object(server.app,'running',False):self.close_and_wait(api,native=True)
        api.window.destroy.assert_not_called();api.update.launch_installer.assert_not_called()
        api.window.create_confirmation_dialog.return_value=True
        with patch.object(server.app,'running',False):self.close_and_wait(api,native=True)
        api.update.launch_installer.assert_called_once_with(reopen=False)
        api.window.destroy.assert_called_once();self.assertTrue(api.closing())
    def test_native_callback_returns_before_blocking_update_copy(self):
        from unittest.mock import Mock
        import threading
        api=DesktopAPI(Mock());api.window=Mock();api.window.evaluate_js.return_value=0;api.update=Mock();api.update.view.return_value={'ready':True}
        entered=threading.Event();release=threading.Event()
        api.update.launch_installer.side_effect=lambda **kwargs:(entered.set(),release.wait(3))
        with patch.object(server.app,'running',False):
            self.assertFalse(api.closing());self.assertTrue(entered.wait(1))
            self.assertFalse(api.closing());api.window.destroy.assert_not_called()
            release.set();self.close_and_wait(api)
        api.update.launch_installer.assert_called_once();api.window.destroy.assert_called_once()
    def test_explicit_update_quit_reopens_and_failure_keeps_window(self):
        from unittest.mock import Mock
        api=DesktopAPI(Mock());api.window=Mock();api.window.evaluate_js.return_value=0;api.update=Mock();api.update.view.return_value={'ready':True}
        api.reopen_update=True
        with patch.object(server.app,'running',False):self.close_and_wait(api)
        api.update.launch_installer.assert_called_once_with(reopen=True)
        api.window.destroy.assert_called_once()
        api=DesktopAPI(Mock());api.window=Mock();api.window.evaluate_js.return_value=0;api.update=Mock();api.update.view.return_value={'ready':True}
        api.update.launch_installer.side_effect=OSError('copy failed')
        with patch.object(server.app,'running',False):self.close_and_wait(api)
        api.window.destroy.assert_not_called();self.assertFalse(api.close_preapproved)
    def test_bridge_does_not_expose_gui_modules_or_internal_objects(self):
        from desktop import NativeBridge
        from unittest.mock import Mock
        bridge=NativeBridge(DesktopAPI(Mock()))
        public={n for n in dir(bridge) if not n.startswith('_')}
        self.assertEqual(public,set(NativeBridge.ACTIONS)|{'ACTIONS'})
        self.assertTrue(all(callable(getattr(bridge,n)) for n in NativeBridge.ACTIONS))
        self.assertNotIn('window',public);self.assertNotIn('webview',public)
    def test_export_writes_and_backs_up_without_touching_page(self):
        import base64
        from unittest.mock import Mock
        api=DesktopAPI(Mock());api.window=Mock()
        api.window.evaluate_js.side_effect=AssertionError('Native export must not write to page elements')
        destination=self.base/'save_main_1.sav';destination.write_bytes(b'original synthetic save')
        api.window.create_file_dialog.return_value=(str(destination),)
        result=api.save_file('save_main_1.sav',base64.b64encode(b'edited synthetic save').decode())
        self.assertTrue(result['saved']);self.assertEqual(destination.read_bytes(),b'edited synthetic save')
        import backup_storage
        backups=list(backup_storage.folder().glob('*.sav'))
        self.assertEqual(len(backups),1);self.assertEqual(backups[0].read_bytes(),b'original synthetic save')
        api.window.evaluate_js.assert_not_called()
    def test_failed_export_keeps_destination_and_returns_original_error(self):
        import base64
        from unittest.mock import Mock
        api=DesktopAPI(Mock());api.window=Mock();destination=self.base/'save_main_1.sav';destination.write_bytes(b'original')
        api.window.create_file_dialog.return_value=(str(destination),)
        with patch('desktop.os.replace',side_effect=OSError('Synthetic write failure')):
            result=api.save_file('save_main_1.sav',base64.b64encode(b'edited').decode())
        self.assertEqual(result['error'],'Synthetic write failure');self.assertEqual(destination.read_bytes(),b'original')
        self.assertFalse(list(self.base.glob('*.tmp')));api.window.evaluate_js.assert_not_called()
    def test_cancel_export_preserves_dirty_state(self):
        import base64
        from unittest.mock import Mock
        api=DesktopAPI(Mock());api.window=Mock();api.dirty=True
        api.window.create_file_dialog.return_value=None
        result=api.save_file('save_main_1.sav',base64.b64encode(b'edited').decode())
        self.assertFalse(result['saved']);self.assertTrue(result['canceled']);self.assertTrue(api.dirty)
        api.window.evaluate_js.assert_not_called()
    def test_application_lock_excludes_another_instance(self):
        one=updater.FileLock(self.base/'app.lock');two=updater.FileLock(self.base/'app.lock')
        self.assertTrue(one.acquire())
        try:self.assertFalse(two.acquire())
        finally:one.release()
        self.assertTrue(two.acquire());two.release()

if __name__=='__main__':unittest.main()
