def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_ready(client):
    assert client.get("/ready").status_code == 200


def test_create_and_redirect(client):
    response = client.post(
        "/api/links", json={"url": "https://example.com/some/long/path"}
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["code"]) == 7
    assert body["hits"] == 0

    redirect = client.get(f"/{body['code']}", follow_redirects=False)
    assert redirect.status_code == 307
    assert redirect.headers["location"] == "https://example.com/some/long/path"


def test_hits_are_counted(client):
    code = client.post("/api/links", json={"url": "https://example.com/a"}).json()[
        "code"
    ]
    for _ in range(3):
        client.get(f"/{code}", follow_redirects=False)
    assert client.get(f"/api/links/{code}").json()["hits"] == 3


def test_unknown_code_returns_404(client):
    assert client.get("/nope123", follow_redirects=False).status_code == 404
    assert client.get("/api/links/nope123").status_code == 404


def test_invalid_url_is_rejected(client):
    response = client.post("/api/links", json={"url": "not a url"})
    assert response.status_code == 422


def test_version(client):
    response = client.get("/api/version")
    assert response.status_code == 200
    assert "version" in response.json()



def test_metrics(client):
    client.post("/api/links", json={"url": "https://example.com/m"})
    client.get("/nope123")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "shortlink_links_created_total" in response.text
    assert 'shortlink_redirects_total{result="not_found"}' in response.text