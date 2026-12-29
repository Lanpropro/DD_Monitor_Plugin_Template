"""只处理快照数据。这个模块可在没有 Qt 和宿主的环境中测试。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Room:
    platform: str
    room_id: str
    name: str
    live: bool | None
    image: str = ''


DEMO = (
    Room('bilibili', '10001', '桃子电台', True, 'cat.png'),
    Room('bilibili', '10002', '企鹅放映室', True, 'penguin.png'),
    Room('bilibili', '10003', '小狐狸的画室', False, 'fox.png'),
    Room('bilibili', '10004', '北岛小熊', None, 'bear.png'),
    Room('bilibili', '10005', '晚风音乐社', False),
)


def from_snapshot(items):
    rooms = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        platform = str(item.get('platform') or '').strip()
        room_id = str(item.get('room_id') or '').strip()
        key = platform, room_id
        if not platform or not room_id or key in rooms:
            continue
        name = str(item.get('uname') or '').strip() or room_id
        live = item.get('live')
        rooms[key] = Room(platform, room_id, name, live if isinstance(live, bool) else None)
    return tuple(rooms.values())


def filter_rooms(rooms, query, status, matches, cancelled):
    states = {'live': True, 'offline': False, 'unknown': None}
    result = []
    for room in rooms:
        if cancelled.is_set():
            return ()
        if status != 'all' and room.live is not states[status]:
            continue
        if not query or matches(f'{room.name} {room.platform} {room.room_id}', query):
            result.append(room)
    return () if cancelled.is_set() else tuple(result)
