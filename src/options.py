import json
import sys
import os
import subprocess
import tempfile
import shutil

def trace(message):
    print('LibreTranslate deployment: ' + message, file=sys.stderr, flush=True)
import uno
from pathlib import Path
from urllib.request import urlopen
import unohelper
from com.sun.star.task import XJobExecutor
from com.sun.star.awt import XActionListener
from com.sun.star.ucb import XCommandEnvironment, XProgressHandler
from com.sun.star.task import XInteractionHandler, XInteractionApprove, XInteractionAbort
from settings import load_settings, save_settings, save_preferences

class Listener(unohelper.Base, XActionListener):
    def __init__(self, dialog):
        self.dialog = dialog
    def actionPerformed(self, event):
        d = self.dialog
        try:
            url = d.getControl("url").getText().strip().rstrip("/")
            if not url.startswith(("http://", "https://")):
                raise ValueError("Invalid URL")
            with urlopen(url + "/languages", timeout=10) as response:
                languages = json.load(response)
            d.getControl("status").getModel().Label = "OK: " + ", ".join(x["code"] for x in languages)
        except Exception as exc:
            d.getControl("status").getModel().Label = str(exc)[:100]
    def disposing(self, event):
        pass

class CommandEnvironment(unohelper.Base, XCommandEnvironment, XProgressHandler, XInteractionHandler):
    def getInteractionHandler(self):
        return self
    def getProgressHandler(self):
        return self
    def push(self, status):
        pass
    def update(self, status):
        pass
    def pop(self):
        pass
    def handle(self, request):
        continuations = request.getContinuations()
        for continuation in continuations:
            if isinstance(continuation, XInteractionApprove):
                continuation.select()
                return
        for continuation in continuations:
            if isinstance(continuation, XInteractionAbort):
                continuation.select()
                return

def alias_packages(context):
    manager = context.getValueByName("/singletons/com.sun.star.deployment.ExtensionManager")
    return manager, [p for p in manager.getDeployedExtensions("user", None, CommandEnvironment())
                     if p.getIdentifier().IsPresent and p.getIdentifier().Value == "org.libretranslate.googlealias"]

def set_alias(context, wanted):
    manager, packages = alias_packages(context)
    if bool(packages) == wanted:
        return None
    if sys.platform not in ("linux", "win32"):
        raise ValueError("Automatic alias switching requires Linux or Windows.")
    provider = context.getValueByName("/singletons/com.sun.star.deployment.PackageInformationProvider")
    location = provider.getPackageLocation("org.libretranslate.calc")
    expander = context.getValueByName("/singletons/com.sun.star.util.theMacroExpander")
    profile = expander.expandMacros("$UserInstallation")
    if not profile.startswith("file:"):
        raise ValueError("Cannot determine LibreOffice profile")
    executable = shutil.which("unopkg.com" if sys.platform == "win32" else "unopkg")
    if not executable and sys.platform == "win32":
        program = expander.expandMacros("$BRAND_BASE_DIR")
        if program.startswith("file:"):
            candidate = Path(uno.fileUrlToSystemPath(program)) / "program" / "unopkg.com"
            if candidate.is_file():
                executable = str(candidate)
    if not executable:
        raise ValueError("unopkg not found")
    directory = Path(tempfile.mkdtemp(prefix="libretranslate-"))
    target = directory / "google-alias.oxt"
    if wanted:
        shutil.copyfile(Path(uno.fileUrlToSystemPath(location)) / target.name, target)
    args = [executable, "-env:UserInstallation=" + profile]
    args += ["add", "--force", str(target)] if wanted else ["remove", "org.libretranslate.googlealias"]
    log = directory / "deployment.log"
    done = directory / "deployment.done"
    lock = Path(uno.fileUrlToSystemPath(profile)) / ".lock"
    # Wait for the current office process to exit before modifying its profile.
    script = 'pid="$1"; lock="$2"; done="$3"; shift 3; while kill -0 "$pid" 2>/dev/null; do sleep 1; done; i=0; while [ -e "$lock" ] && [ "$i" -lt 60 ]; do sleep 1; i=$((i+1)); done; "$@"; rc=$?; printf "%s" "$rc" > "$done"; exit "$rc"'
    with log.open("w") as output:
        if sys.platform == "win32":
            def quote(value):
                return "'" + str(value).replace("'", "''") + "'"
            command = "Wait-Process -Id " + str(os.getpid()) + " -ErrorAction SilentlyContinue; $lock = " + quote(lock) + "; for ($i=0; (Test-Path -LiteralPath $lock) -and $i -lt 60; $i++) { Start-Sleep -Seconds 1 }; & " + " ".join(quote(a) for a in args) + "; $rc=$LASTEXITCODE; Set-Content -LiteralPath " + quote(done) + " -Value $rc; exit $rc"
            import base64
            encoded = base64.b64encode(command.encode("utf-16-le")).decode("ascii")
            subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                             stdin=subprocess.DEVNULL, stdout=output, stderr=output,
                             creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
        else:
            subprocess.Popen(["/bin/sh", "-c", script, "alias-worker", str(os.getpid()), str(lock), str(done), *args],
                             stdin=subprocess.DEVNULL, stdout=output, stderr=output, start_new_session=True)
    print("LibreTranslate deployment log: " + str(log), file=sys.stderr, flush=True)
    return str(log)


