from datetime import timedelta
import time

from sqlalchemy import select

from app import bot, config
from app.db import SessionLocal
from app.logic import today
from app.models import Assignment, DeliveryAddress, Exclusion, Group, Member, Notification, TelegramLinkCode, User, Wish
from app.telegram_link import redeem_code
from app.worker import process_queue


def signup(client, name):
    response = client.post('/api/auth/register', json={'name': name, 'email': f'{name}@example.com', 'password': 'test-pass-123'})
    assert response.status_code == 201
    return {'Authorization': 'Bearer ' + response.json()['access_token']}


def make_group(client, owner, others):
    payload = {'title': 'Group', 'description': 'Original', 'budget': 5000, 'draw_date': str(today() + timedelta(days=10)), 'gift_date': str(today() + timedelta(days=11))}
    response = client.post('/api/groups', headers=owner, json=payload)
    assert response.status_code == 201
    group = response.json()
    for member in others:
        assert client.post('/api/groups/join', headers=member, json={'code': group['invite_code']}).status_code == 200
    return group, payload


def test_group_management_and_member_cleanup(client):
    owner, member, outsider = (signup(client, n) for n in ('owner', 'member', 'outside'))
    group, payload = make_group(client, owner, [member])
    gid = group['id']
    member_id = client.get('/api/users/me', headers=member).json()['id']
    owner_id = client.get('/api/users/me', headers=owner).json()['id']
    assert client.patch(f'/api/groups/{gid}', headers=member, json=payload).status_code == 403
    payload['title'], payload['description'] = 'Updated', 'Group description'
    assert client.patch(f'/api/groups/{gid}', headers=owner, json=payload).json()['description'] == 'Group description'
    assert client.post(f'/api/groups/{gid}/wishlist', headers=member, json={'title': 'Tea'}).status_code == 201
    assert client.put(f'/api/groups/{gid}/delivery', headers=member, json={'city': 'City'}).status_code == 200
    assert client.post(f'/api/groups/{gid}/exclusions', headers=owner, json={'giver_id': owner_id, 'receiver_id': member_id}).status_code == 201
    assert client.delete(f'/api/groups/{gid}/members/{member_id}', headers=outsider).status_code == 404
    assert client.delete(f'/api/groups/{gid}/members/{member_id}', headers=owner).status_code == 204
    assert client.get(f'/api/groups/{gid}', headers=member).status_code == 404
    with SessionLocal() as db:
        assert not db.scalar(select(Wish).where(Wish.group_id == gid, Wish.user_id == member_id))
        assert not db.scalar(select(DeliveryAddress).where(DeliveryAddress.group_id == gid, DeliveryAddress.user_id == member_id))
        assert not db.scalar(select(Exclusion).where(Exclusion.group_id == gid))
    assert client.post(f'/api/groups/{gid}/leave', headers=owner).status_code == 409
    assert client.delete(f'/api/groups/{gid}', headers=member).status_code == 404
    assert client.delete(f'/api/groups/{gid}', headers=owner).status_code == 204
    assert client.get(f'/api/groups/{gid}', headers=owner).status_code == 404


def test_delivery_visible_only_to_owner_and_assigned_giver(client):
    owner, recipient, other = (signup(client, n) for n in ('santa', 'target', 'other'))
    group, _ = make_group(client, owner, [recipient, other])
    gid = group['id']
    ids = [client.get('/api/users/me', headers=h).json()['id'] for h in (owner, recipient, other)]
    private = {'city': 'Kyzylorda', 'point': 'Pickup', 'phone': '555', 'comment': 'Private'}
    assert client.put(f'/api/groups/{gid}/delivery', headers=recipient, json=private).json() == private
    assert client.get(f'/api/groups/{gid}/delivery', headers=owner).json() is None
    assert client.get(f'/api/groups/{gid}/delivery/recipient', headers=owner).status_code == 404
    with SessionLocal() as db:
        db.get(Group, gid).status = 'drawn'
        db.add_all([Assignment(group_id=gid, giver_id=ids[0], receiver_id=ids[1]), Assignment(group_id=gid, giver_id=ids[1], receiver_id=ids[2]), Assignment(group_id=gid, giver_id=ids[2], receiver_id=ids[0])])
        db.commit()
    assert client.get(f'/api/groups/{gid}/delivery/recipient', headers=owner).json() == {'city': private['city']}
    assert client.get(f'/api/groups/{gid}/delivery/recipient', headers=other).json() is None
    assert client.get(f'/api/groups/{gid}/delivery', headers=recipient).json() == private
    assert client.post(f'/api/groups/{gid}/leave', headers=recipient).status_code == 409


