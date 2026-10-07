import unittest
from unittest.mock import patch
from mediainator.book_metadata_download import search, details, incoming, fetch
from mediainator.metadata_choices import combine


class DownloadTests(unittest.TestCase):
    def test_google_mapping_and_missing_fields(self):
        fixture = {'items': [{'id': 'volume1', 'volumeInfo': {'title': 'Book', 'subtitle': 'Subtitle', 'authors': ['Writer'], 'categories': ['Fiction, adventure'], 'pageCount': 123, 'industryIdentifiers': [{'type': 'ISBN_13', 'identifier': '9781234567890'}]}}]}
        records = search('Google Books', 'a & b', lambda url: fixture)
        record = details(records[0])
        result = incoming(record)
        self.assertEqual(result['title'], 'Book: Subtitle')
        self.assertEqual(result['tags'], ['Fiction; adventure'])
        self.assertNotIn('cover', result)
        self.assertNotIn('series', result)
        for text in ('123', 'volume1', '9781234567890', 'Google Books', 'Downloaded (UTC)'):
            self.assertIn(text, result['comments'])
        self.assertNotIn('comments', incoming(record, False))

    def test_open_library_isbn_resolves_specific_edition(self):
        seen = []
        def get(url, **kwargs):
            seen.append(url)
            if '/isbn/' in url: return {'key': '/books/OL123M', 'title': 'Book'}
            if '/authors/' in url: return {'name': 'Actual edition author'}
            return {'title': 'Edition', 'authors': [{'key': '/authors/OL1A'}], 'publishers': ['Publisher'], 'number_of_pages': 321, 'languages': [{'key': '/languages/eng'}], 'isbn_13': ['9781234567890'], 'description': {'value': '<script>bad</script>'}}
        result = details(search('Open Library', '978-1234567890', get)[0], get)
        self.assertEqual(result['authors'], ['Actual edition author'])
        self.assertEqual(result['identifiers']['openlibrary'], 'OL123M')
        self.assertIn('/isbn/9781234567890.json', seen[0])
        self.assertIn('&lt;script&gt;', incoming(result)['comments'])
        self.assertNotIn('<script>', incoming(result)['comments'])

    def test_keep_overwrite_merge_preserve_personal_and_missing_data(self):
        existing = dict(title='Local', authors=['Me'], tags=['Personal'], series='Series', series_index=7, comments='My notes', cover='original', rating=5)
        new = incoming(dict(title='Remote', authors=['Other'], source='Open Library'), False)
        self.assertEqual(combine(existing, new, 'keep')[0], existing)
        replaced, _ = combine(existing, new, 'overwrite')
        for field in ('rating', 'series', 'series_index', 'comments', 'cover'):
            self.assertEqual(replaced[field], existing[field])
        merged, conflicts = combine(existing, new, 'merge')
        self.assertEqual(conflicts, ['title']); self.assertEqual(merged['authors'], ['Me', 'Other'])

    def test_bad_cover_retains_metadata_without_cover(self):
        def get(*args, **kwargs): raise OSError('offline')
        record = details(dict(source='Google Books', title='Book', cover='https://books.google.com/a'), get)
        self.assertIn('Cover unavailable', record['warning'])
        self.assertNotIn('cover', incoming(record))

    def test_bad_addresses_and_empty_queries_rejected(self):
        for url in ('file:///etc/passwd', 'http://openlibrary.org/a', 'https://evil.example/a'):
            with self.assertRaises(ValueError): fetch(url)
        with self.assertRaises(ValueError): search('Open Library', ' ')
        with self.assertRaises(ValueError): details(dict(source='Open Library', edition='../../etc'))

    def test_responses_bounded(self):
        class Response:
            url = 'https://openlibrary.org/search.json'
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit): return b'x' * limit
        with patch('mediainator.book_metadata_download.urlopen', return_value=Response()):
            with self.assertRaisesRegex(ValueError, 'limit'): fetch(Response.url)

    def test_no_results(self):
        self.assertEqual(search('Open Library', 'missing', lambda url: {}), [])
        self.assertEqual(search('Google Books', 'missing', lambda url: {}), [])


if __name__ == '__main__': unittest.main()
