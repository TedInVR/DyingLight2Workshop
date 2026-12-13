const fs=require('fs'),assert=require('assert'),{JSDOM}=require('jsdom');
const html=fs.readFileSync('index.html','utf8');let requests=[],nativeCalls=[];
const summary={sha256:'abc',writable:true,health:{m_Health:85,m_AntizinLevel:1.37},buffs:{AntizinCapacityUpgradeStamina_skill:1},inventory:[{name:'Throwable_Coin',group:'Main',container:'Main',count:48}],inhibitors:0,bytes:1000,version:'Patch30_v141',broom:false};
const fake={version:'0.3.0',files:[],selected:null,summary:null,donor:false,complete:false,terms:true,message:'Ready.',restoration:null,workflow:'start',operation:null,key_saved:true,running:false,characters:[],usb_source:null,elapsed:0};
const usb={saves:[{key:'a'.repeat(32),drive:'MemoryStick',profile:'Test profile'}],warnings:[]};
const dom=new JSDOM(html,{url:'http://127.0.0.1:1234/',runScripts:'dangerously',beforeParse(w){
 w.setInterval=()=>0;w.scrollTo=()=>{};
 w.HTMLDialogElement.prototype.showModal=function(){this.open=true};w.HTMLDialogElement.prototype.close=function(){this.open=false};
 w.pywebview={api:{set_dirty:async value=>{nativeCalls.push('dirty:'+value)},close_app:async value=>{nativeCalls.push('close:'+value)},scan_usb_saves:async()=>{nativeCalls.push('scan');return usb},open_usb_save:async key=>{nativeCalls.push('open:'+key);fake.workflow='opening';fake.operation='decrypt';fake.running=true;return {started:true}},save_file:async()=>({saved:true,message:'Saved'})}};
 w.fetch=async(path,opts)=>{requests.push([path,opts]);const body=opts?.body?JSON.parse(opts.body):null;
 if(path==='/state')return {ok:true,json:async()=>structuredClone(fake)};
 if(path==='/select'){fake.selected=body.name;fake.workflow='editing'}
 if(path==='/save-usb'){fake.workflow='saving';fake.operation='encrypt';fake.running=true}
 return {ok:true,json:async()=>path==='/export'?{name:'save_main_1.sav',data:'dGVzdA=='}:{changes:['stamina'],status:'Experimental',bytes:1000,after:'def'}};
 };
}});
(async()=>{await new Promise(r=>setTimeout(r,40));const w=dom.window,d=w.document;
assert(!d.getElementById('start').hidden);assert(d.getElementById('settings').hidden,'key setup must not be the starting screen');
assert(d.getElementById('keySetup').open===false,'existing key inputs must stay collapsed');
assert.equal(d.querySelectorAll('#usbList input[type=radio]').length,1);assert(!d.getElementById('openUSB').disabled);
await w.openUSB();assert(nativeCalls.some(c=>c.startsWith('open:')));assert(!d.getElementById('working').hidden);
assert.equal(requests.filter(r=>r[0]==='/test').length,0,'opening must not require a separate connection test');
Object.assign(fake,{running:false,workflow:'characters',files:['save_main_0.sav','save_main_1.sav'],selected:'save_main_0.sav',summary,donor:true,complete:true,usb_source:{drive:'MemoryStick',profile:'Test profile'},characters:[{key:'save_main_0.sav',name:'Character 1',health:23552,cash:200000,legend:300,weapons:5,broom:true},{key:'save_main_1.sav',name:'Character 2',health:85,cash:473,legend:null,weapons:10,broom:false}]});
await w.refresh();assert(!d.getElementById('characters').hidden);assert.equal(d.querySelectorAll('#characterCards .pick').length,2);
const second=d.querySelectorAll('#characterCards input')[1];second.checked=true;second.onchange();await w.chooseCharacter();assert(!d.getElementById('editor').hidden);assert.equal(d.getElementById('saveMain').textContent,'Save changes to USB');
assert(!d.getElementById('flight').disabled,'other character with broom should be used without another donor picker');
d.getElementById('stamina').checked=true;d.getElementById('stamina').dispatchEvent(new w.Event('change',{bubbles:true}));
await w.reviewChanges();assert(d.getElementById('review').open);assert(d.getElementById('reviewList').textContent.includes('Fly longer'));
assert(!d.getElementById('reviewList').textContent.includes('1169'),'review should use ordinary language');
await w.confirmSave();const save=requests.findLast(r=>r[0]==='/save-usb');assert.equal(JSON.parse(save[1].body).options.stamina,true);assert(!d.getElementById('working').hidden);
fake.running=false;fake.workflow='done';await w.refresh();assert(!d.getElementById('done').hidden);assert.equal(w.workshopDirty,false);
Object.assign(fake,{workflow:'editing',usb_source:null,complete:false});await w.refresh();assert.equal(d.getElementById('saveMain').textContent,'Export edited file');
fake.restoration={format:'DL2W-restore-1',entries:[{name:'height_jump_skill',type:'Buffs::BuffInstance',field:'m_StackCount',value:1}]};await w.refresh();const box=d.querySelector('[data-restore]');box.checked=true;await w.refresh();assert(d.querySelector('[data-restore]').checked,'polling must preserve restore selections');
fake.workflow='error';fake.operation='decrypt';fake.error='service problem [FREE_QUEUE_CLOSED]';await w.refresh();assert(d.getElementById('problemText').textContent.includes('free queue'));w.externalRoute();assert(d.getElementById('externalRoute').open);
w.renderUpdateState({automatic:true,status:'ready',version:'0.4.0',ready:true,message:'Verified update ready',notes:'notes',busy:false});assert(!d.getElementById('updateBanner').hidden);
w.setDirty(true);d.dispatchEvent(new w.KeyboardEvent('keydown',{key:'q',metaKey:true,bubbles:true}));assert(nativeCalls.includes('dirty:true'));assert(nativeCalls.includes('close:true'));
console.log('Guided USB, character selection, review, local export and update UI checks passed');dom.window.close();})().catch(e=>{console.error(e);process.exitCode=1;dom.window.close()});
