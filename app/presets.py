"""Готовые пары ведущих по аудитории. Ключи образов совпадают с интерфейсом."""

from pydantic import BaseModel

from app.models import Host


class Pair(BaseModel):
    id: str
    title: str
    hosts: list[Host]


LOOKS = [
    {"id": "boris", "title": "Борис Андреевич"},
    {"id": "elena", "title": "Елена"},
    {"id": "dasha", "title": "Даша"},
    {"id": "artem", "title": "Артём"},
    {"id": "viktor", "title": "Виктор Сергеевич"},
    {"id": "irina", "title": "Ирина Павловна"},
]


def _host(host_id: str, look: str, role: str) -> Host:
    name = next(item["title"] for item in LOOKS if item["id"] == look)
    return Host(id=host_id, name=name, role=role, voice=look, look=look)


PAIRS = [
    Pair(
        id="exp",
        title="Опытные",
        hosts=[
            _host("expert", "boris", "наставник"),
            _host("host", "elena", "ведёт разговор"),
        ],
    ),
    Pair(
        id="young",
        title="После вуза",
        hosts=[
            _host("expert", "dasha", "старший специалист"),
            _host("host", "artem", "ведёт разговор"),
        ],
    ),
    Pair(
        id="lead",
        title="Руководители",
        hosts=[
            _host("expert", "viktor", "директор по развитию"),
            _host("host", "irina", "ведёт разговор"),
        ],
    ),
]
