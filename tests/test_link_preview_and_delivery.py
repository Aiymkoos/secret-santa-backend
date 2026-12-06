import io

import pytest

from app import link_preview
from tests.test_api import me, new_group, signup

PAGE = """<html><head><title>Fallback</title>
<meta property="og:title" content="Наушники JBL Tune 770NC &amp; кейс">
<meta property="og:image" content="/img/jbl.jpg">
<script type="application/ld+json">{"@type":"Product","offers":{"@type":"Offer","price":"29 990"}}</script>
</head></html>"""


class FakeResponse(io.BytesIO):
    headers = type("H", (), {"get": lambda self, k, d=None: "text/html; charset=utf-8", "get_content_charset": lambda self: "utf-8"})()

    def geturl(self):
        return "https://shop.kz/p/1"

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_preview_reads_title_photo_and_price(client, monkeypatch):
    monkeypatch.setattr(link_preview, "check_public", lambda url: None)
    monkeypatch.setattr(link_preview.opener, "open", lambda req, timeout: FakeResponse(PAGE.encode()))
    headers = signup(client, "lp")
    r = client.post("/api/link-preview", headers=headers, json={"url": "https://shop.kz/p/1"})
    assert r.status_code == 200
    assert r.json() == {"title": "Наушники JBL Tune 770NC & кейс", "price": 29990, "comment": "", "photo": "https://shop.kz/img/jbl.jpg"}


@pytest.mark.parametrize("url", ["http://127.0.0.1/admin", "http://localhost:8000/", "ftp://example.com/", "http://10.0.0.1/"])
def test_preview_refuses_private_and_odd_addresses(client, url):
    headers = signup(client, "lp2")
    assert client.post("/api/link-preview", headers=headers, json={"url": url}).status_code == 422


def test_send_gift_needs_address_and_tells_recipient(client):
    people = [signup(client, n) for n in ["dl1", "dl2", "dl3"]]
    group, url = new_group(client, people)
    client.post(url + "/draw", headers=people[0])
    giver = people[0]
    target_name = client.get(url + "/my-target", headers=giver).json()["recipient"]["name"]
    receiver = people[["dl1", "dl2", "dl3"].index(target_name)]
    assert client.post(url + "/delivery/send", headers=giver, json={"track": "KZ123"}).status_code == 409
    client.put(url + "/delivery", headers=receiver, json={"city": "Алматы", "point": "ул. Абая 1"})
    r = client.post(url + "/delivery/send", headers=giver, json={"track": "KZ123"})
    assert r.status_code == 200
    messages = client.get(url + "/chat/santa", headers=receiver).json()
    assert messages[-1]["sender_role"] == "santa" and "KZ123" in messages[-1]["text"]
    assert client.get(url + "/status", headers=giver).json()["bought"] is True
    assert "ул. Абая" not in str(client.get(url + "/delivery/recipient", headers=giver).json())
