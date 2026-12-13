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
from com.sun.star.task import XJobExecutor, XJob
from com.sun.star.ui import XContextMenuInterceptor
from com.sun.star.awt import XActionListener
from com.sun.star.ucb import XCommandEnvironment, XProgressHandler
from com.sun.star.task import XInteractionHandler, XInteractionApprove, XInteractionAbort
from settings import load_settings, save_settings, save_preferences


UI_TRANSLATIONS = {
    "ru": {
        "Translate selection": "Перевести выделенное",
        "Source language": "Исходный язык",
        "Auto detect": "Автоопределение",
        "Target language": "Язык перевода",
        "Destination": "Размещение",
        "New sheet": "На новый лист",
        "To the right": "Справа",
        "Replace original": "Заменить оригинал",
        "Translate": "Перевести",
        "Cancel": "Отмена",
        "Server URL": "Адрес сервера",
        "API key (optional)": "Ключ API (необязательно)",
        "Test connection": "Проверить соединение",
        "Enable GOOGLETRANSLATE (restart required)": "Включить GOOGLETRANSLATE (нужен перезапуск)",
        "Save": "Сохранить",
        "Close": "Закрыть",
        "Close LibreOffice fully; wait a few seconds before reopening.": "Полностью закройте LibreOffice и подождите несколько секунд.",
        "No languages available": "Нет доступных языков",
        "Translated cells: ": "Переведено ячеек: "
    },
    "fr": {
        "Translate selection": "Traduire la sélection",
        "Source language": "Langue source",
        "Auto detect": "Détection automatique",
        "Target language": "Langue cible",
        "Destination": "Destination",
        "New sheet": "Nouvelle feuille",
        "To the right": "À droite",
        "Replace original": "Remplacer le texte original",
        "Translate": "Traduire",
        "Cancel": "Annuler",
        "Server URL": "URL du serveur",
        "API key (optional)": "Clé API (facultative)",
        "Test connection": "Tester la connexion",
        "Enable GOOGLETRANSLATE (restart required)": "Activer GOOGLETRANSLATE (redémarrage requis)",
        "Save": "Enregistrer",
        "Close": "Fermer",
        "Close LibreOffice fully; wait a few seconds before reopening.": "Fermez complètement LibreOffice et attendez quelques secondes.",
        "No languages available": "Aucune langue disponible",
        "Translated cells: ": "Cellules traduites : "
    },
    "de": {
        "Translate selection": "Auswahl übersetzen",
        "Source language": "Ausgangssprache",
        "Auto detect": "Automatisch erkennen",
        "Target language": "Zielsprache",
        "Destination": "Ziel",
        "New sheet": "Neues Tabellenblatt",
        "To the right": "Rechts daneben",
        "Replace original": "Original ersetzen",
        "Translate": "Übersetzen",
        "Cancel": "Abbrechen",
        "Server URL": "Server-URL",
        "API key (optional)": "API-Schlüssel (optional)",
        "Test connection": "Verbindung testen",
        "Enable GOOGLETRANSLATE (restart required)": "GOOGLETRANSLATE aktivieren (Neustart nötig)",
        "Save": "Speichern",
        "Close": "Schließen",
        "Close LibreOffice fully; wait a few seconds before reopening.": "LibreOffice vollständig schließen und einige Sekunden warten.",
        "No languages available": "Keine Sprachen verfügbar",
        "Translated cells: ": "Übersetzte Zellen: "
    },
    "it": {
        "Translate selection": "Traduci selezione",
        "Source language": "Lingua di origine",
        "Auto detect": "Rilevamento automatico",
        "Target language": "Lingua di destinazione",
        "Destination": "Destinazione",
        "New sheet": "Nuovo foglio",
        "To the right": "A destra",
        "Replace original": "Sostituisci originale",
        "Translate": "Traduci",
        "Cancel": "Annulla",
        "Server URL": "URL del server",
        "API key (optional)": "Chiave API (facoltativa)",
        "Test connection": "Verifica connessione",
        "Enable GOOGLETRANSLATE (restart required)": "Attiva GOOGLETRANSLATE (riavvio necessario)",
        "Save": "Salva",
        "Close": "Chiudi",
        "Close LibreOffice fully; wait a few seconds before reopening.": "Chiudi completamente LibreOffice e attendi alcuni secondi.",
        "No languages available": "Nessuna lingua disponibile",
        "Translated cells: ": "Celle tradotte: "
    },
    "es": {
        "Translate selection": "Traducir selección",
        "Source language": "Idioma de origen",
        "Auto detect": "Detección automática",
        "Target language": "Idioma de destino",
        "Destination": "Destino",
        "New sheet": "Nueva hoja",
        "To the right": "A la derecha",
        "Replace original": "Reemplazar original",
        "Translate": "Traducir",
        "Cancel": "Cancelar",
        "Server URL": "URL del servidor",
        "API key (optional)": "Clave API (opcional)",
        "Test connection": "Probar conexión",
        "Enable GOOGLETRANSLATE (restart required)": "Activar GOOGLETRANSLATE (requiere reinicio)",
        "Save": "Guardar",
        "Close": "Cerrar",
        "Close LibreOffice fully; wait a few seconds before reopening.": "Cierre LibreOffice por completo y espere unos segundos.",
        "No languages available": "No hay idiomas disponibles",
        "Translated cells: ": "Celdas traducidas: "
    },
    "lb": {
        "Translate selection": "Auswiel iwwersetzen",
        "Source language": "Quellsprooch",
        "Auto detect": "Automatesch erkennen",
        "Target language": "Zilsprooch",
        "Destination": "Zil",
        "New sheet": "Neit Tabellenblat",
        "To the right": "Riets",
        "Replace original": "Original ersetzen",
        "Translate": "Iwwersetzen",
        "Cancel": "Ofbriechen",
        "Server URL": "Server-URL",
        "API key (optional)": "API-Schlëssel (optional)",
        "Test connection": "Verbindung testen",
        "Enable GOOGLETRANSLATE (restart required)": "GOOGLETRANSLATE aktivéieren (Neistart néideg)",
        "Save": "Späicheren",
        "Close": "Zoumaachen",
        "Close LibreOffice fully; wait a few seconds before reopening.": "Maacht LibreOffice ganz zou a waart e puer Sekonnen.",
        "No languages available": "Keng Sprooche verfügbar",
        "Translated cells: ": "Iwwersaten Zellen: "
    }
}