def show_range_dialog(context, doc, selection):
    from range_translate import translate_selection
    sm = context.ServiceManager
    toolkit = sm.createInstanceWithContext("com.sun.star.awt.Toolkit", context)
    parent = doc.getCurrentController().getFrame().getContainerWindow()
    def message(text, kind="errorbox"):
        box = toolkit.createMessageBox(parent, uno.Enum("com.sun.star.awt.MessageBoxType", kind.upper()), 1, "LibreTranslate", text)
        try:
            box.execute()
        finally:
            box.dispose()
    try:
        selection.getRangeAddress()
        cfg = load_settings()
        with urlopen(cfg["url"].rstrip("/") + "/languages", timeout=10) as response:
            languages = json.load(response)
        codes = [x["code"] for x in languages if x["code"] != "auto"]
        labels = tuple(x["name"] + " (" + x["code"] + ")" for x in languages if x["code"] != "auto")
        if not codes:
            raise ValueError("No languages available")
    except Exception as exc:
        message(str(exc))
        return
    model = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", context)
    model.Width, model.Height, model.Title = 260, 145, "Translate selection"
    def add(name, kind, x, y, w, h, **props):
        item = model.createInstance("com.sun.star.awt.UnoControl" + kind + "Model")
        item.Name = name
        item.PositionX, item.PositionY, item.Width, item.Height = x, y, w, h
        for key, value in props.items():
            setattr(item, key, value)
        model.insertByName(name, item)
    add("sourceLabel", "FixedText", 8, 8, 244, 10, Label="Source language")
    add("source", "ListBox", 8, 20, 244, 14, Dropdown=True, StringItemList=("Auto detect",) + labels)
    add("targetLabel", "FixedText", 8, 39, 244, 10, Label="Target language")
    add("target", "ListBox", 8, 51, 244, 14, Dropdown=True, StringItemList=labels)
    add("modeLabel", "FixedText", 8, 70, 244, 10, Label="Destination")
    add("mode", "ListBox", 8, 82, 244, 14, Dropdown=True, StringItemList=("New sheet", "To the right", "Replace original"))
    add("ok", "Button", 144, 120, 50, 14, Label="Translate", PushButtonType=1)
    add("cancel", "Button", 202, 120, 50, 14, Label="Cancel", PushButtonType=2)
    dialog = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialog", context)
    dialog.setModel(model)
    dialog.createPeer(toolkit, parent)
    try:
        dialog.getControl("source").selectItemPos((["auto"] + codes).index(cfg["source"]) if cfg["source"] in ["auto"] + codes else 0, True)
        dialog.getControl("target").selectItemPos(codes.index(cfg["target"]) if cfg["target"] in codes else (codes.index("en") if "en" in codes else 0), True)
        dialog.getControl("mode").selectItemPos(1 if cfg["mode"] == "right" else 0, True)
        if dialog.execute() != 1:
            return
        source = (["auto"] + codes)[dialog.getControl("source").getSelectedItemPos()]
        target = codes[dialog.getControl("target").getSelectedItemPos()]
        mode = ("new_sheet", "right", "replace")[dialog.getControl("mode").getSelectedItemPos()]
    finally:
        dialog.dispose()
    try:
        count = translate_selection(doc, selection, cfg, source, target, mode)
        save_preferences(source, target, mode)
        message("Translated cells: " + str(count), "infobox")
    except Exception as exc:
        message(str(exc))

