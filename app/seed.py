"""Демо-данные: python -m app.seed

Создаёт пять участников (пароль у всех santa2026), группу и исключение между супругами.
Повторный запуск ничего не дублирует.
"""
import secrets
from datetime import timedelta

from sqlalchemy import select

from .auth import hash_password
from .db import SessionLocal
from .logic import today
from .models import Exclusion, Group, Member, User, Wish

PASSWORD = "santa2026"
PEOPLE = [
    ("aruzhan@demo.kz", "Аружан", "горы, кофе, керамика", "S, обувь 37", ["Термос", "Книга про Алматы"], ["Сладкое"]),
    ("timur@demo.kz", "Тимур", "футбол, настолки", "L, обувь 43", ["Настольная игра", "Беспроводная зарядка"], ["Носки"]),
    ("dana@demo.kz", "Дана", "йога, растения", "M, обувь 38", ["Коврик для йоги", "Суккулент"], ["Парфюм"]),
    ("aidar@demo.kz", "Айдар", "фото, путешествия", "L, обувь 42", ["Штатив", "Рюкзак"], []),
    ("aigerim@demo.kz", "Айгерим", "рисование, чай", "S, обувь 36", ["Скетчбук", "Набор чая"], ["Кружки"]),
]
GROUP_TITLE = "Новый год в офисе"


def get_or_create_user(db, email, name):
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        user = User(email=email, name=name, password_hash=hash_password(PASSWORD), language="ru")
        db.add(user)
        db.flush()
    return user


def main():
    with SessionLocal() as db:
        users = [get_or_create_user(db, email, name) for email, name, *_ in PEOPLE]
        group = db.scalar(select(Group).where(Group.title == GROUP_TITLE, Group.owner_id == users[0].id))
        if not group:
            group = Group(
                title=GROUP_TITLE,
                budget=10000,
                currency="KZT",
                draw_date=today() + timedelta(days=7),
                gift_date=today() + timedelta(days=14),
                invite_code=secrets.token_urlsafe(6),
                owner_id=users[0].id,
            )
            db.add(group)
            db.flush()
            for user, (_, _, interests, sizes, wishes, anti) in zip(users, PEOPLE):
                db.add(Member(group_id=group.id, user_id=user.id, interests=interests, sizes=sizes))
                db.add_all(Wish(group_id=group.id, user_id=user.id, title=t) for t in wishes)
                db.add_all(Wish(group_id=group.id, user_id=user.id, title=t, is_anti_wish=True) for t in anti)
            aidar, aigerim = users[3], users[4]
            db.add(Exclusion(group_id=group.id, giver_id=aidar.id, receiver_id=aigerim.id))
            db.add(Exclusion(group_id=group.id, giver_id=aigerim.id, receiver_id=aidar.id))
        db.commit()
        print(f"Группа «{group.title}», код приглашения: {group.invite_code}")
        print(f"Организатор: {PEOPLE[0][0]}, пароль у всех: {PASSWORD}")
        print("Айдар и Айгерим — супруги, друг другу не дарят")


if __name__ == "__main__":
    main()
