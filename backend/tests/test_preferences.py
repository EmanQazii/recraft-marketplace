from tests.helpers import API, auth_header, register


def test_preferences_default_empty(client):
    h = auth_header(register(client)["tokens"])
    r = client.get(f"{API}/me/preferences", headers=h)
    assert r.status_code == 200
    assert r.json() == {"spaces": [], "styles": [], "colours": [], "categories": [],
                        "budget_min": None, "budget_max": None, "skill_level": None,
                        "location": None}


def test_put_and_get_preferences(client):
    h = auth_header(register(client)["tokens"])
    body = {"spaces": ["Bedroom", "bedroom", " Balcony "], "styles": ["rustic"], "colours": ["walnut"],
            "categories": ["shelves"], "budget_min": 500, "budget_max": 5000, "skill_level": "beginner"}
    r = client.put(f"{API}/me/preferences", json=body, headers=h)
    assert r.status_code == 200
    assert r.json()["spaces"] == ["bedroom", "balcony"]  # trimmed, lowercased, de-duplicated

    # PUT replaces the whole record.
    r = client.put(f"{API}/me/preferences", json={"skill_level": "advanced"}, headers=h)
    assert r.json()["spaces"] == [] and r.json()["skill_level"] == "advanced"
    assert client.get(f"{API}/me/preferences", headers=h).json()["skill_level"] == "advanced"


def test_preferences_validation(client):
    h = auth_header(register(client)["tokens"])
    r = client.put(f"{API}/me/preferences", json={"budget_min": 900, "budget_max": 100}, headers=h)
    assert r.status_code == 422
    r = client.put(f"{API}/me/preferences", json={"skill_level": "expert"}, headers=h)
    assert r.status_code == 422


def test_preferences_are_per_user(client):
    a = auth_header(register(client)["tokens"])
    b = auth_header(register(client)["tokens"])
    client.put(f"{API}/me/preferences", json={"styles": ["modern"]}, headers=a)
    assert client.get(f"{API}/me/preferences", headers=b).json()["styles"] == []


def test_preferences_require_auth(client):
    assert client.get(f"{API}/me/preferences").status_code == 401


def test_preferences_location_pin_round_trip(client):
    """P1.9: PUT /me/preferences accepts a pin; it is stored as PostGIS geography."""
    h = auth_header(register(client)["tokens"])
    pin = {"lat": 30.1575, "lng": 71.5249}  # Multan
    r = client.put(f"{API}/me/preferences", json={"location": pin}, headers=h)
    assert r.status_code == 200
    got = r.json()["location"]
    assert abs(got["lat"] - pin["lat"]) < 1e-6 and abs(got["lng"] - pin["lng"]) < 1e-6
    assert client.get(f"{API}/me/preferences", headers=h).json()["location"] == got

    # Clearing the pin is allowed (distance features then skip with a reason, D6).
    assert client.put(f"{API}/me/preferences", json={}, headers=h).json()["location"] is None


def test_preferences_location_validation(client):
    h = auth_header(register(client)["tokens"])
    r = client.put(f"{API}/me/preferences", json={"location": {"lat": 95, "lng": 71}}, headers=h)
    assert r.status_code == 422
