"""Tests of serve; `python3 tests/test_spry.py` runs every file."""
from common import *  # noqa: F401,F403


class Serve(Base):
    def get(self, t, path):
        return spry.serve_response(t.project(), path, "https://github.com/o/r")

    def test_a_dropped_item_is_green_and_struck_in_the_tree(self):
        t = self.tree(**{f"{F}/S-2-x/README.md".replace("/", "__"): story("S-2", state="dropped")})
        page = self.get(t, f"/{F}/README.md")[2].decode()
        self.assertRegex(page, r'<a href="[^"]*S-2-x/README.md" class="dropped"[^>]*><i class="mark dropped">')
        self.assertIn(".mark.dropped{background:var(--accent)", page)
        self.assertIn("aside a.dropped span", page)

    def test_the_tree_hides_dropped_and_can_hide_done(self):
        """CH-104: two boxes over the tree — done shown, dropped hidden — kept in the browser."""
        page = self.get(self.tree(), f"/{F}/README.md")[2].decode()
        self.assertIn('<input type="checkbox" id="show-done" checked>', page)
        self.assertIn('<input type="checkbox" id="show-dropped">', page)
        self.assertIn("aside:has(#show-dropped:not(:checked)) li:is(", page)
        self.assertIn("localStorage", page)

    def test_the_backlog_picks_which_milestones_show(self):
        """CH-104: a box per top-level item on the backlog; unticked, its rows go."""
        t = self.tree(**{"spry__BACKLOG.md": BACKLOG_PAGE, self.key(f"{S}/SL-1-a.md"): slice_("SL-1", state="planned"),
                         "spry__plan__M-2-n__README.md": item("M-2"),
                         "spry__plan__M-2-n__tasks__T-2-u__README.md": item("T-2"),
                         "spry__plan__M-2-n__tasks__T-2-u__SL-2-b.md": slice_("SL-2", state="planned", covers="[]")})
        page = self.get(t, "/spry/BACKLOG.md")[2].decode()
        self.assertIn('name="show" value="M-1" checked>', page)
        self.assertIn(">SL-1 Slice SL-1</a>", page)
        page = self.get(t, "/spry/BACKLOG.md?pick=1&show=M-2")[2].decode()
        self.assertIn('name="show" value="M-1">', page)
        self.assertIn('name="show" value="M-2" checked>', page)
        self.assertNotIn(">SL-1 Slice SL-1</a>", page)
        self.assertIn(">SL-2 Slice SL-2</a>", page)
        self.assertNotIn('class="pick"', self.get(t, f"/{F}/README.md")[2].decode())

    def test_the_qa_page_says_what_to_test_next(self):
        checks = ("---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n"
                  "### AC-1 · One\n\n**Type** happy path · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-2 · Two\n\n**Type** negative · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-3 · Three\n\n**Type** negative · **Where** desk · **Ready** yes\n\n1. a → b\n\n"
                  "### AC-5 · Later\n\n**Type** boundary · **Where** desk · **Ready** no — waits for S-1\n\n1. a → b\n\n"
                  "## Check log\n\n| Date | AC | Scenario | Build | By | Result | Notes |\n|---|---|---|---|---|---|---|\n"
                  "| 2026-09-20 | AC-2 | Two | b1 | Q | pass | |\n"
                  "| 2026-10-05 | AC-3 | Three | b2 | Q | fail | see S-1 |\n")
        t = self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2", "AC-3", "AC-4", "AC-5")),
                         self.key(f"{S}/SL-1-a.md"): slice_("SL-1", covers="[AC-1, AC-2, AC-3, AC-4]"),
                         self.key(f"{S}/checks.md"): checks, "src/a.test.ts": "nothing\n"})
        page = self.get(t, "/-/qa")[2].decode()
        self.assertIn('<a href="/-/qa">QA</a>', page)
        lists = {h: page.split(f"<h2>{h}</h2>")[1].split("<h2>")[0]
                 for h in ("Ready to test", "Failing", "Run again", "Needs scenarios", "Waiting")}
        self.assertIn("AC-1</td>", lists["Ready to test"])
        self.assertIn("AC-2</td>", lists["Run again"], "passed 2026-09-20, built again 2026-10-01")
        self.assertIn("AC-3</td>", lists["Failing"])
        self.assertIn('title="Title of S-1">S-1</a>', lists["Failing"].split("<td>")[4], "IDs in the notes link")
        self.assertIn("AC-4</td>", lists["Needs scenarios"])
        self.assertIn("Later", lists["Waiting"])
        for h, body in lists.items():
            self.assertEqual(body.count("<tr>") - 1, 1, h)

    def qa_tree(self, checks, s2_checks=None):
        s2 = f"{F}/S-2-t"
        return self.tree(**{self.key(f"{S}/README.md"): story("S-1", acs=("AC-1", "AC-2", "AC-3")),
                            self.key(f"{S}/SL-1-a.md"): slice_("SL-1", covers="[AC-1, AC-2, AC-3]"),
                            self.key(f"{S}/checks.md"): "---\ntitle: c\naudience: 4\n---\n# c\n\n## Scenarios\n\n" + checks,
                            self.key(f"{s2}/README.md"): story("S-2", acs=("AC-1",)),
                            self.key(f"{s2}/checks.md"): s2_checks, "src/a.test.ts": 'test("S-1/AC-2", () => {})\n'})

    def lists(self, page, *heads):
        return {h: page.split(f"<h2>{h}</h2>")[1].split("<h2>")[0] for h in heads}

    def test_a_scenario_shows_by_id_in_every_story_it_covers(self):
        t = self.qa_tree("### TS-1-1 · Lend and see it\n\n**Covers** AC-1, S-2/AC-1 · **Ready** yes\n\n1. a → b\n")
        page = self.get(t, "/-/qa")[2].decode()
        self.assertIn('checks.md#ts-1-1--lend-and-see-it">TS-1-1 · Lend and see it</a></td>', self.lists(page, "Ready to test")["Ready to test"])
        s2_box = self.lists(page, "By story")["By story"].split("<b>S-2</b>")[1]
        self.assertIn('checks.md#ts-1-1--lend-and-see-it">TS-1-1 · Lend and see it</a> <small>in S-1</small>', s2_box,
                      "a scenario of S-1 that covers S-2's criterion shows there, linked")
        self.assertEqual(self.get(t, "/-/item/TS-1-1")[3], {"Location": f"/{S}/checks.md#ts-1-1--lend-and-see-it"})
        self.assertEqual(self.get(t, "/-/item/TS-1-9")[0], 404)

    def test_a_scenario_covering_only_another_story_is_found_in_its_own(self):
        t = self.qa_tree("### TS-1-4 · Limit at the desk\n\n**Covers** S-2/AC-1 · **Ready** no — waits on SL-2\n\n1. a → b\n")
        self.assertEqual(self.get(t, "/-/item/TS-1-4")[3], {"Location": f"/{S}/checks.md#ts-1-4--limit-at-the-desk"})
        waiting = self.lists(self.get(t, "/-/qa")[2].decode(), "Waiting")["Waiting"]
        self.assertIn("TS-1-4 · Limit at the desk</a></td><td>S-2/AC-1</td>", waiting)

    def test_a_gherkin_block_is_highlighted(self):
        t = self.qa_tree("### TS-1-1 · Lend\n\n**Covers** AC-1\n\n```gherkin\n# a note\r\nScenario: lend\r\n  Given \"Kiran\" | 2 |\n```\n")
        doc = self.get(t, f"/{S}/checks.md")[2].decode()
        self.assertIn('<span class="gc"># a note</span>\n<span class="gk">Scenario:</span> lend\n  <span class="gk">Given</span> '
                      '<span class="gs">&quot;Kiran&quot;</span> <span class="gp">|</span> 2 <span class="gp">|</span>', doc)

    def test_the_qa_page_tells_a_test_from_nothing(self):
        page = self.get(self.qa_tree("### TS-1-1 · Lend\n\n**Covers** AC-1\n"), "/-/qa")[2].decode()
        lists = self.lists(page, "Needs scenarios", "No scenario, a test proves it")
        self.assertIn("AC-3</td>", lists["Needs scenarios"])
        self.assertNotIn("AC-2</td>", lists["Needs scenarios"], "a test proves it")
        self.assertIn("AC-2</td>", lists["No scenario, a test proves it"])
        self.assertIn("<code>src/a.test.ts</code>", lists["No scenario, a test proves it"])
        self.assertIn("<strong>2</strong> need scenarios, <strong>1</strong> more a test proves", page, "S-1/AC-3 and S-2/AC-1")

    def test_an_empty_checks_file_is_still_a_checks_file(self):
        page = self.get(self.qa_tree("", s2_checks="---\ntitle: c\naudience: 4\n---\n# c\n"), "/-/qa")[2].decode()
        self.assertIn('S-2-t/checks.md">checks.md</a>', self.lists(page, "By story")["By story"].split("<b>S-2</b>")[1])

    def key(self, rel):
        return rel.replace("/", "__")

    def test_item_page_has_fresh_blocks_and_links(self):
        t = self.tree()
        self.assertEqual(self.get(t, "/")[3], {"Location": "/spry/plan/README.md"})
        code, ctype, body, _ = self.get(t, f"/{F}/README.md")
        page = body.decode()
        self.assertEqual((code, ctype), (200, "text/html; charset=utf-8"))
        self.assertIn('href="S-1-s/README.md">S-1 Title of S-1</a>', page)  # the children block, built now
        self.assertIn('aria-current="page"', page)
        code, _, body, _ = self.get(t, f"/{S}/SL-1-a.md")
        self.assertIn('<a class="badge" href="https://github.com/o/r/pull/1">PR #1</a>', body.decode())
        self.assertIn(f'<a href="/{S}/README.md" title="Title of S-1">S-1/AC-1</a>', body.decode())

    def test_work_bar_on_items_and_the_home_page(self):
        home = "---\ntitle: Home\naudience: 2\n---\n# Home\n"
        t = self.tree(**{f"{F}/bugs/B-1-x/README.md".replace("/", "__"): item("B-1"), "spry__README.md": home})
        page = self.get(t, f"/{E}/README.md")[2].decode()
        self.assertIn('<i class="story" style="width:50.00%"></i>', page)
        self.assertNotIn('<i class="bug"', page, "an open bug leaves its part empty")
        self.assertIn('<b style="left:100%" title="stories 1 of 1"></b>', page)
        self.assertIn('aria-label="all work 1 of 2 (50%) · stories alone 1 of 1 (100%)"', page)
        self.assertNotIn('class="bar"', self.get(t, f"/{S}/README.md")[2].decode(), "no bar on a story")
        self.assertIn('aria-label="M-1 Title of M-1: all work 1 of 2', self.get(t, "/spry/README.md")[2].decode())

    def test_folders_items_and_search(self):
        t = self.tree()
        self.assertEqual(self.get(t, f"/{M}")[3], {"Location": f"/{M}/README.md"})
        self.assertEqual(self.get(t, "/-/item/S-1")[3], {"Location": f"/{S}/README.md"})
        self.assertEqual(self.get(t, "/-/item/S-9")[0], 404)
        self.assertIn("Member", self.get(t, "/-/search?q=borrows")[2].decode())
        self.assertIn("<pre><code>test(&quot;S-1/AC-1", self.get(t, "/src/a.test.ts")[2].decode())

    def test_nothing_outside_the_project_or_hidden(self):
        t = self.tree(**{".env": "SECRET=1"})
        os.makedirs(os.path.join(t.root, ".git"))
        with open(os.path.join(t.root, ".git", "config"), "w") as handle:
            handle.write("x")
        os.symlink(os.path.join(t.root, ".git"), os.path.join(t.root, "gitlink"))
        os.symlink(os.path.join(t.root, ".env"), os.path.join(t.root, "envlink"))
        for path in ("/../etc/passwd", "/%2e%2e/x", "/.env", "/.git/config", "/spry/../../x", "/gitlink/config", "/envlink"):
            self.assertEqual(self.get(t, path)[0], 404, path)

    def test_listings_redirects_and_raw_files_run_no_script(self):
        t = self.tree(**{"docs__javascript:alert(1)": "x", "docs__evil.html": "<script>x</script>\xe9",
                         "docs__pic.svg": "<svg/>"})
        with open(os.path.join(t.root, "docs", "latin.html"), "wb") as handle:
            handle.write(b"<script>x</script>\xe9")
        page = self.get(t, "/docs/")[2].decode()
        self.assertIn('href="./javascript%3Aalert%281%29"', page)
        self.assertEqual(self.get(t, "/%2Fdocs")[3], {"Location": "/docs/"})
        code, ctype, _, headers = self.get(t, "/docs/latin.html")
        self.assertEqual((ctype, headers), ("application/octet-stream", {"Content-Security-Policy": "sandbox; script-src 'none'"}))
        self.assertIn("&lt;script&gt;", self.get(t, "/docs/evil.html")[2].decode())
        self.assertEqual(self.get(t, "/docs/pic.svg")[1:4:2], ("image/svg+xml", {"Content-Security-Policy": "sandbox; script-src 'none'"}))

    def test_answers_only_on_localhost(self):
        import socket
        import urllib.error
        import urllib.request
        t = self.tree()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        import threading
        threading.Thread(target=spry.serve, args=(t.root, port, False, lambda *a: None), daemon=True).start()
        for _ in range(100):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/spry/plan/README.md") as response:
                    self.assertEqual(response.status, 200)
                break
            except (ConnectionError, urllib.error.URLError):
                import time
                time.sleep(0.05)
        request = urllib.request.Request(f"http://127.0.0.1:{port}/", headers={"Host": "evil.example"})
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()


if __name__ == "__main__":
    unittest.main()
