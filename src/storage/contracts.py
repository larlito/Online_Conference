"""Абстрактные контракты хранилищ для сервисного слоя."""

from abc import ABC
from abc import abstractmethod
from datetime import datetime

from src.accounts import Account
from src.conferences.room import Room
from src.storage.models import AccountRow
from src.storage.models import MeetingRow
from src.storage.models import SessionRow


class AccountRepository(ABC):
    """Операции с учётными записями, разрешениями и токенами."""

    @abstractmethod
    def find(self, email: str) -> AccountRow | None:
        """Находит учётную запись по адресу и защищает от конкурентного изменения."""

    @abstractmethod
    def add(self, account: Account) -> None:
        """Добавляет новый профиль в текущую единицу работы."""

    @abstractmethod
    def open_session(self, token: str, email: str, expires_at: datetime) -> None:
        """Регистрирует ключ и срок действия входа."""

    @abstractmethod
    def find_session(self, token: str) -> SessionRow | None:
        """Проверяет, есть ли запись сессии для предъявленного токена."""

    @abstractmethod
    def revoke(self, email: str) -> None:
        """Отзывает все сессии указанного профиля."""


class RoomRepository(ABC):
    """Операции чтения и создания встреч в текущей единице работы."""

    @abstractmethod
    def add(self, room: Room) -> None:
        """Добавляет встречу и присваивает ей номер."""

    @abstractmethod
    def find(self, meeting_id: int) -> MeetingRow | None:
        """Возвращает встречу с данными комнаты по её номеру."""

    @abstractmethod
    def owned(self, email: str) -> list[MeetingRow]:
        """Возвращает встречи указанного организатора."""

    @abstractmethod
    def by_invite(self, invite: str) -> MeetingRow | None:
        """Возвращает встречу по коду приглашения."""

    @abstractmethod
    def guest_id(self, meeting_id: int, token: str) -> int | None:
        """Проверяет гостевой ключ и возвращает номер заявки."""
