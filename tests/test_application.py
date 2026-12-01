from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
import uuid

from support import PHRASE, Station, fixture


class WorkstationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="spectre-test-")
        self.addCleanup(self.directory.cleanup)
        self.station = Station(self.directory.name)
        self.station.command("start")
        self.addCleanup(self.station.command,"stop")
        self.send = self.station.send

    def test_access_local_host_origin_and_demo_isolation(self):
        self.send("state",auth=False,expected=401)
        self.send("state",headers={"Origin":"https://example.invalid"},expected=403)
        self.send("state",headers={"Host":"example.invalid"},expected=403)
        self.send("fixture",{"name":"rook"},expected=422)
        self.send("demo_reset",expected=422)
        self.send("job",{"id":"user-controlled receipt text","image":fixture("rook")},expected=422)
        self.assertEqual(self.send("state")["mode"],"live")

    def test_case_authorization_history_receipts_review_and_revocation(self):
        first = self.station.subject()
        second = self.station.subject(name="Outside case")
        for subject,name in ((first,"rook"),(second,"vale")):
            self.assertEqual(self.station.job(name,kind="enroll",subject=subject)["status"],"enrolled")
        case = self.send("case_save",{"title":"Fixture validation"})["id"]
        self.send("case_link",{"id":case,"subject":first})
        self.send("job",{"id":str(uuid.uuid4()),"image":fixture("probe"),"scope":"case","case_id":case},expected=422)
        output = self.station.job("probe",scope="case",case_id=case,authorized=True)
        self.assertEqual(output["status"],"candidate")
        self.assertEqual(output["evaluated"],1)
        self.assertNotIn("vector",output)
        self.assertEqual(len(output["faces"][0]["points"]),5)
        candidate = output["candidates"][0]
        self.assertEqual(candidate["subject"],first)
        self.send("review",{"id":output["id"],"ref":candidate["ref"],"decision":"confirmed"})
        reopened = self.send("operation",{"id":output["id"]})
        self.assertNotIn("preview",reopened)
        self.assertEqual(reopened["candidates"][0]["decision"],"confirmed")
        self.assertEqual(self.send("case",{"id":case})["timeline"][0]["id"],output["id"])
        self.assertEqual(self.send("history",{"case_id":case,"status":"candidate"})[0]["id"],output["id"])
        self.assertTrue(self.send("verify")["valid"])
        self.assertGreaterEqual(len(self.send("receipts",{"id":output["id"]})),4)
        self.send("subject_status",{"id":first,"status":"revoked"})
        self.assertEqual(self.send("subject",{"id":first})["references"],[])
        self.assertEqual(self.send("operation",{"id":output["id"]})["candidates"],[])
        self.send("subject_status",{"id":first,"status":"active"},expected=422)
        self.assertEqual(self.station.job("probe",scope="case",case_id=case,authorized=True)["status"],"no_candidate")
        self.assertTrue(self.send("verify")["valid"])

    def test_expiration_cascades_and_delete(self):
        first = self.station.subject()
        self.station.job("rook",kind="enroll",subject=first)
        with sqlite3.connect(self.station.state / "spectre.sqlite") as db:
            db.execute("UPDATE subjects SET expires=? WHERE id=?",(time.time()-60,first))
        self.send("subject",{"id":first},expected=422)
        self.assertEqual(self.send("state")["registry"]["reference_count"],0)
        second = self.station.subject()
        self.station.job("rook",kind="enroll",subject=second)
        self.send("subject_status",{"id":second,"status":"deleted"})
        self.assertEqual(self.send("registry"),[])
        self.assertTrue(self.send("verify")["valid"])

    def test_encrypted_storage_duplicate_and_default_original_discard(self):
        self.send("subject_create",{"consent_record":"missing consent"},expected=422)
        subject = self.station.subject(name="PrivateFixtureName")
        self.assertEqual(self.station.job("rook",kind="enroll",subject=subject)["status"],"enrolled")
        duplicate = self.station.job("rook",kind="enroll",subject=subject)
        self.assertEqual(duplicate["status"],"failed")
        self.assertIn("duplicate",duplicate["error"].lower())
        database = self.station.state / "spectre.sqlite"
        self.assertNotIn(b"PrivateFixtureName",database.read_bytes())
        self.assertNotIn(fixture("rook").encode()[:100],database.read_bytes())
        with sqlite3.connect(database) as db:
            self.assertEqual(db.execute("SELECT original FROM refs").fetchone()[0],None)
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],4)

    def test_protected_import_export_and_consent_boundaries(self):
        blocked = self.station.subject(scope="comparison")
        self.send("export_subject",{"id":blocked,"phrase":PHRASE},expected=422)
        subject = self.station.subject(name="Protected Name")
        self.station.job("rook",kind="enroll",subject=subject)
        package = self.send("export_subject",{"id":subject,"phrase":PHRASE})
        self.assertNotIn("Protected Name",json.dumps(package))
        self.send("import_subject",{"package":package,"phrase":PHRASE},expected=422)
        self.send("import_subject",{"package":package,"phrase":"incorrect package passphrase","authorized":True},expected=422)
        self.send("import_subject",{"package":package,"phrase":PHRASE,"authorized":True},expected=422)
        self.assertEqual(len(self.send("registry")),2)
        with tempfile.TemporaryDirectory(prefix="spectre-import-") as tmp:
            with Station(tmp) as recipient:
                imported = recipient.send("import_subject",{"package":package,"phrase":PHRASE,"authorized":True})
                self.assertEqual(imported["count"],1)
                self.assertEqual(recipient.send("subject",{"id":imported["id"]})["scope"],"comparison")
                recipient.send("import_subject",{"package":package,"phrase":PHRASE,"authorized":True},expected=422)
                self.assertEqual(len(recipient.send("registry")),1)

    def test_protected_case_attachments(self):
        case_id = self.send("case_save",{"title":"Case records"})["id"]
        contents = "Private case artifact body"
        entry = {"case_id":case_id,"name":"notes.txt","contents":contents}
        self.send("artifact_add",entry,expected=422)
        artifact = self.send("artifact_add",entry|{"authorized":True})["id"]
        self.assertNotIn(contents.encode(),(self.station.state/"spectre.sqlite").read_bytes())
        case_data = self.send("case",{"id":case_id})
        self.assertEqual(case_data["artifacts"][0]["name"],"notes.txt")
        self.assertNotIn("contents",case_data["artifacts"][0])
        self.assertEqual(self.send("artifact_get",{"id":artifact})["contents"],contents)
        self.send("artifact_delete",{"id":artifact})
        self.send("artifact_get",{"id":artifact},expected=422)

    def test_cancellation_and_restart_recovery(self):
        job = str(uuid.uuid4())
        with ThreadPoolExecutor() as pool:
            pending = pool.submit(self.send,"job",{"id":job,"image":fixture("probe")})
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                try:
                    current = self.send("operation",{"id":job})
                    if current["status"] == "running":
                        break
                except AssertionError:
                    time.sleep(0.015)
            self.send("cancel",{"id":job})
            cancelled = pending.result()
        self.assertEqual(cancelled["status"],"cancelled")
        self.assertNotIn("preview",cancelled)
        self.station.command("stop")
        interrupted = str(uuid.uuid4())
        with sqlite3.connect(self.station.state / "spectre.sqlite") as db:
            db.execute("INSERT INTO jobs(id,kind,scope,status,created,model,config_version) VALUES(?,?,?,?,?,?,?)",
                       (interrupted,"analyze","analysis","running",time.time(),"test",1))
        self.station.command("start")
        recovered = self.send("operation",{"id":interrupted})
        self.assertEqual(recovered["status"],"failed")
        self.assertEqual(recovered["error"],"Server interrupted")

    def test_v3_candidate_scores_migrate_into_encrypted_payloads(self):
        subject = self.station.subject()
        self.station.job("rook",kind="enroll",subject=subject)
        operation = self.station.job("probe",scope="registry",authorized=True)
        candidate = operation["candidates"][0]
        self.station.command("stop")
        database = self.station.state / "spectre.sqlite"
        with sqlite3.connect(database) as db:
            db.execute("DROP TABLE candidates")
            db.execute("CREATE TABLE candidates(job_id TEXT REFERENCES jobs(id),ref_id TEXT REFERENCES refs(id),score REAL,decision TEXT,PRIMARY KEY(job_id,ref_id))")
            db.execute("INSERT INTO candidates VALUES(?,?,?,?)",(operation["id"],candidate["ref"],candidate["score"],"confirmed"))
            db.execute("PRAGMA user_version=3")
        self.station.command("start")
        saved = self.send("operation",{"id":operation["id"]})["candidates"][0]
        self.assertEqual(saved["score"],candidate["score"])
        self.assertEqual(saved["decision"],"confirmed")
        with sqlite3.connect(database) as db:
            self.assertEqual(db.execute("SELECT typeof(result) FROM candidates").fetchone()[0],"text")
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],4)

    def test_backup_and_ledger_tamper_detection(self):
        self.station.subject()
        path = Path(self.station.command("backup").stdout.strip())
        self.assertTrue(path.is_file())
        self.assertEqual(path.stat().st_mode & 0o077,0)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
        with sqlite3.connect(self.station.state / "spectre.sqlite") as db:
            db.execute("UPDATE receipts SET mac=? WHERE seq=1",("a"*64,))
        self.assertFalse(self.send("verify")["valid"])


