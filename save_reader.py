"""Read-only DL2 SGDs inspection. Never writes to the input save.
Experimental: unknown field encodings remain undecoded, never guessed.
"""
import argparse, collections, hashlib, json, re, struct
from pathlib import Path

class Reader:
    def __init__(self, data): self.data, self.pos = data, 0
    def take(self, n):
        if n < 0 or self.pos+n > len(self.data): raise ValueError('truncated field')
        out=self.data[self.pos:self.pos+n]; self.pos+=n; return out
    def num(self, fmt): return struct.unpack('<'+fmt,self.take(struct.calcsize('<'+fmt)))[0]
    def string(self): return self.take(self.num('H')).decode('utf-8')
    def value(self, code):
        if code == 86:
            count=self.num('I')
            if count > len(self.data)//8: raise ValueError('invalid pointer vector')
            return [self.num('Q') for _ in range(count)]
        if code == 85: return self.num('Q')
        if code in {2,3,5,6,7,8,9,11,12,20}:
            if code==12: return self.string()
            if code==20: return {'value':self.num('I'),'name':self.string()}
            return self.num({2:'B',3:'H',5:'I',6:'I',7:'Q',8:'q',9:'f',11:'B'}[code])
        raise ValueError('unsupported field encoding '+str(code))

def inspect(data):
    schemas={}; objects=[]; scope=0; definitions=[]
    for m in re.finditer(rb'SGD[Dds]',data):
        p=m.start()
        if p+12>len(data): continue
        version,size=struct.unpack_from('<II',data,p+4)
        if version!=1 or p+12+size>len(data): continue
        payload=data[p+12:p+12+size]
        if m.group()==b'SGDD': scope=p; schemas={}; continue
        r=Reader(payload)
        try:
            ident=r.num('Q')
            if m.group()==b'SGDd':
                kind=r.num('I'); name=r.string(); count=r.num('I'); fields=[]
                if count>1000: raise ValueError('invalid schema field count')
                for _ in range(count): fields.append((r.string(),r.num('H')))
                if r.pos!=len(payload): raise ValueError('schema trailing bytes')
                schemas[ident]={'name':name,'fields':fields}
                definitions.append({'offset':p,'scope':scope,'id':ident,**schemas[ident]})
            else:
                typeid=r.num('Q'); schema=schemas.get(typeid)
                obj={'offset':p,'end':p+12+size,'scope':scope,'id':ident,'type_id':typeid,
                     'type':schema['name'] if schema else None,'fields':{},'complete':False}
                if schema:
                    try:
                        for name,code in schema['fields']: obj['fields'][name]=r.value(code)
                        if r.pos!=len(payload): raise ValueError(f'{len(payload)-r.pos} trailing bytes')
                        obj['complete']=True
                    except (ValueError,UnicodeError,struct.error) as e: obj['error']=str(e)
                objects.append(obj)
        except (ValueError,UnicodeError,struct.error): continue
    byid={(o['scope'],o['id']):o for o in objects}
    def ref(o, key): return byid.get((o['scope'],o['fields'].get(key)))
    inventory=[]
    for group in objects:
        if group['type']!='Savegame::Inventory::Group' or not group['complete']: continue
        for cid in group['fields'].get('m_ItemContainers',[]):
            container=byid.get((group['scope'],cid))
            if not container or not container['complete']: continue
            for iid in container['fields'].get('m_Items',[]):
                item=byid.get((group['scope'],iid))
                if not item: continue
                itemid=ref(item,'m_Id')
                name=itemid['fields'].get('m_NameId') if itemid else None
                inventory.append({'group':group['fields']['m_Type']['name'],
                    'container':container['fields']['m_Type']['name'],
                    'subtype':container['fields']['m_SubType']['name'],
                    'name':name,'offset':item['offset'],'id':item['id'],
                    'complete':item['complete'],'fields':item['fields']})
    brooms=[i for i in inventory if i['name'] and 'broom' in i['name'].lower()]
    return {'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),
        'version':(re.search(rb'EVersion::[A-Za-z0-9_]+',data).group().decode() if re.search(rb'EVersion::[A-Za-z0-9_]+',data) else 'Unknown'),
        'schemas':definitions,'objects':objects,'inventory':inventory,'brooms':brooms}

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('save'); parser.add_argument('--json')
    args=parser.parse_args()
    if args.json and Path(args.json).resolve()==Path(args.save).resolve():
        parser.error('JSON output must be different from the input save')
    result=inspect(Path(args.save).read_bytes())
    print('Version:',result['version']);print('Objects:',len(result['objects']))
    print('Fully decoded:',sum(o['complete'] for o in result['objects']))
    print('Inventory entries:',len(result['inventory']))
    print('Containers:',dict(collections.Counter((i['group']+'/'+i['container']+'/'+i['subtype']) for i in result['inventory'])))
    print('Brooms:',json.dumps(result['brooms'],indent=2))
    if args.json: Path(args.json).write_text(json.dumps(result,indent=2,allow_nan=False))
