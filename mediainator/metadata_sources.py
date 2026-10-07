"""Provider adapters returning proposals, never writing catalog records."""
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlencode, quote
from uuid import UUID
import re


def clean(value):
    class Text(HTMLParser):
        def __init__(self): super().__init__(); self.parts=[]
        def handle_data(self, data): self.parts.append(data)
        def handle_endtag(self, tag):
            if tag in ('p','div','jats:p'): self.parts.append('\n')
    parser=Text(); parser.feed(str(value or '')); return ''.join(parser.parts).strip()


def nonempty(values):
    return {k:v for k,v in values.items() if v not in (None, '', [], {})}


def provenance(provider, identity, url):
    return dict(source=provider, source_id=str(identity), source_url=url, downloaded_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'))


def year(date):
    value = str(date or '')
    return int(value[:4]) if re.match(r'^\d{4}', value) else None


def names(values):
    return [v['name'] for v in values or [] if isinstance(v,dict) and v.get('name')]


def movie_record(v):
    identity = str(v['id']); credits=v.get('credits', {}); crew=credits.get('crew', [])
    extra = provenance('TMDb', identity, 'https://www.themoviedb.org/movie/' + identity)
    extra.update(nonempty(dict(imdb_id=v.get('imdb_id'), tmdb_id=identity, release_date=v.get('release_date'),
        tagline=v.get('tagline'), languages=names(v.get('spoken_languages')), countries=names(v.get('production_countries')),
        collection=(v.get('belongs_to_collection') or {}).get('name'),
        writers=[c['name'] for c in crew if c.get('department') == 'Writing' and c.get('name')],
        producers=[c['name'] for c in crew if c.get('job') == 'Producer' and c.get('name')],
        composers=[c['name'] for c in crew if c.get('job') == 'Original Music Composer' and c.get('name')],
        keywords=names(v.get('keywords',{}).get('keywords')))))
    for field,path in [('poster_url',v.get('poster_path')),('backdrop_url',v.get('backdrop_path'))]:
        if path and re.fullmatch(r'/[A-Za-z0-9._-]+',path): extra[field]='https://image.tmdb.org/t/p/w780'+path
    return nonempty(dict(title=v.get('title'), original_title=v.get('original_title'), year=year(v.get('release_date')),
        runtime=v.get('runtime') or None, directors=[c['name'] for c in crew if c.get('job')=='Director' and c.get('name')],
        cast=names(credits.get('cast'))[:100], genres=names(v.get('genres')), synopsis=clean(v.get('overview')), catalog_metadata=extra))


def artists(credits):
    return [a.get('name') or a.get('artist',{}).get('name') for a in credits or [] if isinstance(a,dict) and (a.get('name') or a.get('artist',{}).get('name'))]


def music_record(v):
    identity=str(UUID(v['id'])); group=v.get('release-group') or {}
    extra=provenance('MusicBrainz',identity,'https://musicbrainz.org/release/'+identity)
    tracks=[]
    for medium in v.get('media',[]):
        for track in medium.get('tracks',[]):
            recording=track.get('recording') or {}
            tracks.append(nonempty(dict(title=track.get('title') or recording.get('title'), disc=medium.get('position'), number=track.get('number'),
                duration_ms=track.get('length') or recording.get('length'), artists=artists(track.get('artist-credit') or recording.get('artist-credit')))))
    extra.update(nonempty(dict(musicbrainz_release_id=identity, musicbrainz_release_group_id=group.get('id'),
        release_date=v.get('date'), original_release_date=group.get('first-release-date'), release_country=v.get('country'),
        album_type=group.get('primary-type'), secondary_types=group.get('secondary-types'), barcode=v.get('barcode'),
        labels=[nonempty(dict(label=(i.get('label') or {}).get('name'), catalogue_number=i.get('catalog-number'))) for i in v.get('label-info',[])],
        tracks=tracks)))
    return nonempty(dict(title=v.get('title'), artists=artists(v.get('artist-credit')), year=year(group.get('first-release-date')),
        genres=names(v.get('genres') or group.get('genres')), catalog_metadata=extra))


def paper_record(v):
    doi=v.get('DOI',''); authors=[]; people=[]
    for person in v.get('author',[]):
        name=' '.join(filter(None,(person.get('given'),person.get('family')))) or person.get('name','')
        if name: authors.append(name)
        people.append(nonempty(dict(name=name, orcid=person.get('ORCID'), affiliations=names(person.get('affiliation')))))
    date=(v.get('published') or v.get('issued') or {}).get('date-parts',[[]])[0]
    extra=provenance('Crossref',doi,'https://doi.org/'+doi)
    extra.update(nonempty(dict(publication_date='-'.join(str(n).zfill(2) if i else str(n) for i,n in enumerate(date)),
        volume=v.get('volume'), issue=v.get('issue'), pages=v.get('page'), publisher=v.get('publisher'), language=v.get('language'),
        authors=people, publication_type=v.get('type'))))
    identifiers=[[scheme,val] for scheme in ('ISBN','ISSN') for val in v.get(scheme,[])]
    return nonempty(dict(title=clean((v.get('title') or [''])[0]), authors=authors, year=date[0] if date else None,
        venue=clean((v.get('container-title') or [''])[0]), doi=doi, url=v.get('URL'), abstract=clean(v.get('abstract')),
        keywords=v.get('subject'), identifiers=identifiers, catalog_metadata=extra))


WIKI='https://www.wikidata.org/w/api.php?'


def entity_get(ids,get):
    return get(WIKI+urlencode(dict(action='wbgetentities',ids='|'.join(ids),props='labels|claims',languages='en',format='json')))['entities']


def claim_values(entity,prop):
    claims=entity.get('claims',{}).get(prop,[])
    usable=[c for c in claims if c.get('rank')!='deprecated' and c.get('mainsnak',{}).get('snaktype')=='value']
    preferred=[c for c in usable if c.get('rank')=='preferred']
    return [c['mainsnak']['datavalue']['value'] for c in preferred or usable]


def stamp_record(entity, labels):
    identity=entity['id']
    kinds=[v.get('id') for v in claim_values(entity,'P31') if isinstance(v,dict)]
    if not set(kinds)&{'Q37930','Q16937116'}: raise ValueError('This entry is not classified as a postage stamp or stamp edition. Choose another result.')
    def label(prop): return '; '.join(labels.get(v.get('id'),v.get('id','')) for v in claim_values(entity,prop) if isinstance(v,dict) and v.get('id'))
    result=dict(title=entity.get('labels',{}).get('en',{}).get('value',''),country=label('P17') or label('P495'),
        series=label('P179') or label('P361'),catalogue='; '.join(str(v) for v in claim_values(entity,'P528') if isinstance(v,str)),theme=label('P180'),designer=label('P287'),printing=label('P2079'),
        source_id=identity,source_url='https://www.wikidata.org/wiki/'+identity,metadata_source='Wikidata',
        metadata_downloaded=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    dates=claim_values(entity,'P577') or claim_values(entity,'P571')
    if dates:
        date=dates[0]; precision=date.get('precision',0); raw=date.get('time','').lstrip('+')
        if precision>=9 and re.match(r'^\d{4}-',raw): result['year']=int(raw[:4])
        if precision>=11: result['issue_date']=raw[:10]
    face=claim_values(entity,'P3934')
    if face:
        result['denomination']=face[0].get('amount','').lstrip('+')
        unit=face[0].get('unit','').rsplit('/',1)[-1]
        if unit in labels: result['currency']=labels[unit]
    images=claim_values(entity,'P18')
    if images: result['image_url']='https://commons.wikimedia.org/wiki/Special:FilePath/'+quote(images[0])+'?width=800'
    return nonempty(result)


PROVIDERS={'movie':'TMDb','music':'MusicBrainz','paper':'Crossref','stamp':'Wikidata'}


def search(domain, query, get):
    query=query.strip()
    if not query or len(query)>500: raise ValueError('Enter a search or identifier of 1–500 characters.')
    if domain=='movie':
        data=get('https://api.themoviedb.org/3/search/movie?'+urlencode(dict(query=query,include_adult='false')))
        return [dict(id=v['id'],label=f"{v.get('title','')} — {v.get('release_date','')}") for v in data.get('results',[])]
    if domain=='music':
        data=get('https://musicbrainz.org/ws/2/release/?'+urlencode(dict(query=query,fmt='json',limit=20)))
        return [dict(id=v['id'],label=' — '.join([v.get('title',''),', '.join(artists(v.get('artist-credit'))),v.get('date',''),v.get('country',''),v.get('barcode','')])) for v in data.get('releases',[])]
    if domain=='paper':
        from .paper_model import clean_doi
        doi=clean_doi(query)
        if doi: values=[get('https://api.crossref.org/works/'+quote(doi,safe=''))['message']]
        else: values=get('https://api.crossref.org/works?'+urlencode({'query.bibliographic':query,'rows':20}))['message'].get('items',[])
        return [dict(id=v['DOI'],label=clean((v.get('title') or ['Untitled'])[0])+' — '+v['DOI']) for v in values if v.get('DOI')]
    if domain=='stamp':
        if re.fullmatch(r'Q\d+',query,re.I): return [dict(id=query.upper(),label=query.upper())]
        data=get(WIKI+urlencode(dict(action='wbsearchentities',search=query,language='en',type='item',limit=20,format='json')))
        return [dict(id=v['id'],label=v.get('label',v['id'])+' — '+v.get('description','')) for v in data.get('search',[])]
    raise ValueError('Unknown metadata domain.')


def details(domain, identity, get):
    if domain=='movie':
        if not str(identity).isdigit(): raise ValueError('Invalid TMDb ID.')
        return movie_record(get('https://api.themoviedb.org/3/movie/'+str(identity)+'?append_to_response=credits,keywords'))
    if domain=='music':
        identity=str(UUID(identity))
        fields=music_record(get('https://musicbrainz.org/ws/2/release/'+identity+'?fmt=json&inc=artists+artist-credits+recordings+labels+release-groups+genres'))
        try:
            art=get('https://coverartarchive.org/release/'+identity)
            front=next((v for v in art.get('images',[]) if v.get('front') and v.get('approved')),None)
            if front: fields['catalog_metadata']['cover_url']=front.get('thumbnails',{}).get('500') or front.get('image')
        except (ValueError,OSError): pass  # Artwork is optional; preserve the existing cover.
        return fields
    if domain=='paper': return paper_record(get('https://api.crossref.org/works/'+quote(str(identity),safe=''))['message'])
    if domain=='stamp':
        if not re.fullmatch(r'Q\d+',str(identity)): raise ValueError('Invalid Wikidata ID.')
        entity=entity_get([identity],get)[identity]; refs=set()
        for prop in ('P17','P495','P179','P361','P180','P287','P2079'):
            refs.update(v['id'] for v in claim_values(entity,prop) if isinstance(v,dict) and v.get('id'))
        for v in claim_values(entity,'P3934'):
            unit=v.get('unit','').rsplit('/',1)[-1]
            if re.fullmatch(r'Q\d+',unit): refs.add(unit)
        entities=entity_get(sorted(refs)[:50],get) if refs else {}
        labels={k:v.get('labels',{}).get('en',{}).get('value',k) for k,v in entities.items()}
        return stamp_record(entity,labels)
    raise ValueError('Unknown metadata domain.')
