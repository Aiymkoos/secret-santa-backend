"""Демо-данные: python -m app.seed [--reset]

Создаёт пять участников (пароль у всех santa2026) и две группы:
«Новый год в офисе» ждёт жеребьёвки, в ней исключение между супругами Айдаром и Айгерим;
«Семья» уже разыграна, сегодня день вручения, поэтому сразу видны получатель, чат, статусы и раскрытие.
С --reset обе группы создаются заново, например в день показа.
"""
import secrets
import sys
from datetime import timedelta

from sqlalchemy import select

from .auth import hash_password
from .db import SessionLocal
from .draw import make_assignments
from .logic import today
from .models import Assignment, Exclusion, Group, Member, User, Wish

PASSWORD = "santa2026"
PEOPLE = [
    ("aruzhan@demo.kz", "Аружан", "горы, кофе, керамика", "S, обувь 37", ["Термос", "Книга про Алматы"], ["Сладкое"]),
    ("timur@demo.kz", "Тимур", "футбол, настолки", "L, обувь 43", ["Настольная игра", "Беспроводная зарядка"], ["Носки"]),
    ("dana@demo.kz", "Дана", "йога, растения", "M, обувь 38", ["Коврик для йоги", "Суккулент"], ["Парфюм"]),
    ("aidar@demo.kz", "Айдар", "фото, путешествия", "L, обувь 42", ["Штатив", "Рюкзак"], []),
    ("aigerim@demo.kz", "Айгерим", "рисование, чай", "S, обувь 36", ["Скетчбук", "Набор чая"], ["Кружки"]),
]
OFFICE = "Новый год в офисе"
FAMILY = "Семья"


def get_or_create_user(db, email, name):
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        user = User(email=email, name=name, password_hash=hash_password(PASSWORD), language="ru")
        db.add(user)
        db.flush()
    return user


def add_group(db, title, owner, users, draw_in, gift_in, budget):
    group = Group(
        title=title,
        budget=budget,
        currency="KZT",
        draw_date=today() + timedelta(days=draw_in),
        gift_date=today() + timedelta(days=gift_in),
        invite_code=secrets.token_urlsafe(6),
        owner_id=owner.id,
    )
    db.add(group)
    db.flush()
    for user, (_, _, interests, sizes, wishes, anti) in zip(users, PEOPLE):
        db.add(Member(group_id=group.id, user_id=user.id, interests=interests, sizes=sizes))
        db.add_all(Wish(group_id=group.id, user_id=user.id, title=t) for t in wishes)
        db.add_all(Wish(group_id=group.id, user_id=user.id, title=t, is_anti_wish=True) for t in anti)
    return group


def main(reset=False):
    with SessionLocal() as db:
        users = [get_or_create_user(db, email, name) for email, name, *_ in PEOPLE]
        owner = users[0]
        existing = {g.title: g for g in db.scalars(select(Group).where(Group.owner_id == owner.id, Group.title.in_([OFFICE, FAMILY])))}
        if reset:
            for group in existing.values():
                db.delete(group)
            db.flush()
            existing = {}

        office = existing.get(OFFICE)
        if not office:
            office = add_group(db, OFFICE, owner, users, draw_in=7, gift_in=14, budget=10000)
            aidar, aigerim = users[3], users[4]
            db.add(Exclusion(group_id=office.id, giver_id=aidar.id, receiver_id=aigerim.id))
            db.add(Exclusion(group_id=office.id, giver_id=aigerim.id, receiver_id=aidar.id))

        family = existing.get(FAMILY)
        if not family:
            family = add_group(db, FAMILY, owner, users, draw_in=0, gift_in=0, budget=15000)
            for giver, receiver in make_assignments([u.id for u in users], set()).items():
                db.add(Assignment(group_id=family.id, giver_id=giver, receiver_id=receiver))
            family.status = "drawn"
        db.commit()

        print(f"«{office.title}»: ждёт жеребьёвки, код {office.invite_code}, Айдар и Айгерим друг другу не дарят")
        print(f"«{family.title}»: жеребьёвка прошла, сегодня день вручения, код {family.invite_code}")
        print("Аккаунты: " + ", ".join(email for email, *_ in PEOPLE) + f"; пароль у всех {PASSWORD}")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