def ui_translator(context):
    try:
        sm = context.ServiceManager
        provider = sm.createInstanceWithContext("com.sun.star.configuration.ConfigurationProvider", context)
        arg = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
        arg.Name = "nodepath"
        arg.Value = "/org.openoffice.Setup/L10N"
        config = provider.createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", (arg,))
        locale = config.getPropertyValue("ooLocale")
        lang = locale.replace("_", "-").split("-")[0].lower()
        if lang == "lu":
            lang = "lb"
    except Exception:
        lang = "en"
    return lambda text: UI_TRANSLATIONS.get(lang, {}).get(text, text)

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
    tr = ui_translator(context)
    from range_translate import translate_selection, TranslationCancelled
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
            raise ValueError(tr("No languages available"))
    except Exception as exc:
        message(str(exc))
        return
    model = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", context)
    model.Width, model.Height, model.Title = 260, 145, tr("Translate selection")
    def add(name, kind, x, y, w, h, **props):
        item = model.createInstance("com.sun.star.awt.UnoControl" + kind + "Model")
        item.Name = name
        item.PositionX, item.PositionY, item.Width, item.Height = x, y, w, h
        for key, value in props.items():
            setattr(item, key, value)
        model.insertByName(name, item)
    add("sourceLabel", "FixedText", 8, 8, 244, 10, Label=tr("Source language"))
    add("source", "ListBox", 8, 20, 244, 14, Dropdown=True, StringItemList=(tr("Auto detect"),) + labels)
    add("targetLabel", "FixedText", 8, 39, 244, 10, Label=tr("Target language"))
    add("target", "ListBox", 8, 51, 244, 14, Dropdown=True, StringItemList=labels)
    add("modeLabel", "FixedText", 8, 70, 244, 10, Label=tr("Destination"))
    add("mode", "ListBox", 8, 82, 244, 14, Dropdown=True, StringItemList=(tr("New sheet"), tr("To the right"), tr("Replace original")))
    add("ok", "Button", 144, 120, 50, 14, Label=tr("Translate"), PushButtonType=1)
    add("cancel", "Button", 202, 120, 50, 14, Label=tr("Cancel"), PushButtonType=2)
    dialog = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialog", context)
    dialog.setModel(model)
    dialog.createPeer(toolkit, parent)
    try:
        dialog.getControl("source").selectItemPos((["auto"] + codes).index(cfg["source"]) if cfg["source"] in ["auto"] + codes else 0, True)
        dialog.getControl("target").selectItemPos(codes.index(cfg["target"]) if cfg["target"] in codes else (codes.index("en") if "en" in codes else 0), True)
        dialog.getControl("mode").selectItemPos(1 if cfg["mode"] == "right" else 0, True)
        if dialog.execute() != 1:
            return
        positions = [dialog.getControl(name).getSelectedItemPos() for name in ("source", "target", "mode")]
        if not (0 <= positions[0] <= len(codes) and 0 <= positions[1] < len(codes) and 0 <= positions[2] < 3):
            message(tr("Select source and target languages"))
            return
        source = (["auto"] + codes)[positions[0]]
        target = codes[positions[1]]
        mode = ("new_sheet", "right", "replace")[positions[2]]
    finally:
        dialog.dispose()
    progress_model = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", context)
    progress_model.Width, progress_model.Height = 220, 65
    progress_model.Title = tr("Translate selection")
    progress_model.Closeable = False
    def progress_control(name, kind, x, y, w, h, **props):
        item = progress_model.createInstance("com.sun.star.awt.UnoControl" + kind + "Model")
        item.Name = name
        item.PositionX, item.PositionY, item.Width, item.Height = x, y, w, h
        for key, value in props.items():
            setattr(item, key, value)
        progress_model.insertByName(name, item)
    progress_control("status", "FixedText", 8, 8, 204, 12, Label="0 / 0")
    progress_control("bar", "ProgressBar", 8, 24, 204, 12, ProgressValueMin=0, ProgressValueMax=100)
    progress_control("cancel", "Button", 154, 43, 58, 14, Label=tr("Cancel"))
    progress_dialog = sm.createInstanceWithContext("com.sun.star.awt.UnoControlDialog", context)
    progress_dialog.setModel(progress_model)
    progress_dialog.createPeer(toolkit, parent)
    class CancelListener(unohelper.Base, XActionListener):
        cancelled = False
        def actionPerformed(self, event):
            self.cancelled = True
        def disposing(self, event):
            pass
    listener = CancelListener()
    progress_dialog.getControl("cancel").addActionListener(listener)
    failure = None
    cancelled = False
    def progress(done, total):
        progress_dialog.getControl("status").getModel().Label = str(done) + " / " + str(total)
        progress_dialog.getControl("bar").setValue(int(100 * done / max(total, 1)))
        toolkit.processEventsToIdle()
        return not listener.cancelled
    try:
        progress_dialog.setVisible(True)
        parent.setEnable(False)
        count = translate_selection(doc, selection, cfg, source, target, mode, progress=progress)
    except TranslationCancelled:
        cancelled = True
    except Exception as exc:
        failure = str(exc)
    finally:
        try:
            progress_dialog.dispose()
        finally:
            parent.setEnable(True)
    if cancelled:
        return
    if failure is not None:
        message(failure)
        return
    try:
        save_preferences(source, target, mode)
    except Exception as exc:
        message(tr("Translated cells: ") + str(count) + "\n" + str(exc))
        return
    message(tr("Translated cells: ") + str(count), "infobox")