def test_notification_settings_queue_and_privacy(client, monkeypatch):
    owner, other = signup(client, 'notifier'), signup(client, 'notified')
    group, _ = make_group(client, owner, [other])
    me = client.get('/api/users/me', headers=other).json()['id']
    prefs = {'draw': False, 'chat': True, 'status': True, 'reminder': True}
    assert client.put('/api/users/me/notification-settings', headers=other, json=prefs).json() == prefs
    monkeypatch.setattr(config, 'TELEGRAM_BOT_TOKEN', 'test-token')
    with SessionLocal() as db:
        db.get(User, me).telegram_id = 5000
        db.add(Notification(user_id=me, kind='draw'))
        db.commit()
    sent = []
    assert process_queue(tg_sender=lambda *args: sent.append(args)) == 1
    assert sent == []
    result = client.post(f"/api/groups/{group['id']}/remind", headers=owner, json={})
    assert result.status_code == 200 and result.json()['queued'] == 1
    assert process_queue(tg_sender=lambda *args: sent.append(args)) == 1
    assert len(sent) == 1 and sent[0][0] == 5000
    assert len(client.get('/api/users/me/notifications', headers=other).json()) == 2
    assert client.get('/api/users/me/notifications', headers=owner).json() == []


def test_bot_test_notification_is_only_sent_to_requesting_user():
    sent, queued = [], []
    update = {'message': {'chat': {'type': 'private', 'id': 42}, 'from': {'id': 42}, 'text': '/test_notification'}}
    bot.handle_update(update, send=lambda method, data: sent.append(data), queue_test=lambda chat_id: queued.append(chat_id) or True)
    assert len(sent) == 1 and sent[0]['chat_id'] == 42 and queued == [42]
    update['message']['from']['id'] = 43
    bot.handle_update(update, send=lambda method, data: sent.append(data), queue_test=lambda chat_id: queued.append(chat_id) or True)
    assert len(sent) == 1


def test_telegram_link_codes_are_private_one_use_and_expire(client):
    first, second = signup(client, 'firstlink'), signup(client, 'secondlink')
    assert client.post('/api/users/me/telegram-link-code').status_code == 401
    code = client.post('/api/users/me/telegram-link-code', headers=first).json()['code']
    with SessionLocal() as db:
        row = db.scalar(select(TelegramLinkCode))
        assert row.digest != code and len(row.digest) == 64
    assert redeem_code(code, 12001) is True
    assert redeem_code(code, 12002) is False
    assert client.get('/api/users/me', headers=first).json()['telegram_id'] == 12001
    assert client.post('/api/users/me/telegram-link-code', headers=first).status_code == 409
    second_code = client.post('/api/users/me/telegram-link-code', headers=second).json()['code']
    assert redeem_code(second_code, 12001) is False
    with SessionLocal() as db:
        db.scalar(select(TelegramLinkCode)).expires_at = time.time() - 1
        db.commit()
    assert redeem_code(second_code, 12003) is False


def test_bot_notification_command_reaches_worker_queue(client, monkeypatch):
    owner = signup(client, 'queuecheck')
    code = client.post('/api/users/me/telegram-link-code', headers=owner).json()['code']
    assert redeem_code(code, 55001)
    monkeypatch.setattr(config, 'TELEGRAM_BOT_TOKEN', 'test-token')
    replies, delivered = [], []
    update = {'message': {'chat': {'type': 'private', 'id': 55001}, 'from': {'id': 55001}, 'text': '/test_notification'}}
    bot.handle_update(update, send=lambda method, data: replies.append(data))
    assert 'очереди' in replies[0]['text']
    assert process_queue(tg_sender=lambda *args: delivered.append(args)) == 1
    assert len(delivered) == 1 and delivered[0][0] == 55001 and 'доставлено' in delivered[0][1]
