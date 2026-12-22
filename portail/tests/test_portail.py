"""Régressions des QR codes, de l’import et des classements."""
from contextlib import closing
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from portail.statistiques import Compteurs, serveur


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("generateur", ROOT / "portail.py")
portail = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(portail)


class PageHTML(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=False)
        self.blocks = []
        self.current = None
        self.icon = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.current = []
            self.blocks.append((attrs, self.current))
        if tag == "link" and "icon" in attrs.get("rel", "").split():
            self.icon = attrs.get("href")

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.current = None


class Pages(unittest.TestCase):
    def test_routes_et_scripts(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            cards = portail.build(out)
            routes = (portail.CAT / "routes-v46.txt").read_text(encoding="utf-8").splitlines()
            self.assertTrue(all((out / route).is_file() for route in routes))
            self.assertEqual((out / "CNAME").read_bytes(), (ROOT / "CNAME").read_bytes())
            expected_icon = PageHTML((out / "humain_ou_machine.html").read_text(encoding="utf-8")).icon
            self.assertTrue(expected_icon)
            for page in ["index", "404", *portail.read_json(portail.CAT / "themes.json")]:
                with self.subTest(favicon=page):
                    self.assertEqual(PageHTML((out / (page + ".html")).read_text(encoding="utf-8")).icon, expected_icon)
            for card in cards:
                with self.subTest(card=card["id"]):
                    source = portail.source_path(card).read_text(encoding="utf-8-sig")
                    built = (out / card["file"]).read_text(encoding="utf-8")
                    if "/" in card["file"]:
                        self.assertEqual(built, source)
                        self.assertEqual(PageHTML(built).icon, expected_icon)
                        continue
                    old, new = PageHTML(source).blocks, PageHTML(built).blocks
                    self.assertEqual(new[:-1], old)
                    self.assertIn("window.FJ_ACTIVITY=", "".join(new[-1][1]))
                    self.assertEqual(built.count("<style data-fj-theme>"), 1)

    def test_parcours_ia(self):
        cards, themes, _, _ = portail.load_data()
        theme = "intelligence_artificielle"
        ia = [card for card in cards if card["theme"] == theme]
        order = portail.read_json(portail.CAT / "ia.json")
        self.assertEqual(len(ia), 12)
        self.assertEqual([c["file"] for c in ia], ["ia/"+c["file"] for c in order])
        self.assertEqual([c["sub"] for c in ia], ["ia-cours", "ia-cours", "ia-tp"]*4)
        self.assertTrue(all(c["courses"] == ["1M", "2M"] for c in ia))
        self.assertEqual(themes[theme]["overview"]["folder"], "ia")
        self.assertTrue((ROOT/"public/parcours_ia.html").is_file())
        self.assertTrue((ROOT/"public/ia/index.html").is_file())
        self.assertFalse(any(c["file"] in ("parcours_ia.html", "ia/index.html") for c in cards))
        self.assertEqual({c["file"] for c in ia},
                         {"ia/"+f.name for f in (ROOT/"public/ia").glob("*.html") if f.name != "index.html"})

    def test_sortie_protegee(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "notes"
            out.mkdir()
            notes = out / "cours.txt"
            notes.write_text("À garder", encoding="utf-8")
            with self.assertRaises(ValueError):
                portail.build(out)
            self.assertEqual(notes.read_text(encoding="utf-8"), "À garder")


class DepotUnique(unittest.TestCase):
    def test_ajouter_mettre_a_jour_et_exporter(self):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            repo = work / "projet"
            shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "dist", ".local", ".apercu", "__pycache__"))
            card = json.loads((repo / "activites/kruskal/fiche.json").read_text(encoding="utf-8"))
            card.update(id="test_integration_octet", file="test_integration_octet.html")
            card["emoji"] = "🧩"
            fiche = work / "fiche.json"
            fiche.write_text(json.dumps(card), encoding="utf-8")
            embedded = '<script id="fiche-portail" type="application/json">' + json.dumps(card) + '</script>'
            plain = "<!doctype html><html><head><title>Test</title></head><body><h1>Version 1</h1></body></html>"
            loose = repo / "activites" / card["file"]
            loose.write_text(plain.replace("</head>", embedded + "</head>"), encoding="utf-8")

            def run(*args, ok=True):
                p = subprocess.run([sys.executable, str(repo / "portail.py"), *map(str, args)], capture_output=True)
                self.assertEqual(p.returncode == 0, ok, p.stderr.decode(errors="replace"))
                return p

            run("construire")
            self.assertTrue((repo / "dist" / card["file"]).is_file())
            first = (repo / "dist/index.html").read_bytes()
            self.assertIn(card["file"].encode(), first)
            run("construire")
            self.assertEqual(first, (repo / "dist/index.html").read_bytes())
            run("ajouter", loose)
            group = repo / "activites" / card["id"]
            self.assertTrue((group / "activite.html").is_file())
            self.assertFalse(loose.exists())
            updated = work / card["file"]
            updated.write_text(plain.replace("Version 1", "Version 2"), encoding="utf-8")
            run("ajouter", updated)
            self.assertIn("Version 2", (group / "activite.html").read_text(encoding="utf-8"))
            card.pop("emoji")
            fiche.write_text(json.dumps(card), encoding="utf-8")
            run("ajouter", updated, "--fiche", fiche)
            self.assertEqual(json.loads((group / "fiche.json").read_text(encoding="utf-8"))["emoji"], "🧩")
            exported = work / "exercice.html"
            run("exporter", card["id"], "--sortie", exported)
            self.assertIn('data-fj-theme', exported.read_text(encoding="utf-8"))
            self.assertIn('https://gymnase.fredericjaccard.com/index.html', exported.read_text(encoding="utf-8"))
            card["id"] = "usurpation"
            fiche.write_text(json.dumps(card), encoding="utf-8")
            run("ajouter", updated, "--fiche", fiche, ok=False)
            self.assertFalse((repo / "activites" / "usurpation").exists())
            run("verifier")


