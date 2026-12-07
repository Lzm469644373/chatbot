"""前端托管的离线测试：index.html、SPA fallback、不泄露 Key、不吞接口。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_index_page_is_served(api_client):
    """GET / 应该返回后端托管的前端页面，而不是 404。"""
    response = api_client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "<!doctype html>" in body.lower()
    assert len(body) > 100


def test_static_index_file_is_served(api_client):
    assert api_client.get("/index.html").status_code == 200


def test_page_does_not_expose_api_key(api_client):
    """页面是纯静态文件，不能出现任何密钥。"""
    body = api_client.get("/").text

    assert "sk-test" not in body
    assert "CHATBOT_API_KEY" not in body


def test_static_mount_does_not_shadow_api(api_client):
    """托管前端后，/chat、/sessions、/docs 仍然正常。"""
    response = api_client.post("/chat", json={"session_id": "w1", "message": "你好"})

    assert response.status_code == 200
    assert api_client.get("/sessions").json() == {"sessions": ["w1"]}
    assert api_client.get("/docs").status_code == 200


def test_spa_fallback_serves_index_for_client_routes(settings, fake_client, tmp_path):
    """Vue 路由（/chat/u1）刷新时应返回 index.html，而不是 404。"""
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(
        '<!doctype html><html><body><div id="app"></div></body></html>',
        encoding="utf-8",
    )
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    settings.frontend_dist = str(dist)

    app = create_app(settings=settings, client=fake_client)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert 'id="app"' in root.text

        deep_link = client.get("/chat/u1")
        assert deep_link.status_code == 200
        assert 'id="app"' in deep_link.text

        assert client.get("/assets/app.js").status_code == 200

        # 兜底路由不能吞掉 API
        assert client.post(
            "/chat", json={"session_id": "u1", "message": "你好"}
        ).status_code == 200
        assert client.get("/sessions").json() == {"sessions": ["u1"]}
        assert client.get("/docs").status_code == 200
