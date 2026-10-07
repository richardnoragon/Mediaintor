"""Suite-wide personal ratings: whole stars, or None for no rating."""
import hashlib
import json
from pathlib import Path

from .activity import locked
from .import_store import atomic_json


def validate_rating(value):
    if value is not None and (type(value) is not int or not 1 <= value <= 5):
        raise ValueError('Rating must be a whole number from 1 to 5, or no rating.')
    return value


def stars(value):
    validate_rating(value)
    return '★' * value + '☆' * (5 - value) if value is not None else '-----'


class BookRatingStore:
    """Personal book ratings outside Calibre, isolated by library and profile."""
    def __init__(self, root, library, library_uuid, profile_id, database=None):
        self.identity = dict(library=str(Path(library).resolve()), library_uuid=library_uuid, profile_id=profile_id)
        digest = hashlib.sha256(json.dumps(self.identity, sort_keys=True).encode()).hexdigest()
        self.folder = Path(root) / digest
        self.path = self.folder / 'ratings.json'
        self.database = None
        if database is not None:
            from .book_store import BookStore
            self.database = BookStore(database)

    def load(self):
        if self.database is not None:
            if not self.database.migrated(self.path):
                self.database.migrate_ratings(self.path, self.identity, self.load_legacy())
            return self.database.ratings(self.identity)
        return self.load_legacy()

    def load_legacy(self):
        try:
            data = json.loads(self.path.read_text())
        except FileNotFoundError:
            return {}
        if not isinstance(data, dict) or data.get('schema') != 1 or data.get('identity') != self.identity:
            raise ValueError('Unsupported book ratings or library identity; existing file preserved.')
        ratings = data.get('ratings')
        if not isinstance(ratings, dict) or any(not isinstance(key, str) or not key for key in ratings):
            raise ValueError('Invalid book ratings; existing file preserved.')
        for value in ratings.values():
            validate_rating(value)
        return ratings

    def set(self, book_uuid, rating):
        validate_rating(rating)
        if not isinstance(book_uuid, str) or not book_uuid:
            raise ValueError('A stable book identity is required to save a rating.')
        if self.database is not None:
            self.load()  # Complete migration before accepting the first new edit.
            return self.database.set_rating(self.identity, book_uuid, rating)
        with locked(self.folder):
            ratings = self.load()
            if rating is None:
                ratings.pop(book_uuid, None)
            else:
                ratings[book_uuid] = rating
            atomic_json(self.path, dict(schema=1, identity=self.identity, ratings=ratings))
        return ratings
