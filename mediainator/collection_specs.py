"""Domain definitions for the Hub's seven collection modules."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str = 'text'
    choices: tuple = ()


@dataclass(frozen=True)
class CollectionSpec:
    id: str
    name: str
    singular: str
    description: str
    fields: tuple
    statuses: tuple
    extensions: tuple
    sample: dict


IMAGES = ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.tif', '.tiff')
DOCUMENTS = ('.pdf', '.txt', '.md', '.rtf', '.doc', '.docx', '.odt', '.xls', '.xlsx', '.ods', '.ppt', '.pptx', '.odp')
VIDEOS = ('.mp4', '.mkv', '.mov', '.avi', '.webm', '.m4v', '.mpeg', '.mpg', '.mts', '.m2ts', '.3gp')

SPECS = {
    'organizeinator': CollectionSpec('organizeinator', 'Organize-inator', 'organization batch',
        'Organize documents, videos and music with previews and undo',
        (Field('batch', 'Batch ID'),), ('Completed', 'Undone'), (),
        dict(title='Organization history', status='Completed')),
    'gameinator': CollectionSpec('gameinator', 'Game-inator', 'game', 'Video and tabletop games, platforms and owned editions', (
        Field('kind', 'Game type', 'choice', ('Video game', 'Board game', 'Card game', 'Role-playing game', 'Other')),
        Field('platform', 'Platform / system'), Field('developer', 'Developer / designer'), Field('publisher', 'Publisher'),
        Field('year', 'Release year', 'year'), Field('genre', 'Genre'), Field('edition', 'Edition'),
        Field('players', 'Players'), Field('play_time', 'Playing time (minutes)', 'integer'),
        Field('store_url', 'Store / reference URL', 'url'), Field('location', 'Shelf / digital library'),
    ), ('Backlog', 'Playing', 'Completed', 'On hold', 'Wishlist'), DOCUMENTS + IMAGES + ('.zip', '.iso'),
        dict(title='Example board game', kind='Board game', players='2–4', status='Backlog')),
    'documentinator': CollectionSpec('documentinator', 'Document-inator', 'document', 'Manuals, letters, forms and office documents', (
        Field('kind', 'Document type', 'choice', ('Manual', 'Letter', 'Form', 'Report', 'Invoice', 'Certificate', 'Other')),
        Field('author', 'Author / organization'), Field('document_date', 'Document date', 'date'),
        Field('reference', 'Reference number'), Field('version', 'Version'), Field('language', 'Language'),
        Field('folder', 'Collection / folder'), Field('source_url', 'Source URL', 'url'),
    ), ('Inbox', 'To review', 'Active', 'Archived'), DOCUMENTS + IMAGES,
        dict(title='Example appliance manual', kind='Manual', status='Inbox')),
    'stampinator': CollectionSpec('stampinator', 'Stamp-inator', 'stamp', 'Stamp issues, variants and physical collection details', (
        Field('country', 'Country / territory'), Field('year', 'Issue year', 'year'), Field('series', 'Series'),
        Field('catalogue', 'Catalogue / number'), Field('denomination', 'Denomination'), Field('currency', 'Currency'),
        Field('issue_date', 'Issue date', 'date'), Field('theme', 'Theme / subjects'), Field('designer', 'Designer'),
        Field('printing', 'Printing method'), Field('image_url', 'Catalog image URL', 'url'), Field('image_path', 'Downloaded image'),
        Field('source_url', 'Source URL', 'url'), Field('source_id', 'Source ID'), Field('metadata_source', 'Metadata source'),
        Field('metadata_downloaded', 'Metadata downloaded (UTC)'),
        Field('condition', 'Condition', 'choice', ('Mint never hinged', 'Mint hinged', 'Used', 'On cover', 'Other')),
        Field('perforation', 'Perforation'), Field('watermark', 'Watermark'), Field('quantity', 'Quantity', 'integer'),
        Field('location', 'Album / page / location'), Field('acquired', 'Acquisition date', 'date'),
        Field('price', 'Purchase price', 'decimal'), Field('price_currency', 'Purchase currency'),
    ), ('Owned', 'Wishlist', 'For exchange', 'Sold'), IMAGES + ('.pdf',),
        dict(title='Example commemorative stamp', country='Germany', status='Owned')),
    'recipeinator': CollectionSpec('recipeinator', 'Recipe-inator', 'recipe', 'Ingredients, cooking instructions and favourite recipes', (
        Field('cuisine', 'Cuisine'), Field('course', 'Course', 'choice', ('Main', 'Starter', 'Side', 'Dessert', 'Breakfast', 'Drink', 'Other')),
        Field('servings', 'Servings', 'integer'), Field('prep_minutes', 'Preparation (minutes)', 'integer'),
        Field('cook_minutes', 'Cooking (minutes)', 'integer'), Field('diet', 'Dietary labels'),
        Field('ingredients', 'Ingredients (one per line)', 'multiline'), Field('method', 'Method', 'multiline'),
        Field('source', 'Source / author'), Field('source_url', 'Source URL', 'url'),
    ), ('To try', 'Cooked', 'Favourite', 'Archived'), DOCUMENTS + IMAGES,
        dict(title='Example tomato toast', servings=2, ingredients='2 slices bread\n1 tomato\nOlive oil',
             method='Toast the bread. Slice the tomato and arrange on top. Drizzle with olive oil.', status='To try')),
    'videoinator': CollectionSpec('videoinator', 'Video-inator', 'video', 'Home videos and online videos such as YouTube', (
        Field('kind', 'Video type', 'choice', ('Home video', 'YouTube / online video', 'Tutorial', 'Recording', 'Other')),
        Field('creator', 'Creator / channel'), Field('recorded', 'Recorded / published date', 'date'),
        Field('event', 'Event / series'), Field('location', 'Filming location'), Field('people', 'People'),
        Field('duration', 'Duration (seconds)', 'integer'), Field('resolution', 'Resolution'),
        Field('source_url', 'Watch / source URL', 'url'),
    ), ('Unwatched', 'Watching', 'Watched', 'Archived'), VIDEOS + IMAGES,
        dict(title='Example family holiday', kind='Home video', status='Unwatched')),
    'pictureinator': CollectionSpec('pictureinator', 'Picture-inator', 'picture', 'Photographs, artwork and image collections', (
        Field('kind', 'Picture type', 'choice', ('Photograph', 'Artwork', 'Illustration', 'Scan', 'Screenshot', 'Other')),
        Field('creator', 'Photographer / artist'), Field('taken', 'Taken / created date', 'date'),
        Field('album', 'Album / collection'), Field('location', 'Location'), Field('people', 'People'),
        Field('dimensions', 'Pixel dimensions'), Field('camera', 'Camera / medium'), Field('rights', 'Rights / licence'),
        Field('source_url', 'Source URL', 'url'),
    ), ('Unsorted', 'Selected', 'Edited', 'Archived'), IMAGES,
        dict(title='Example landscape', kind='Photograph', album='Outdoors', status='Unsorted')),
    'coininator': CollectionSpec('coininator', 'Coin-inator', 'coin', 'Collectible coins, mint issues and collection records', (
        Field('country', 'Country / issuing authority'), Field('denomination', 'Denomination'), Field('currency', 'Currency'),
        Field('series', 'Series'), Field('year', 'Year / date as inscribed'), Field('years', 'Type year range'),
        Field('mint_mark', 'Mint mark'), Field('catalogue', 'Catalog references'), Field('composition', 'Composition'),
        Field('weight', 'Weight (g)', 'decimal'), Field('diameter', 'Diameter (mm)', 'decimal'),
        Field('thickness', 'Thickness (mm)', 'decimal'), Field('shape', 'Shape'), Field('edge', 'Edge', 'multiline'),
        Field('obverse', 'Obverse description', 'multiline'), Field('reverse', 'Reverse description', 'multiline'),
        Field('designer', 'Designer / engraver'), Field('mints', 'Mints'), Field('mintage', 'Mintage'),
        Field('issue_comments', 'Issue / variety information', 'multiline'),
        Field('obverse_url', 'Catalog obverse image URL', 'url'), Field('reverse_url', 'Catalog reverse image URL', 'url'),
        Field('numista_id', 'Numista type ID'), Field('issue_id', 'Numista issue ID'),
        Field('source_url', 'Catalog source URL', 'url'), Field('metadata_source', 'Metadata source'), Field('metadata_downloaded', 'Metadata downloaded (UTC)'),
        Field('acquired', 'Purchase date', 'date'), Field('acquisition_source', 'Purchase source'),
        Field('price', 'Purchase price', 'decimal'), Field('price_currency', 'Purchase currency'),
        Field('grade', 'Grade'), Field('grading_service', 'Grading service'), Field('certificate', 'Certification number'),
        Field('quantity', 'Quantity owned', 'integer'), Field('location', 'Storage location'),
    ), ('Owned', 'Wanted', 'Duplicate', 'For trade', 'Sold'), IMAGES + ('.pdf',),
        dict(title='Example 2 Euro coin', country='Germany', denomination='2 Euro', year='2006', status='Owned')),
    'currencyinator': CollectionSpec('currencyinator', 'Currency-inator', 'banknote', 'Collectible banknotes and paper money', (
        Field('country', 'Country / territory'), Field('issuer', 'Issuing authority / bank'),
        Field('denomination', 'Denomination'), Field('currency', 'Currency / monetary unit'),
        Field('kind', 'Note type', 'choice', ('Banknote', 'Emergency money / Notgeld', 'Military currency', 'Specimen', 'Proof', 'Other')),
        Field('series', 'Series'), Field('year', 'Year / date as printed'), Field('years', 'Issue year range'),
        Field('catalogue', 'Catalog references (Pick, etc.)'), Field('serial_number', 'Serial number'),
        Field('prefix', 'Serial prefix / suffix'), Field('signatures', 'Signatures'), Field('printer', 'Printer'),
        Field('material', 'Material (paper, polymer, etc.)'), Field('watermark', 'Watermark'),
        Field('security_features', 'Security features', 'multiline'),
        Field('width', 'Width (mm)', 'decimal'), Field('height', 'Height (mm)', 'decimal'),
        Field('obverse', 'Front / obverse description', 'multiline'), Field('reverse', 'Back / reverse description', 'multiline'),
        Field('issue_comments', 'Issue / variety information', 'multiline'), Field('source_url', 'Catalog source URL', 'url'),
        Field('acquired', 'Purchase date', 'date'), Field('acquisition_source', 'Purchase source'),
        Field('price', 'Purchase price', 'decimal'), Field('price_currency', 'Purchase currency'),
        Field('estimated_value', 'Estimated collector value', 'decimal'), Field('value_currency', 'Valuation currency'),
        Field('grade', 'Condition / grade'), Field('grading_service', 'Grading service'), Field('certificate', 'Certification number'),
        Field('quantity', 'Quantity owned', 'integer'), Field('location', 'Album / storage location'),
    ), ('Owned', 'Wanted', 'Duplicate', 'For trade', 'Sold'), IMAGES + ('.pdf',),
        dict(title='Example 20 Deutsche Mark banknote', country='Germany', denomination='20',
             currency='Deutsche Mark', kind='Banknote', quantity=1, status='Owned')),


}


def validate_fields(spec, raw):
    if not isinstance(raw, dict):
        raise ValueError('Invalid item fields.')
    fields = {f.key: f for f in spec.fields}
    unknown = set(raw) - set(fields) - {'title', 'status', 'tags', 'notes', 'rating'}
    if unknown:
        raise ValueError('Unknown fields: ' + ', '.join(sorted(unknown)))
    result = {}
    for key, value in raw.items():
        if key == 'rating':
            from .ratings import validate_rating
            result[key] = validate_rating(value)
            continue
        field = fields.get(key, Field(key, key))
        if value is None or value == '':
            continue
        if not isinstance(value, (str, int, float)) or isinstance(value, bool):
            raise ValueError(f'Invalid {field.label}.')
        text = str(value).strip()
        if not text:
            continue
        if len(text) > (100000 if field.kind == 'multiline' or key == 'notes' else 2000) or '\x00' in text:
            raise ValueError(f'{field.label} is too long or contains invalid characters.')
        if field.kind in ('integer', 'year'):
            if not text.isdigit() or int(text) > (9999 if field.kind == 'year' else 1000000):
                raise ValueError(f'{field.label} must be a whole number between 0 and {9999 if field.kind == "year" else 1000000}.')
            result[key] = int(text)
        elif field.kind in ('decimal', 'signed_decimal'):
            try:
                number = Decimal(text)
                if not number.is_finite() or abs(number) > Decimal('1000000000000') or (field.kind == 'decimal' and number < 0):
                    raise InvalidOperation
            except InvalidOperation:
                raise ValueError(f'{field.label} must be a valid decimal number.') from None
            result[key] = str(number)
        elif field.kind == 'choice':
            if text not in field.choices:
                raise ValueError(f'Choose a valid {field.label}.')
            result[key] = text
        elif field.kind == 'date':
            try:
                result[key] = date.fromisoformat(text).isoformat()
            except ValueError:
                raise ValueError(f'{field.label}: use YYYY-MM-DD.') from None
        elif field.kind == 'url':
            try:
                parsed = urlsplit(text)
                valid = parsed.scheme in ('http', 'https') and parsed.hostname and not parsed.username and not parsed.password
                valid = valid and not any(c.isspace() or ord(c) < 32 for c in text)
                parsed.port
            except ValueError:
                valid = False
            if not valid:
                raise ValueError(f'{field.label}: enter a complete HTTP or HTTPS URL.')
            result[key] = text
        else:
            result[key] = text
    if not result.get('title'):
        raise ValueError('Title is required.')
    result.setdefault('status', spec.statuses[0])
    if result['status'] not in spec.statuses:
        raise ValueError('Choose a valid status.')
    return result


def catalog_filename(module):
    # The previous financial catalog is retained separately and never reinterpreted as banknotes.
    return 'banknotes.sqlite' if module == 'currencyinator' else 'catalog.sqlite'
