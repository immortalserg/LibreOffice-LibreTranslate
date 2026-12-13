import sys
import json
import os
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import uno

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.path == "/translate"
        assert data["q"] == "hello"
        assert data["target"] == "fr"
        if "--upgrade" in sys.argv:
            assert data.get("api_key") == "upgrade-test-key"
        body = b'{"translatedText":"bonjour"}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
server_url = "http://127.0.0.1:" + str(server.server_port)
os.environ["LIBRETRANSLATE_URL"] = server_url
import zipfile
with tempfile.TemporaryDirectory() as root:
    profile = "-env:UserInstallation=" + Path(root).resolve().as_uri()
    if "--upgrade" in sys.argv:
        os.environ.pop("LIBRETRANSLATE_URL", None)
        os.environ.pop("LIBRETRANSLATE_API_KEY", None)
        os.environ["APPDATA" if os.name == "nt" else "XDG_CONFIG_HOME"] = str(Path(root) / "config")
        settings = Path(root) / "config" / "libreoffice-libretranslate" / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps({"url": server_url, "api_key": "upgrade-test-key"}), encoding="utf-8")
        original_settings = settings.read_bytes()
        subprocess.run([os.environ.get("LO_UNOPKG", "unopkg"), profile, "add", "--force", str(Path(sys.argv[sys.argv.index("--upgrade")+1]).resolve())], check=True, timeout=60)
    subprocess.run([os.environ.get("LO_UNOPKG", "unopkg"), profile, "add", "--force", str(Path("dist/LibreOffice-LibreTranslate.oxt").resolve())], check=True, timeout=60)
    if "--upgrade" in sys.argv:
        assert settings.read_bytes() == original_settings
        print("Upgrade preserved settings")
    if "--enable-alias" in sys.argv or "--remove-alias" in sys.argv:
        with zipfile.ZipFile("dist/LibreOffice-LibreTranslate.oxt") as archive:
            alias = archive.extract("google-alias.oxt", root)
        subprocess.run([os.environ.get("LO_UNOPKG", "unopkg"), profile, "add", "--force", alias], check=True, timeout=60)
    if "--remove-alias" in sys.argv:
        subprocess.run([os.environ.get("LO_UNOPKG", "unopkg"), profile, "remove", "org.libretranslate.googlealias"], check=True, timeout=60)
    def session(compat, action=None):
        pipe = "libretranslate_smoke_" + str(os.getpid()) + "_" + str(time.monotonic_ns())
        process = subprocess.Popen([os.environ.get("LO_SOFFICE", "soffice"), profile, "--headless", "--norestore", "--nodefault", "--accept=pipe,name=" + pipe + ";urp;StarOffice.ComponentContext"])
        previous_logs = set(Path(tempfile.gettempdir()).glob("libretranslate-*/deployment.log"))
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
            for _ in range(60):
                try:
                    ctx = resolver.resolve("uno:pipe,name=" + pipe + ";urp;StarOffice.ComponentContext")
                    break
                except Exception:
                    time.sleep(0.5)
            else:
                raise RuntimeError("LibreOffice did not start")
            sm = ctx.ServiceManager
            desktop = sm.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
            doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
            sheet = doc.Sheets.getByIndex(0)
            sheet.getCellRangeByName("A1").String = "hello"
            for name in (("LIBRETRANSLATE", "LT", "GOOGLETRANSLATE") if compat else ("LIBRETRANSLATE", "LT")):
                cell = sheet.getCellRangeByName("B1")
                cell.Formula = '='+name+'(A1;"en";"fr")'
                doc.calculateAll()
                assert cell.String == "bonjour", (name, cell.Formula, cell.String, cell.Error)
                print(name, "OK")
            if not compat:
                cell.Formula = '=GOOGLETRANSLATE(A1;"en";"fr")'
                doc.calculateAll()
                assert cell.Error != 0, "Google alias must not be registered"
            options = sm.createInstanceWithContext("org.libretranslate.Options", ctx)
            assert options is not None
            if "--range" in sys.argv:
                sheet.getCellRangeByName("A3").String = "hello"
                sheet.getCellRangeByName("A3").CellBackColor = 0xABCDEF
                sheet.getCellRangeByName("B3").Value = 42
                sheet.getCellRangeByName("C3").Formula = "=B3+1"
                selection = sheet.getCellRangeByName("A3:C3")
                doc.getCurrentController().select(selection)
                sheet.getCellRangeByName("D3").String = "occupied"
                try:
                    options.trigger("range-test:right")
                except Exception as exc:
                    assert "Destination contains data" in str(exc), str(exc)
                else:
                    raise AssertionError("Occupied destination was accepted")
                assert sheet.getCellRangeByName("D3").String == "occupied"
                sheet.getCellRangeByName("D3").String = ""
                options.trigger("range-test:right")
                assert sheet.getCellRangeByName("D3").String == "bonjour"
                assert sheet.getCellRangeByName("D3").CellBackColor == 0xABCDEF
                assert sheet.getCellRangeByName("E3").Value == 42
                assert sheet.getCellRangeByName("F3").Formula == "=E3+1"
                assert sheet.getCellRangeByName("A3").String == "hello"
                undo = doc.getUndoManager()
                assert undo.getCurrentUndoActionTitle().startswith("LibreTranslate ")
                undo.undo()
                assert all(sheet.getCellRangeByName(c).getType().value == "EMPTY" for c in ("D3", "E3", "F3"))
                doc.getCurrentController().select(selection)
                options.trigger("range-test:new_sheet")
                translated = doc.Sheets.getByName("Translation")
                assert translated.getCellRangeByName("A3").String == "bonjour"
                assert translated.getCellRangeByName("B3").Value == 42
                assert translated.getCellRangeByName("C3").getType().value == "FORMULA"
                assert translated.getCellRangeByName("A3").CellBackColor == 0xABCDEF
                assert sheet.getCellRangeByName("A3").String == "hello"
                assert undo.getCurrentUndoActionTitle().startswith("LibreTranslate ")
                undo.undo()
                assert not doc.Sheets.hasByName("Translation")
                doc.getCurrentController().setActiveSheet(sheet)
                doc.getCurrentController().select(selection)
                options.trigger("range-test:replace")
                assert sheet.getCellRangeByName("A3").String == "bonjour"
                assert sheet.getCellRangeByName("B3").Value == 42
                assert sheet.getCellRangeByName("C3").Formula == "=B3+1"
                assert undo.getCurrentUndoActionTitle().startswith("LibreTranslate ")
                undo.undo()
                assert sheet.getCellRangeByName("A3").String == "hello"
                assert sheet.getCellRangeByName("B3").Value == 42
                assert sheet.getCellRangeByName("C3").Formula == "=B3+1"
                # Exercise formatting and merged ranges independently of basic tests.
                original = sheet.getCellRangeByName("A6:B6")
                original.merge(True)
                cell = sheet.getCellRangeByName("A6")
                cell.String = "hello"
                cell.CharWeight = 150.0
                cell.CharHeight = 16.0
                cell.CharColor = 0x123456
                cell.CellBackColor = 0xFEDCBA
                border = uno.createUnoStruct("com.sun.star.table.BorderLine2")
                border.Color = 0x334455
                border.LineStyle = 0
                border.LineWidth = 35
                cell.TopBorder2 = border
                numeric = sheet.getCellRangeByName("C6")
                numeric.Value = 12.5
                numeric.NumberFormat = 2
                doc.getCurrentController().select(sheet.getCellRangeByName("A6:C6"))
                options.trigger("range-test:right")
                copied = sheet.getCellRangeByName("D6")
                assert copied.String == "bonjour"
                assert sheet.getCellRangeByName("D6:E6").getIsMerged()
                for prop in ("CharWeight", "CharHeight", "CharColor", "CellBackColor"):
                    assert getattr(copied, prop) == getattr(cell, prop), prop
                assert copied.TopBorder2.Color == cell.TopBorder2.Color
                assert copied.TopBorder2.LineWidth == cell.TopBorder2.LineWidth
                assert sheet.getCellRangeByName("F6").NumberFormat == numeric.NumberFormat
                assert sheet.getCellRangeByName("F6").Value == 12.5
                undo.undo()
                assert not sheet.getCellRangeByName("D6:E6").getIsMerged()
                assert original.getIsMerged()
                assert cell.String == "hello"
                doc.getCurrentController().select(sheet.getCellRangeByName("B6:C6"))
                try:
                    options.trigger("range-test:right")
                except Exception as exc:
                    assert "merged cell" in str(exc), str(exc)
                else:
                    raise AssertionError("Partial merged selection accepted")
                assert original.getIsMerged()
                assert cell.String == "hello"
                print("All range translation, formatting and undo modes OK")
            if action:
                manager = ctx.getValueByName("/singletons/com.sun.star.deployment.ExtensionManager")
                def installed():
                    return any(p.getIdentifier().IsPresent and p.getIdentifier().Value == "org.libretranslate.googlealias"
                               for p in manager.getDeployedExtensions("user", None, None))
                assert installed() == compat
                options.trigger(action)
                assert installed() == compat, "Deployment must wait until office exits"
                print("Deferred alias deployment scheduled")
            doc.close(True)
            desktop.terminate()
        finally:
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=15)
        if action:
            for _ in range(90):
                logs = set(Path(tempfile.gettempdir()).glob("libretranslate-*/deployment.log")) - previous_logs
                if len(logs) == 1:
                    log = next(iter(logs))
                    done = log.with_name("deployment.done")
                    if done.exists() and done.read_text().strip():
                        assert done.read_text().strip() == "0", log.read_text(errors="replace")
                        break
                time.sleep(1)
            else:
                raise AssertionError("Deferred worker did not signal completion: " + str(logs))
            for _ in range(60):
                result = subprocess.run([os.environ.get("LO_UNOPKG", "unopkg"), profile, "list"], capture_output=True, text=True, timeout=30)
                if result.returncode == 0 and ("org.libretranslate.googlealias" in result.stdout) == (action == "alias-enable"):
                    break
                time.sleep(1)
            else:
                print("Last unopkg list:", result.returncode, result.stdout, result.stderr, flush=True)
                for log in Path(tempfile.gettempdir()).glob("libretranslate-*/deployment.log"):
                    print("Deployment log:", log, flush=True)
                    try:
                        print(log.read_bytes().decode("utf-8", errors="replace"), flush=True)
                    except OSError as exc:
                        print(exc, flush=True)
                raise AssertionError("Deferred alias operation did not complete")
            print("Deferred alias operation OK:", action)
    if "--uno-alias" in sys.argv:
        session(False, "alias-enable")
        session(True, "alias-disable")
        session(False)
    else:
        session("--enable-alias" in sys.argv)
server.shutdown()