class Options(unohelper.Base, XJobExecutor):
    def __init__(self, context):
        self.context = context
    def trigger(self, args):
        tr = ui_translator(self.context)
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
        add("urlLabel", "FixedText", 8, 8, 244, 10, Label=tr("Server URL"))
        add("url", "Edit", 8, 20, 244, 14, Text=cfg["url"])
        add("keyLabel", "FixedText", 8, 38, 244, 10, Label=tr("API key (optional)"))
        add("key", "Edit", 8, 50, 244, 14, Text=cfg["api_key"], EchoChar=42)
        add("test", "Button", 8, 70, 90, 14, Label=tr("Test connection"))
        add("status", "FixedText", 8, 87, 244, 12, Label="")
        add("google", "CheckBox", 8, 103, 244, 12, Label=tr("Enable GOOGLETRANSLATE (restart required)"), State=int(enabled))
        add("ok", "Button", 144, 130, 50, 14, Label=tr("Save"), PushButtonType=1)
        add("cancel", "Button", 202, 130, 50, 14, Label=tr("Cancel"), PushButtonType=2)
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
                        dialog.getControl("status").getModel().Label = tr("Close LibreOffice fully; wait a few seconds before reopening.")
                        dialog.getControl("ok").getModel().Label = tr("Close")
                        dialog.execute()
                    break
                except Exception as exc:
                    dialog.getControl("status").getModel().Label = str(exc)
        finally:
            dialog.dispose()

class ContextMenu(unohelper.Base, XContextMenuInterceptor):
    def __init__(self, context):
        self.context = context

    def notifyContextMenuExecute(self, event):
        ignored = uno.Enum("com.sun.star.ui.ContextMenuInterceptorAction", "IGNORED")
        try:
            controller = event.Selection
            selection = controller.getSelection()
            selection.getRangeAddress()
            menu = event.ActionTriggerContainer
            item = menu.createInstance("com.sun.star.ui.ActionTrigger")
            item.Text = "LibreTranslate: " + ui_translator(self.context)("Translate selection")
            item.CommandURL = "service:org.libretranslate.Options?translate-selection"
            menu.insertByIndex(menu.getCount(), item)
            return uno.Enum("com.sun.star.ui.ContextMenuInterceptorAction", "CONTINUE_MODIFIED")
        except Exception:
            return ignored


class ViewJob(unohelper.Base, XJob):
    def __init__(self, context):
        self.context = context

    def execute(self, args):
        try:
            environment = next(a.Value for a in args if a.Name == "Environment")
            values = {a.Name: a.Value for a in environment}
            doc = values.get("Model")
            if doc is not None and doc.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
                controller = doc.getCurrentController()
                if controller is not None:
                    controller.registerContextMenuInterceptor(ContextMenu(self.context))
        except Exception as exc:
            trace("Context menu registration: " + str(exc))
        return ()


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Options, "org.libretranslate.Options", ("org.libretranslate.Options",))

g_ImplementationHelper.addImplementation(ViewJob, "org.libretranslate.ViewJob", ("org.libretranslate.ViewJob",))
