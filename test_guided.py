"""Guided USB workflow tests; all saves, accounts and encrypted pairs are synthetic."""
import json,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import server,usb_saves,garlic_client as garlic,ps4_backups
from test_workshop import fixture,sfo

ACCOUNT='1122334455667788'
class FakeDecrypt:
    def __init__(self,package):self.package=package;self.calls=[]
    def submit(self,op,files,account=None):self.calls.append(op);return 'synthetic-job'
    def result(self,job,progress):return garlic.make_zip(self.package)

class GuidedTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)
        self.drive=self.base/'MemoryStick';self.folder=self.drive/'PS4'/'SAVEDATA'/ACCOUNT/'CUSA12584';self.folder.mkdir(parents=True)
        self.original={'DATA':b'original-encrypted-data','DATA.bin':b'pfsSKKey'+bytes(88)}
        for n,v in self.original.items():(self.folder/n).write_bytes(v)
        self.env=patch.dict(os.environ,{'DL2_WORKSHOP_SCAN_ROOTS':json.dumps([str(self.drive)]),'DL2_WORKSHOP_BACKUP_DIR':str(self.base/'Support'/'Backups')});self.env.start();self.addCleanup(self.env.stop)
        self.package={'sce_sys/param.sfo':sfo(),'sce_sys/keystone':b'synthetic-keystone','save_main_0.sav':fixture(True),'save_main_1.sav':fixture(),'other.dat':b'unchanged'}
        self.app=server.App();self.app.terms=True;self.fake=FakeDecrypt(self.package)
        self.clientpatch=patch.object(self.app,'client',return_value=self.fake);self.clientpatch.start();self.addCleanup(self.clientpatch.stop)
    def wait(self):
        deadline=time.monotonic()+5
        while self.app.running:
            if time.monotonic()>deadline:self.fail('Background operation did not finish.')
            time.sleep(.01)
    def open(self):
        entries,_=self.app.usb.entries();self.app.decrypt_usb(entries[0]['key']);self.wait()
        self.assertIsNone(self.app.error);self.assertEqual(self.app.workflow,'characters')
        self.app.select('save_main_1.sav')
    def encrypted(self,client,files,account,title,name,folder,notify):
        self.assertEqual(files['save_main_0.sav'],self.package['save_main_0.sav'])
        self.assertEqual(files['other.dat'],b'unchanged')
        self.assertNotEqual(files['save_main_1.sav'],self.package['save_main_1.sav'])
        prefix='PS4/SAVEDATA/'+account+'/'+title+'/'
        return {prefix+'DATA':b'new-checked-encrypted-save',prefix+'DATA.bin':b'pfsSKKey'+bytes([1])*88},'synthetic-verified-job'
    def test_scan_only_supported_save_and_reuses_profile_display_name(self):
        names=self.base/'Support'/'profile-names.json';names.parent.mkdir(parents=True,exist_ok=True);names.write_text(json.dumps({'profiles':{ACCOUNT:'Test profile'}}))
        public=self.app.usb.public();self.assertEqual(len(public['saves']),1)
        entry=public['saves'][0];self.assertEqual(entry['drive'],'MemoryStick');self.assertEqual(entry['profile'],'Test profile')
        self.assertNotIn('path',entry);self.assertNotIn('account_id',entry)
        (self.folder/'DATA.bin').unlink();self.assertEqual(self.app.usb.public()['saves'],[])
    def test_discovery_never_modifies_or_uploads_save(self):
        self.app.usb.public();self.assertEqual(self.fake.calls,[])
        for n,v in self.original.items():self.assertEqual((self.folder/n).read_bytes(),v)
    def test_open_backs_up_pair_and_automatically_finds_broom_source(self):
        self.open();self.assertTrue(self.app.complete);self.assertIsNotNone(self.app.donor)
        self.assertEqual(len(self.app.view()['characters']),2)
        self.assertTrue(self.app.character_cards[0]['broom']);self.assertFalse(self.app.character_cards[1]['broom'])
        self.assertEqual(self.app.usb_source['account_id'],ACCOUNT)
        self.assertEqual(len(ps4_backups.list_backups()),1)
        for n,v in self.original.items():self.assertEqual((self.folder/n).read_bytes(),v)
    def test_save_usb_verifies_then_backs_up_and_replaces_pair(self):
        self.open()
        with patch.object(garlic,'verified_encrypt',side_effect=self.encrypted) as encrypt:
            self.app.save_usb({'stamina':True});self.wait()
        self.assertIsNone(self.app.error);self.assertEqual(self.app.workflow,'done');encrypt.assert_called_once()
        self.assertEqual((self.folder/'DATA').read_bytes(),b'new-checked-encrypted-save')
        self.assertGreaterEqual(len(ps4_backups.list_backups()),2)
        self.assertEqual(self.app.files['save_main_0.sav'],self.package['save_main_0.sav'])
    def test_usb_changed_during_edit_is_not_overwritten(self):
        self.open();(self.folder/'DATA').write_bytes(b'newer-console-progress')
        with patch.object(garlic,'verified_encrypt',side_effect=self.encrypted):self.app.save_usb({'stamina':True});self.wait()
        self.assertIn('changed while',self.app.error);self.assertEqual(self.app.workflow,'error')
        self.assertEqual((self.folder/'DATA').read_bytes(),b'newer-console-progress')
    def test_unplug_retry_keeps_verified_result_and_does_not_reupload(self):
        self.open();off=self.base/'Disconnected';self.drive.rename(off)
        with patch.object(garlic,'verified_encrypt',side_effect=self.encrypted) as encrypt:
            self.app.save_usb({'stamina':True});self.wait();self.assertIsNotNone(self.app.error)
            self.assertIsNotNone(self.app.verified_pair)
            off.rename(self.drive);self.app.retry_usb();self.wait()
        self.assertIsNone(self.app.error);self.assertEqual(self.app.workflow,'done');encrypt.assert_called_once()
    def test_failed_second_usb_write_restores_previous_pair(self):
        self.open();real=os.replace
        def fail_second(source,target):
            if Path(target).name=='DATA.bin' and Path(source).name.startswith('.workshop-'):raise OSError('synthetic USB write failure')
            return real(source,target)
        with patch.object(garlic,'verified_encrypt',side_effect=self.encrypted),patch.object(ps4_backups.os,'replace',side_effect=fail_second):
            self.app.save_usb({'stamina':True});self.wait()
        self.assertIn('previous pair was restored',self.app.error)
        for n,v in self.original.items():self.assertEqual((self.folder/n).read_bytes(),v)
    @unittest.skipIf(os.name=='nt','Windows symlink creation needs extra privileges.')
    def test_symlinked_save_not_discovered(self):
        (self.folder/'DATA').unlink();outside=self.base/'not-usb';outside.write_bytes(b'outside');(self.folder/'DATA').symlink_to(outside)
        self.assertEqual(self.app.usb.public()['saves'],[])
    def test_local_files_remain_key_free_and_do_not_get_usb_target(self):
        self.app.set_files({'renamed.sav':fixture()});self.assertIsNone(self.app.usb_source)
        self.app.select('renamed.sav');self.app.preview({'stamina':True})
        _,raw=self.app.export('save');self.assertTrue(raw);self.assertEqual(self.fake.calls,[])
        with self.assertRaisesRegex(ValueError,'USB drive first'):self.app.encrypt(write_usb=True)

if __name__=='__main__':unittest.main()
