"""Read-only source-page JSON-LD and Numista banknote proposals."""
from html.parser import HTMLParser
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode
import json,re
from .online_metadata import origin
from .collection_specs import SPECS,validate_fields

TYPES={'recipeinator':{'Recipe'},'gameinator':{'VideoGame','Game','BoardGame'},
       'pictureinator':{'ImageObject','Photograph'},'videoinator':{'VideoObject'}}
FIELDS={
 'recipeinator':{'author':'author','recipeCuisine':'cuisine','recipeIngredient':'ingredients','recipeInstructions':'method',
                  'description':'description','recipeYield':'yield'},
 'gameinator':{'author':'developer','publisher':'publisher','gamePlatform':'platform','genre':'genre','description':'description'},
 'pictureinator':{'creator':'creator','copyrightNotice':'rights','license':'rights','caption':'caption'},
 'videoinator':{'creator':'creator','author':'creator','contentLocation':'location'},
}
ALLOWED={module:{'title','source_url',*mapping.values(), *({'hero_image'} if module=='recipeinator' else {'cover_url'} if module=='gameinator' else {'thumbnail_url'} if module=='videoinator' else set())} for module,mapping in FIELDS.items()}


def text(value):
    if isinstance(value,list):return '\n'.join(filter(None,(text(v) for v in value)))
    if isinstance(value,dict):return text(value.get('name') or value.get('text') or value.get('itemListElement') or value.get('url'))
    return str(value).strip() if isinstance(value,(str,int,float)) and not isinstance(value,bool) else ''


def parse_page(module,html,url):
    class Parser(HTMLParser):
        def __init__(self):super().__init__();self.active=False;self.parts=[];self.blocks=[]
        def handle_starttag(self,tag,attrs):
            if tag=='script' and dict(attrs).get('type','').lower()=='application/ld+json':self.active=True;self.parts=[]
        def handle_data(self,data):
            if self.active:self.parts.append(data)
        def handle_endtag(self,tag):
            if tag=='script' and self.active:self.blocks.append(''.join(self.parts));self.active=False
    parser=Parser();parser.feed(html);records=[]
    def walk(v,depth=0):
        if depth>20:return
        if isinstance(v,list):
            for entry in v:walk(entry,depth+1)
        elif isinstance(v,dict):
            kind=v.get('@type',[]);kind=[kind] if isinstance(kind,str) else kind
            if set(kind)&TYPES[module] and text(v.get('name')):
                fields={'title':text(v['name']),'source_url':url}
                for source,target in FIELDS[module].items():
                    if text(v.get(source)):fields[target]=text(v[source])
                image=v.get('image') or v.get('thumbnailUrl')
                image=image[0] if isinstance(image,list) and image else image
                image=image.get('url') or image.get('contentUrl') if isinstance(image,dict) else image
                key={'recipeinator':'hero_image','gameinator':'cover_url','videoinator':'thumbnail_url'}.get(module)
                if key and isinstance(image,str) and image.startswith('https://'):fields[key]=image
                allowed={'title','source_url'}|{f.key for f in SPECS[module].fields}
                fields={k:v for k,v in fields.items() if k in allowed}
                validate_fields(SPECS[module],fields);records.append(fields)
            for value in v.values():
                if isinstance(value,(list,dict)):walk(value,depth+1)
    for block in parser.blocks:
        try:walk(json.loads(block))
        except json.JSONDecodeError:continue
    return records[:30]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('This website redirects. Enter and approve its final HTTPS address instead.')


def fetch_page(module,url):
    origin(url)
    with build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'Media-inator metadata/1.0','Accept':'text/html'}),timeout=15) as response:
        data=response.read(3_000_001)
    if len(data)>3_000_000:raise ValueError('Source page exceeds the download limit.')
    return parse_page(module,data.decode('utf-8',errors='replace'),url)


def banknote_search(query,get):
    query=query.strip()
    if not query or len(query)>500:raise ValueError('Enter a title or Numista identifier.')
    ident=re.fullmatch(r'(?:N#\s*)?(\d+)',query,re.I)
    values=[get('/types/'+ident[1]+'?lang=en')] if ident else get('/types?'+urlencode(dict(q=query,category='banknote',count=30))).get('types',[])
    return [v for v in values if v.get('category')=='banknote' and str(v.get('id','')).isdigit()]


BANKNOTE_FIELDS={'title','country','issuer','denomination','currency','material','years','catalogue','obverse','reverse','obverse_url','reverse_url','source_url'}
def banknote_details(ident,get):
    if not str(ident).isdigit():raise ValueError('Invalid Numista identifier.')
    value=get('/types/'+str(ident)+'?lang=en')
    if value.get('category')!='banknote':raise ValueError('Select a banknote catalog entry.')
    from .coin_metadata import text as coin_text
    denomination=value.get('value') or {}
    fields=dict(title=coin_text(value.get('title')),country=coin_text(value.get('issuer')),material=coin_text(value.get('composition')),
                denomination=coin_text(denomination),currency=coin_text(denomination.get('currency')),
                source_url='https://en.numista.com/catalogue/note'+str(ident)+'.html')
    fields['catalogue']='; '.join(' '.join(filter(None,(coin_text(r.get('catalogue')),coin_text(r.get('number'))))) for r in value.get('references',[]) if isinstance(r,dict))
    for side in ('obverse','reverse'):
        data=value.get(side) or {}
        fields[side]=coin_text(data.get('description'));fields[side+'_url']=coin_text(data.get('picture'))
    fields={k:v for k,v in fields.items() if v};validate_fields(SPECS['currencyinator'],fields)
    return fields
