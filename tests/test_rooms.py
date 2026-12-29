"""Offline regression tests for room snapshots, search and cancellation."""
from threading import Event
import unittest

from src.rooms import DEMO, Room, filter_rooms, from_snapshot


class RoomTests(unittest.TestCase):
    def test_demo_has_unique_room_keys(self):
        self.assertIsInstance(DEMO, tuple)
        self.assertEqual(len(DEMO), 5)
        self.assertEqual(len({(room.platform, room.room_id) for room in DEMO}), len(DEMO))

    def test_snapshot_skips_incomplete_rows_and_keeps_first_per_platform(self):
        rooms = from_snapshot([
            None, {'room_id': '11'}, {'platform': 'bilibili'},
            {'platform': 'bilibili', 'room_id': '11', 'uname': '小桃', 'live': True},
            {'platform': 'bilibili', 'room_id': '11', 'uname': '重复', 'live': False},
            {'platform': 'douyu', 'room_id': '11', 'live': False},
        ])
        self.assertEqual(rooms, (
            Room('bilibili', '11', '小桃', True),
            Room('douyu', '11', '11', False),
        ))

    def test_uncertain_status_is_not_live_or_offline(self):
        rooms = from_snapshot([
            {'platform': 'bilibili', 'room_id': str(i), 'live': value}
            for i, value in enumerate([True, False, 1, 0, 'false', None], start=1)
        ])
        for room in rooms[2:]:
            self.assertIsNone(room.live)
        for status, expected in [('all', rooms), ('live', rooms[:1]),
                                 ('offline', rooms[1:2]), ('unknown', rooms[2:])]:
            with self.subTest(status=status):
                self.assertEqual(filter_rooms(rooms, '', status, lambda *_: True, Event()), expected)

    def test_search_combines_name_and_room_id_with_status(self):
        rooms = (Room('bilibili', '100', '海风电台', True),
                 Room('bilibili', '200', '海风电台', True),
                 Room('douyu', '100', '海风电台', False))

        def matches(text, query):
            return all(word in text for word in query.split())

        self.assertEqual(filter_rooms(rooms, '海风 100', 'live', matches, Event()), rooms[:1])
        self.assertEqual(filter_rooms(rooms, '小桃', 'all', matches, Event()), ())

    def test_cancellation_discards_partial_results(self):
        cancelled = Event()

        def matches(text, query):
            cancelled.set()
            return True

        self.assertEqual(filter_rooms(DEMO, 'test', 'all', matches, cancelled), ())
