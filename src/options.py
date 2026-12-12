import json
import sys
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
from settings import load_settings, save_settings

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
    trace('enumerating packages')
    manager, packages = alias_packages(context)
    trace('packages enumerated')
    environment = CommandEnvironment()
    trace('creating abort channel')
    abort = manager.createAbortChannel()
    trace('abort channel created')
    if wanted and not packages:
        trace('getting package provider')
        provider = context.getValueByName("/singletons/com.sun.star.deployment.PackageInformationProvider")
        location = provider.getPackageLocation("org.libretranslate.calc")
        trace("adding package: " + location)
        with tempfile.TemporaryDirectory(prefix="libretranslate-") as directory:
            source = Path(uno.fileUrlToSystemPath(location)) / "google-alias.oxt"
            target = Path(directory) / "google-alias.oxt"
            shutil.copyfile(source, target)
            properties = uno.Any("[]com.sun.star.beans.NamedValue", ())
            uno.invoke(manager, "addExtension", (target.as_uri(), properties, "user", abort, environment))
        trace("package added")
    elif not wanted:
        for package in packages:
            manager.removeExtension(package.getIdentifier().Value, package.getName(), "user", abort, environment)

class Options(unohelper.Base, XJobExecutor):
    def __init__(self, context):
        self.context = context
    def trigger(self, args):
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
                    set_alias(self.context, wanted)
                    break
                except Exception as exc:
                    dialog.getControl("status").getModel().Label = str(exc)
        finally:
            dialog.dispose()

g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Options, "org.libretranslate.Options", ("org.libretranslate.Options",))
