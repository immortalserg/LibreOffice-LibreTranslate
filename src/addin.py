import uno
import unohelper
from org.libretranslate import XLibreTranslate
from com.sun.star.lang import XServiceInfo
from translate_client import translate
from settings import load_settings

IMPLEMENTATION = "org.libretranslate.CalcAddIn"
SERVICES = ("com.sun.star.sheet.AddIn", IMPLEMENTATION)

class CalcAddIn(unohelper.Base, XLibreTranslate, XServiceInfo):
    def __init__(self, context):
        self.context = context

    def libretranslate(self, text, source, target):
        try:
            settings = load_settings()
            url = settings["url"]
            if not url:
                return "LibreTranslate: configure server URL"
            return translate(url, text, source or "auto", target,
                             settings["api_key"])
        except Exception as exc:
            return "LibreTranslate: " + type(exc).__name__

    def lt(self, text, source, target):
        return self.libretranslate(text, source, target)

    def googletranslate(self, text, source, target):
        return self.libretranslate(text, source, target)

    def getImplementationName(self):
        return IMPLEMENTATION

    def supportsService(self, name):
        return name in SERVICES

    def getSupportedServiceNames(self):
        return SERVICES

g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(CalcAddIn, IMPLEMENTATION, SERVICES)
