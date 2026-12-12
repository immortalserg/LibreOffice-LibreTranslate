import json
from urllib.request import urlopen
import unohelper
from com.sun.star.task import XJobExecutor
from com.sun.star.awt import XActionListener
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

class Options(unohelper.Base, XJobExecutor):
    def __init__(self, context):
        self.context = context
    def trigger(self, args):
        sm = self.context.ServiceManager
        model = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", self.context)
        model.Width = 260
        model.Height = 125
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
        add("ok", "Button", 144, 105, 50, 14, Label="Save", PushButtonType=1)
        add("cancel", "Button", 202, 105, 50, 14, Label="Cancel", PushButtonType=2)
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
                    break
                except ValueError as exc:
                    dialog.getControl("status").getModel().Label = str(exc)
        finally:
            dialog.dispose()

g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Options, "org.libretranslate.Options", ("org.libretranslate.Options",))