class Options(unohelper.Base, XJobExecutor):
    def __init__(self, context):
        self.context = context
    def trigger(self, args):
        if args == "translate-selection" or args.startswith("range-test:"):
            from range_translate import translate_selection
            desktop = self.context.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", self.context)
            doc = desktop.getCurrentComponent()
            if doc is None:
                components = desktop.getComponents().createEnumeration()
                candidates = []
                while components.hasMoreElements():
                    component = components.nextElement()
                    if component.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
                        candidates.append(component)
                if len(candidates) == 1:
                    doc = candidates[0]
            if doc is None or not doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
                raise ValueError("No unambiguous Calc document available")
            selection = doc.getCurrentController().getSelection()
            if args == "translate-selection":
                show_range_dialog(self.context, doc, selection)
            else:
                translate_selection(doc, selection, load_settings(), "en", "fr", args.split(":", 1)[1])
            return
        if args == "alias-enable":
            set_alias(self.context, True)
            return
        if args == "alias-disable":
            set_alias(self.context, False)
            return
        sm = self.context.ServiceManager
        model = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", self.context)
        model.Width = 260
        model.Height = 150
        enabled = bool(alias_packages(self.context)[1])
        model.Title = "LibreTranslate"
        def add(name, kind, x, y, w, h, **props):
            item = model.createInstance("com.sun.star.awt.UnoControl" + kind + "Model")
            item.Name = name
            item.PositionX, item.PositionY, item.Width, item.Height = x, y, w, h
            for key, value in props.items():
                setattr(item, key, value)
            model.insertByName(name, item)
        cfg = load_settings()
        add("urlLabel", "FixedText", 8, 8, 244, 10, Label="Server URL")
        add("url", "Edit", 8, 20, 244, 14, Text=cfg["url"])
        add("keyLabel", "FixedText", 8, 38, 244, 10, Label="API key (optional)")
        add("key", "Edit", 8, 50, 244, 14, Text=cfg["api_key"], EchoChar=42)
        add("test", "Button", 8, 70, 90, 14, Label="Test connection")
        add("status", "FixedText", 8, 87, 244, 12, Label="")
        add("google", "CheckBox", 8, 103, 244, 12, Label="Enable GOOGLETRANSLATE (restart required)", State=int(enabled))
        add("ok", "Button", 144, 130, 50, 14, Label="Save", PushButtonType=1)
        add("cancel", "Button", 202, 130, 50, 14, Label="Cancel", PushButtonType=2)
        dialog = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialog", self.context)
        dialog.setModel(model)
        toolkit = sm.createInstanceWithContext("com.sun.star.awt.Toolkit", self.context)
        dialog.createPeer(toolkit, None)
        listener = Listener(dialog)
        dialog.getControl("test").addActionListener(listener)
        try:
            while dialog.execute() == 1:
                try:
                    save_settings(dialog.getControl("url").getText(), dialog.getControl("key").getText())
                    wanted = bool(dialog.getControl("google").getState())
                    log = set_alias(self.context, wanted)
                    if log:
                        dialog.getControl("status").getModel().Label = "Close LibreOffice fully; wait a few seconds before reopening."
                        dialog.getControl("ok").getModel().Label = "Close"
                        dialog.execute()
                    break
                except Exception as exc:
                    dialog.getControl("status").getModel().Label = str(exc)
        finally:
            dialog.dispose()

g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Options, "org.libretranslate.Options", ("org.libretranslate.Options",))
