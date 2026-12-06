"""Testes do contrato F01: ambiente, semente e autenticação."""

import unittest

from app import auth, seed, store

from .helpers import call, client, reset_db, start_server, stop_server


class TestF01(unittest.TestCase):
    def setUp(self):
        reset_db()

    def test_init_db_idempotente(self):
        store.init_db()
        store.init_db()
        conn = store.connect()
        names = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        conn.close()
        self.assertIn("users", names)

    def test_seed_idempotente(self):
        self.assertEqual(seed.run(), 3)
        self.assertEqual(seed.run(), 0)
        conn = store.connect()
        rows = conn.execute("SELECT email, role FROM users").fetchall()
        conn.close()
        self.assertEqual(len(rows), 3)
        self.assertEqual(sum(1 for row in rows if row["role"] == "organizador"), 2)

    def test_hash_e_verificacao(self):
        stored = auth.hash_password("senha123")
        self.assertTrue(auth.verify_password("senha123", stored))
        self.assertFalse(auth.verify_password("errada", stored))

    def test_sessao_valida_e_adulterada(self):
        user = {"id": "usr_1", "name": "Ana", "role": "participante"}
        cookie = auth.encode_session(user)
        self.assertEqual(auth.decode_session(cookie)["id"], "usr_1")
        tampered = cookie[:-1] + ("a" if cookie[-1] != "a" else "b")
        self.assertIsNone(auth.decode_session(tampered))

    def test_login_organizador_e_participante(self):
        httpd, base = start_server()
        try:
            org = client()
            status, _, _ = call(
                org,
                base + "/login",
                {"email": "orgA@catraca.test", "password": "senha123"},
            )
            self.assertEqual(status, 303)
            status, body, _ = call(org, base + "/login")
            self.assertEqual(status, 200)
            self.assertIn("Área do organizador", body)

            participant = client()
            status, _, _ = call(
                participant,
                base + "/login",
                {"email": "ana@catraca.test", "password": "senha123"},
            )
            self.assertEqual(status, 303)
            status, body, _ = call(participant, base + "/login")
            self.assertEqual(status, 200)
            self.assertIn("Meus ingressos", body)
        finally:
            stop_server(httpd)

    def test_credenciais_invalidas_e_registro_duplicado(self):
        httpd, base = start_server()
        try:
            visitor = client()
            status, body, _ = call(
                visitor,
                base + "/login",
                {"email": "orgA@catraca.test", "password": "errada"},
            )
            self.assertEqual(status, 401)
            self.assertIn("Credenciais inválidas", body)

            status, _, _ = call(
                visitor,
                base + "/register",
                {"name": "Ana", "email": "ana@catraca.test", "password": "senha123"},
            )
            self.assertEqual(status, 409)
            status, _, _ = call(
                visitor,
                base + "/register",
                {"name": "Novo", "email": "novo@example.com", "password": "senha123"},
            )
            self.assertEqual(status, 303)
        finally:
            stop_server(httpd)


if __name__ == "__main__":
    unittest.main()
