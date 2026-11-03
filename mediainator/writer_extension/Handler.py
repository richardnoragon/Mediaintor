"""UNO protocol handler: menu integration without a separate Python macro provider."""
import importlib.util
from pathlib import Path
import uno
import sys
import unohelper
from com.sun.star.frame import XDispatch, XDispatchProvider
from com.sun.star.lang import XInitialization, XServiceInfo

IMPLEMENTATION = 'org.mediainator.paperinator.Handler'
PROTOCOL = 'org.mediainator.paperinator:'
COMMANDS = ('Connect', 'InsertCitation', 'InsertBibliography', 'SetStyle', 'Refresh', 'Disconnect')


class ScriptContext:
    def __init__(self, context, frame): self.context=context; self.frame=frame
    def getComponentContext(self): return self.context
    def getDocument(self): return self.frame.Controller.Model


class Handler(unohelper.Base, XDispatch, XDispatchProvider, XInitialization, XServiceInfo):
    def __init__(self, context): self.context=context; self.frame=None; self.module=None
    def initialize(self, arguments):
        if arguments: self.frame=arguments[0]
    def getImplementationName(self): return IMPLEMENTATION
    def supportsService(self, name): return name in self.getSupportedServiceNames()
    def getSupportedServiceNames(self): return ('com.sun.star.frame.ProtocolHandler', IMPLEMENTATION)
    def queryDispatch(self, url, target, flags):
        return self if url.Protocol == PROTOCOL and url.Path in COMMANDS else None
    def queryDispatches(self, requests):
        return tuple(self.queryDispatch(r.FeatureURL, r.FrameName, r.SearchFlags) for r in requests)
    def dispatch(self, url, arguments):
        if not self.queryDispatch(url, '', 0) or self.frame is None: return
        if self.module is None:
            path=Path(__file__).parent/'Scripts/python/Paperinator.py'
            spec=importlib.util.spec_from_file_location('paperinator_writer', path)
            self.module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=self.module;spec.loader.exec_module(self.module)
        self.module.XSCRIPTCONTEXT=ScriptContext(self.context, self.frame)
        getattr(self.module, url.Path)()
    def addStatusListener(self, listener, url):
        event=uno.createUnoStruct('com.sun.star.frame.FeatureStateEvent')
        event.Source=self;event.FeatureURL=url;event.IsEnabled=True;event.Requery=False
        listener.statusChanged(event)
    def removeStatusListener(self, listener, url): pass


g_ImplementationHelper=unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Handler, IMPLEMENTATION, ('com.sun.star.frame.ProtocolHandler', IMPLEMENTATION))