class Avis(unittest.TestCase):
    def test_service_partage(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp) / "usage.sqlite"
            store = Compteurs(base, ["simulation"])
            origin = "https://gymnase.fredericjaccard.com"
            server = serveur(tmp, store, [origin], "127.0.0.1", 0, True)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            url = f"http://127.0.0.1:{server.server_port}/api/"

            def query(route, payload=None, source=origin):
                args = None if payload is None else json.dumps(payload).encode()
                req = Request(url + route, data=args, headers={"Content-Type": "application/json", "Origin": source})
                with urlopen(req, timeout=5) as response:
                    self.assertEqual(response.headers["Access-Control-Allow-Origin"], source)
                    return json.load(response)

            try:
                payload = {"id": "simulation", "token": "a" * 36}
                for _ in range(2):
                    query("launch", payload)
                self.assertEqual(query("stats")["activities"]["simulation"]["starts"], 1)
                for i in range(1, 6):
                    query("rate", dict(payload, token=str(i) * 36, stars=i))
                    row = query("stats")["activities"]["simulation"]
                    self.assertEqual(row["votes"], i)
                    self.assertEqual(row["average"], 3.0 if i == 5 else None)
                query("rate", dict(payload, token="1" * 36, stars=5))
                self.assertEqual(query("stats")["activities"]["simulation"], {"starts": 1, "votes": 5, "average": 3.8})
                with self.assertRaises(HTTPError) as denied:
                    query("launch", payload, "https://example.org")
                self.assertEqual(denied.exception.code, 403)
                with self.assertRaises(HTTPError) as invalid:
                    query("rate", dict(payload, stars=6))
                self.assertEqual(invalid.exception.code, 400)
                with closing(store.connect()) as db, db:
                    db.execute("UPDATE lancements SET jour = '2000-01-01'")
                persisted = Compteurs(base, ["simulation"]).resume()["activities"]["simulation"]
                self.assertEqual(persisted, {"starts": 0, "votes": 5, "average": 3.8})
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == "__main__":
    unittest.main()