class DemoTests(unittest.TestCase):
    def test_all_eight_deterministic_scenarios(self):
        with tempfile.TemporaryDirectory(prefix="spectre-demo-") as tmp:
            station = Station(tmp,"demo")
            station.command("seed")
            with station:
                cases = {case["title"]:case["id"] for case in station.send("cases")}
                normal = cases["Synthetic reference validation"]
                ambiguous = cases["Ambiguous synthetic comparison"]
                revoked = cases["Revoked synthetic enrollment"]
                for fixture_name,case,status in [
                    ("probe",normal,"candidate"),("ash",normal,"no_candidate"),("probe",ambiguous,"inconclusive"),
                    ("soft",normal,"poor_quality"),("empty",normal,"no_face"),("group",normal,"select_face"),
                    ("failure",normal,"failed"),("stone",revoked,"no_candidate"),
                ]:
                    with self.subTest(fixture=fixture_name,expected=status):
                        result = station.job(fixture_name,scope="case",case_id=case,authorized=True)
                        self.assertEqual(result["status"],status)
                        if case == ambiguous:
                            self.assertEqual(len(result["candidates"]),2)
                            station.send("review",{"id":result["id"],"ref":result["candidates"][0]["ref"],"decision":"confirmed"},expected=422)
                        if case == revoked:
                            self.assertEqual(result["evaluated"],0)
                # Reset rebuilds the synthetic registry with several CPU enrollments.
                result = station.send("demo_reset", timeout=120)
                self.assertEqual(result["status"],"loaded")
                self.assertEqual(station.send("state")["registry"]["reference_count"],3)
