"""Conservative SGDs edits. Unknown fields and unrelated components stay opaque.
No game files or personal save records are bundled with this module.
"""
import copy
import hashlib
import re
import struct
from save_reader import Reader, inspect

class FormatError(ValueError): pass

BUFFS = {
    'health': ('AntizinCapacityUpgradeHealth', 'AntizinCapacityUpgradeHealth_skill', 1169),
    'stamina': ('AntizinCapacityUpgradeStamina', 'AntizinCapacityUpgradeStamina_skill', 1169),
    'jump': (None, 'height_jump_skill', 255),
}

def encode(value, code):
    if code == 12:
        raw = value.encode('utf-8')
        return struct.pack('<H', len(raw)) + raw
    if code == 20: return struct.pack('<I', value['value']) + encode(value['name'], 12)
    if code == 86: return struct.pack('<I', len(value)) + b''.join(struct.pack('<Q', x) for x in value)
    return struct.pack('<' + {2:'B',3:'H',5:'I',6:'I',7:'Q',8:'q',9:'f',11:'B',85:'Q'}[code], value)

def record(ident, type_id, payload):
    payload = struct.pack('<QQ', ident, type_id) + payload
    return b'SGDs' + struct.pack('<II', 1, len(payload)) + payload

class Save:
    def __init__(self, raw):
        if not isinstance(raw, bytes) or not 100 <= len(raw) <= 128*1024*1024:
            raise FormatError('Choose a decrypted save_main_N.sav file, up to 128 MB.')
        self.raw = raw
        self.data = inspect(raw)
        if not self.data['objects'] or not self.data['version'].startswith('EVersion::Patch'):
            raise FormatError('This is not a recognized decrypted Dying Light 2 save.')
        self.objects = self.data['objects']
        self.schemas = {(s['scope'], s['id']):s for s in self.data['schemas']}
        self.byid = {(o['scope'],o['id']):o for o in self.objects}
        if len(self.byid) != len(self.objects): raise FormatError('Duplicate serialization identifiers.')
        self.writable = self.data['version'] == 'EVersion::Patch30_v141'
        self.validate_streams(raw)
    @staticmethod
    def validate_streams(raw):
        for m in re.finditer(b'SGDS',raw):
            pos = m.start()
            if pos+12 > len(raw) or struct.unpack_from('<I',raw,pos+4)[0] != 1: continue
            end = pos+12+struct.unpack_from('<I',raw,pos+8)[0]
            if end > len(raw): raise FormatError('Truncated serialization stream.')
            cursor = pos+12
            while cursor < end:
                if raw[cursor:cursor+4] != b'SGDs' or cursor+12 > end: raise FormatError('Broken serialization record boundary.')
                cursor += 12+struct.unpack_from('<I',raw,cursor+8)[0]
            if cursor != end: raise FormatError('Serialization stream length mismatch.')
    def one(self, typ, name=None):
        found = [o for o in self.objects if o['type']==typ and (name is None or o['fields'].get('m_NameId')==name)]
        if len(found) != 1: raise FormatError('Expected one '+typ+(' / '+name if name else '')+'.')
        return found[0]
    def field_span(self, obj, field):
        r = Reader(self.raw[obj['offset']+28:obj['end']])
        for name, code in self.schemas[(obj['scope'],obj['type_id'])]['fields']:
            start = r.pos
            r.value(code)
            if name == field: return obj['offset']+28+start, obj['offset']+28+r.pos, code
        raise FormatError('Field is unavailable: '+field)
    def summary(self):
        skills = {o['fields']['m_NameId']:o['fields']['m_SkillLevel'] for o in self.objects if o['type']=='Skills::SkillInstance' and 'm_SkillLevel' in o['fields']}
        buffs = {o['fields']['m_NameId']:o['fields']['m_StackCount'] for o in self.objects if o['type']=='Buffs::BuffInstance' and o['complete']}
        health = self.one('Savegame::HealthState')['fields']
        groups = [o['fields'] for o in self.objects if o['type']=='Savegame::Inventory::Group']
        main = next((g for g in groups if g['m_Type']['name']=='Main'),{})
        return dict(version=self.data['version'], sha256=self.data['sha256'], bytes=len(self.raw),
                    writable=self.writable, skills=skills, buffs=buffs, health=health,
                    cash=main.get('m_Cash'), inhibitors=main.get('m_Antizin'),
                    buckets=[o['fields'] for o in self.objects if o['type']=='Savegame::ProgressionState::Bucket'],
                    inventory=[dict(name=i['name'],group=i['group'],container=i['container'],count=i['fields'].get('m_Count')) for i in self.data['inventory']],
                    broom=bool(self.data['brooms']))
    def edit(self, options, donor=None):
        if not self.writable: raise FormatError('Writing is enabled only for the tested Patch30_v141 format. This save can be inspected.')
        allowed={'health','stamina','immunity','jump','paraglider','broom','cash','inhibitors','combat_levels','parkour_levels','restore'}
        if set(options)-allowed: raise FormatError('Unknown edit option.')
        # Every preview is rebuilt from the opened baseline, never from a prior preview.
        edits=[]; replacements={}; additions={}; changes=[]; new_ids={}
        def next_id(scope):
            value=new_ids.get(scope, (max(o['id'] for o in self.objects if o['scope']==scope)+0x10ff)&~255)
            if value >= 2**64: raise FormatError('Serialization identifiers are exhausted.')
            new_ids[scope]=value+256
            return value
        def patch(o, field, value):
            start,end,code=self.field_span(o,field)
            replacements.setdefault(o['offset'], [o,[]])[1].append((start-o['offset'],end-o['offset'],encode(value,code)))
        skills_root=self.one('Savegame::SkillsState');scope=skills_root['scope']
        def skill_or_buff(typ,name,value):
            found=[o for o in self.objects if o['scope']==scope and o['type']==typ and o['fields'].get('m_NameId')==name]
            if len(found)>1: raise FormatError('Ambiguous skill or buff: '+name)
            field='m_SkillLevel' if typ=='Skills::SkillInstance' else 'm_StackCount'
            if found:
                patch(found[0],field,value);return
            defs=[s for s in self.data['schemas'] if s['scope']==scope and s['name']==typ]
            expected=[('m_NameId',12),(field,3)]
            if typ=='Skills::SkillInstance': expected += [('m_SkillSlot',2),('m_LearnMethod',20)]
            if len(defs)!=1 or defs[0]['fields']!=expected: raise FormatError('Unsupported skill schema.')
            ident=next_id(scope);payload=encode(name,12)+encode(value,3)
            if typ=='Skills::SkillInstance': payload+=encode(0,2)+encode({'value':0,'name':'Learned'},20)
            additions.setdefault(scope,[]).append(record(ident,defs[0]['id'],payload))
            vector='m_Skills' if typ=='Skills::SkillInstance' else 'm_Buffs'
            new_vectors.setdefault(vector,list(skills_root['fields'][vector])).append(ident)
        new_vectors={}
        for key,(skill,buff,maximum) in BUFFS.items():
            if not options.get(key): continue
            if skill: skill_or_buff('Skills::SkillInstance',skill,maximum)
            skill_or_buff('Buffs::BuffInstance',buff,maximum)
            changes.append(key+' upgrade '+str(maximum)+' (experimental)')
        if options.get('immunity'):
            patch(self.one('Savegame::HealthState'),'m_AntizinLevel',71.44999694824219)
            changes.append('Current immunity 71.45; sustained capacity is unverified')
        if options.get('paraglider'):
            skill_or_buff('Skills::SkillInstance','Paraglider',1)
            skill_or_buff('Buffs::BuffInstance','Paraglider_skill',1)
            changes.append('Base Paraglider unlock (flight dependency confirmed in game)')
        for field, values in new_vectors.items(): patch(skills_root,field,values)
        for key,bucket in [('combat_levels','Combat'),('parkour_levels','Traversal')]:
            count=options.get(key,0)
            if isinstance(count,bool) or not isinstance(count,int) or not 0<=count<=24:raise FormatError('Choose 0–24 additional proficiency levels.')
            if count:
                found=[o for o in self.objects if o['type']=='Savegame::ProgressionState::Bucket' and o['fields'].get('m_Type',{}).get('name')==bucket]
                if len(found)!=1:raise FormatError('Proficiency bucket is ambiguous.')
                level=found[0]['fields']['m_Level']+count
                if level>25:raise FormatError('Proficiency cannot exceed level 25. Choose fewer levels.')
                patch(found[0],'m_Level',level)
                changes.append(bucket+' proficiency +'+str(count)+'; unspent-point behavior requires an in-game test')
        for key,field,maximum in [('cash','m_Cash',28382944),('inhibitors','m_Antizin',126)]:
            if key not in options or options[key] is None: continue
            value=options[key]
            if isinstance(value,bool) or not isinstance(value,int) or not 0<=value<=maximum: raise FormatError(key+' is outside the supported range.')
            main=[o for o in self.objects if o['type']=='Savegame::Inventory::Group' and o['fields'].get('m_Type',{}).get('name')=='Main']
            if len(main)!=1: raise FormatError('Carried inventory is ambiguous.')
            patch(main[0],field,value);changes.append(key+' set to '+str(value)+' (experimental)')
        if options.get('broom'):
            if self.data['brooms']: raise FormatError('This character already has a broom; leave Add broom unchecked.')
            if donor is None or donor.data['version']!=self.data['version']: raise FormatError('Open a donor save with a working broom in the same save format.')
            candidates=[i for i in donor.data['brooms'] if i['group']=='Main' and i['subtype']=='Equipment']
            if len(candidates)!=1: raise FormatError('The donor must have one carried broom.')
            source=next(o for o in donor.objects if o['offset']==candidates[0]['offset']);ss=source['scope']
            containers=[o for o in self.objects if o['type']=='Savegame::Inventory::ItemContainer' and o['fields'].get('m_Type',{}).get('name')=='Main' and o['fields'].get('m_SubType',{}).get('name')=='Equipment']
            groups=[o for o in self.objects if o['type']=='Savegame::Inventory::Group' and o['fields'].get('m_Type',{}).get('name')=='Main']
            containers=[o for o in containers if len(groups)==1 and o['id'] in groups[0]['fields'].get('m_ItemContainers',[])]
            if len(containers)!=1: raise FormatError('Carried equipment container is ambiguous.')
            container=containers[0];ts=container['scope'];closure={}
            def visit(ident):
                if ident in closure:return
                o=donor.byid.get((ss,ident))
                if o is None or not o['complete']: raise FormatError('A broom dependency cannot be fully decoded.')
                closure[ident]=o
                for name,code in donor.schemas[(ss,o['type_id'])]['fields']:
                    refs=[o['fields'][name]] if code==85 else o['fields'][name] if code==86 else []
                    for ref in refs:
                        if ref:visit(ref)
            visit(source['id']);mapping={ident:next_id(ts) for ident in closure}
            for ident,o in closure.items():
                sd=donor.schemas[(ss,o['type_id'])]
                defs=[s for s in self.data['schemas'] if s['scope']==ts and s['name']==o['type']]
                if len(defs)!=1 or defs[0]['fields']!=sd['fields']:raise FormatError('Broom schemas differ.')
                fields=copy.deepcopy(o['fields'])
                for name,code in sd['fields']:
                    if code==85 and fields[name]:fields[name]=mapping[fields[name]]
                    if code==86:fields[name]=[mapping[x] if x else 0 for x in fields[name]]
                payload=b''.join(encode(fields[n],c) for n,c in sd['fields'])
                additions.setdefault(ts,[]).append(record(mapping[ident],defs[0]['id'],payload))
            patch(container,'m_Items',container['fields']['m_Items']+[mapping[source['id']]])
            changes.append('Broom copied with linked item records; equip it in-game')
        restore=options.get('restore',[])
        if not isinstance(restore,list) or len(restore)>20:raise FormatError('Invalid restoration record.')
        permitted={('Skills::SkillInstance','m_SkillLevel'),('Buffs::BuffInstance','m_StackCount'),('Savegame::HealthState','m_AntizinLevel'),('Savegame::ProgressionState::Bucket','m_Level'),('Savegame::Inventory::Group','m_Antizin'),('Savegame::Inventory::Group','m_Cash')}
        for entry in restore:
            if not isinstance(entry,dict) or set(entry)!={'type','name','field','value'} or (entry['type'],entry['field']) not in permitted:raise FormatError('Unsupported restore field.')
            matches=[o for o in self.objects if o['type']==entry['type'] and (o['fields'].get('m_NameId')==entry['name'] or o['fields'].get('m_Type',{}).get('name')==entry['name'] or entry['name'] is None)]
            if len(matches)!=1:raise FormatError('The restore target is missing or ambiguous.')
            value=entry['value']
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not 0<=value<=28382944:raise FormatError('Invalid restore value.')
            # Reject conflicting requests rather than patching a field twice.
            a,z,c=self.field_span(matches[0],entry['field'])
            if any(x==a-matches[0]['offset'] for x,y,p in replacements.get(matches[0]['offset'],[None,[]])[1]):raise FormatError('Uncheck the enhancement before restoring its original value.')
            patch(matches[0],entry['field'],value)
            changes.append('Restore '+str(entry['name'] or entry['type'])+' / '+entry['field'])
        deltas={}
        for o,ops in replacements.values():
            raw=self.raw[o['offset']:o['end']]
            for a,z,p in sorted(ops,reverse=True): raw=raw[:a]+p+raw[z:]
            raw=raw[:8]+struct.pack('<I',len(raw)-12)+raw[12:]
            edits.append((o['offset'],o['end'],raw))
            deltas[o['scope']]=deltas.get(o['scope'],0)+len(raw)-(o['end']-o['offset'])
        for scope,parts in additions.items(): deltas[scope]=deltas.get(scope,0)+sum(map(len,parts))
        for scope,delta in deltas.items():
            if not delta:continue
            stream=scope+12+struct.unpack_from('<I',self.raw,scope+8)[0]
            if self.raw[stream:stream+4]!=b'SGDm':raise FormatError('Unknown component wrapper.')
            stream+=20
            if self.raw[stream:stream+4]!=b'SGDS':raise FormatError('Unknown object stream wrapper.')
            end=stream+12+struct.unpack_from('<I',self.raw,stream+8)[0]
            if self.raw[end:end+9]!=struct.pack('<II',3,1)+b'\0':raise FormatError('Unknown component trailer.')
            if scope+struct.unpack_from('<I',self.raw,scope-4)[0]!=end or scope-5+struct.unpack_from('<I',self.raw,scope-9)[0]!=end:raise FormatError('Invalid wrapper lengths.')
            outer=[p for p in range(max(4,scope-512),scope-13) if p+4+struct.unpack_from('<I',self.raw,p)[0]==end+9 and self.raw[p-4:p]==struct.pack('<I',1)]
            if len(outer)!=1:raise FormatError('Ambiguous outer wrapper.')
            for p in (stream+8,scope-4,scope-9,outer[0]):edits.append((p,p+4,struct.pack('<I',struct.unpack_from('<I',self.raw,p)[0]+delta)))
            if additions.get(scope):edits.append((end,end,b''.join(additions[scope])))
        total=sum(deltas.values())
        if total:
            if self.raw[42:44]!=b'PH' or struct.unpack_from('<I',self.raw,48)[0]!=len(self.raw)-52:raise FormatError('Unsupported root header.')
            edits.append((48,52,struct.pack('<I',len(self.raw)-52+total)))
        out=self.raw
        for a,z,p in sorted(edits,reverse=True):out=out[:a]+p+out[z:]
        check=Save(out)
        # Prove that all old objects, including opaque story records, survived.
        scopes=sorted(set(o['scope'] for o in self.objects));new_scopes=sorted(set(o['scope'] for o in check.objects))
        if len(scopes)!=len(new_scopes):raise FormatError('Component count changed.')
        scope_map=dict(zip(scopes,new_scopes))
        for o in self.objects:
            n=check.byid.get((scope_map[o['scope']],o['id']))
            if n is None or n['type']!=o['type']:raise FormatError('An original record was lost.')
            if o['offset'] not in replacements and self.raw[o['offset']:o['end']]!=out[n['offset']:n['end']]:raise FormatError('An unrelated record changed.')
        return out, dict(changes=changes, before=self.data['sha256'], after=hashlib.sha256(out).hexdigest(), bytes=len(out), status='Structurally validated; new stat and jump edits still need an in-game test.')

    def restoration(self, edited):
        """Only reversible numerical edits; no story reset or arbitrary field writes."""
        other=Save(edited);entries=[]
        permitted={('Skills::SkillInstance','m_SkillLevel'),('Buffs::BuffInstance','m_StackCount'),('Savegame::HealthState','m_AntizinLevel'),('Savegame::ProgressionState::Bucket','m_Level'),('Savegame::Inventory::Group','m_Antizin'),('Savegame::Inventory::Group','m_Cash')}
        for o in self.objects:
            name=o['fields'].get('m_NameId',o['fields'].get('m_Type',{}).get('name'))
            for typ,field in permitted:
                if o['type']!=typ or field not in o['fields']:continue
                found=[n for n in other.objects if n['type']==typ and n['fields'].get('m_NameId',n['fields'].get('m_Type',{}).get('name'))==name]
                if len(found)==1 and found[0]['fields'].get(field)!=o['fields'][field]:entries.append(dict(type=typ,name=name,field=field,value=o['fields'][field]))
        return dict(format='DL2W-restore-1',source_sha256=self.data['sha256'],edited_sha256=hashlib.sha256(edited).hexdigest(),entries=entries)
