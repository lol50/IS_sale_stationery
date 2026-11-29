from __future__ import annotations

import re
from typing import Sequence

from app.db.session import session_scope
from app.models.supplier import Supplier
from app.repositories.supplier_repository import SupplierRepository
from app.services.auth_service import CurrentUser
from app.services.exceptions import NotFoundError, ValidationError
from app.services.permissions import ensure_admin

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate(name: str, contact_person: str, phone: str, email: str, address: str) -> None:
    if not name.strip():
        raise ValidationError("Название поставщика не может быть пустым.")
    if not contact_person.strip():
        raise ValidationError("Укажите контактное лицо.")
    if not phone.strip():
        raise ValidationError("Укажите телефон.")
    if not address.strip():
        raise ValidationError("Укажите адрес.")
    if email.strip() and not _EMAIL_RE.match(email.strip()):
        raise ValidationError("Некорректный формат email.")


class SupplierService:
    def __init__(self) -> None:
        self._suppliers = SupplierRepository()

    def list_suppliers(self) -> Sequence[Supplier]:
        with session_scope() as session:
            suppliers = self._suppliers.list_all(session)
            session.expunge_all()
            return suppliers

    def create(
        self,
        actor: CurrentUser,
        name: str,
        contact_person: str,
        phone: str,
        email: str,
        address: str,
    ) -> Supplier:
        ensure_admin(actor)
        _validate(name, contact_person, phone, email, address)
        with session_scope() as session:
            supplier = self._suppliers.add(
                session,
                Supplier(
                    name=name.strip(),
                    contact_person=contact_person.strip(),
                    phone=phone.strip(),
                    email=email.strip(),
                    address=address.strip(),
                ),
            )
            session.expunge(supplier)
            return supplier

    def update(
        self,
        actor: CurrentUser,
        supplier_id: int,
        name: str,
        contact_person: str,
        phone: str,
        email: str,
        address: str,
    ) -> Supplier:
        ensure_admin(actor)
        _validate(name, contact_person, phone, email, address)
        with session_scope() as session:
            supplier = self._suppliers.get_by_id(session, supplier_id)
            if supplier is None:
                raise NotFoundError("Поставщик не найден.")
            supplier.name = name.strip()
            supplier.contact_person = contact_person.strip()
            supplier.phone = phone.strip()
            supplier.email = email.strip()
            supplier.address = address.strip()
            session.flush()
            session.expunge(supplier)
            return supplier

    def delete(self, actor: CurrentUser, supplier_id: int) -> None:
        ensure_admin(actor)
        with session_scope() as session:
            supplier = self._suppliers.get_by_id(session, supplier_id)
            if supplier is None:
                raise NotFoundError("Поставщик не найден.")
            if supplier.purchases:
                raise ValidationError(
                    "Нельзя удалить поставщика, у которого есть зарегистрированные поставки."
                )
            self._suppliers.delete(session, supplier)
