"""Browser integration check using temporary data and a fake provider, never real notes."""

import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from app.api.main import create_app
from conftest import FakeProvider, study

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(prefix="obsia-browser-") as directory:
    database, _, _ = study.__wrapped__(Path(directory))
    app = create_app(database, "browser-test-token", FakeProvider)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(128)
    port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="critical", access_log=False))
    thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
    thread.start()
    vite = subprocess.Popen(
        [
            "node",
            str(root / "frontend/node_modules/vite/bin/vite.js"),
            "--host",
            "127.0.0.1",
            "--port",
            "1420",
            "--strictPort",
        ],
        cwd=root / "frontend",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/opt/google/chrome/chrome",
                headless=True,
                args=["--no-sandbox"],
            )
            page = browser.new_page(viewport={"width": 1366, "height": 768})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            for _ in range(40):
                try:
                    page.goto("http://127.0.0.1:1420")
                    break
                except Exception:
                    time.sleep(0.25)
            page.get_by_label("Endereço informado pelo backend").fill(f"http://127.0.0.1:{port}")
            page.get_by_label("Token da sessão local").fill("browser-test-token")
            page.get_by_role("button", name="Conectar", exact=True).click()
            expect(page.get_by_text("Sua prova de hoje está pronta.")).to_be_visible(timeout=30000)
            page.screenshot(path="/tmp/obsia-dashboard.png", full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.get_by_role("button", name="Abrir prova de hoje", exact=False).click()
            expect(page.get_by_text("QUESTÃO 1 DE 10")).to_be_visible()
            page.get_by_role("radio").nth(1).click()
            expect(page.get_by_text("✓ Resposta salva neste computador")).to_be_visible()
            page.get_by_role("button", name="Histórico", exact=False).click()
            page.get_by_role("button", name="Abrir prova de ", exact=False).click()
            expect(page.get_by_role("radio").nth(1)).to_be_checked()
            for i in range(1, 10):
                page.get_by_role("button", name="Próxima →", exact=True).click()
                page.get_by_role("radio").nth(1).click()
                expect(page.get_by_text("✓ Resposta salva neste computador")).to_be_visible()
            page.get_by_role("button", name="Finalizar prova", exact=True).click()
            page.get_by_role("button", name="Confirmar e ver resultado", exact=True).click()
            expect(page.get_by_text("10 acertos em 10 questões.", exact=False)).to_be_visible()
            page.screenshot(path="/tmp/obsia-result.png", full_page=True)
            page.get_by_role("button", name="Sinalizar erro ou ambiguidade", exact=False).click()
            page.get_by_label("O que parece errado ou ambíguo?").fill(
                "Questão de teste reportada para validar o fluxo."
            )
            page.get_by_role("button", name="Registrar sinalização").click()
            expect(
                page.get_by_text(
                    "Questão sinalizada; excluída da estimativa de domínio.",
                    exact=False,
                )
            ).to_be_visible()
            page.get_by_role("button", name="Conhecimento", exact=False).click()
            expect(page.get_by_text("Domínio estimado").first).to_be_visible()
            page.set_viewport_size({"width": 800, "height": 768})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            page.get_by_role("button", name="Notas e fontes", exact=False).click()
            expect(page.get_by_text("Biblioteca local", exact=False)).to_be_visible()
            assert not errors, errors
            browser.close()
            print(
                "Browser smoke passed: dashboard, 10 answers, resume, grading, report, concepts, sources, responsive layout; zero JS errors."
            )
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        vite.terminate()
        vite.wait(timeout=5)
