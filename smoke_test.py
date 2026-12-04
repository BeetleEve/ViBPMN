import os
os.environ['QT_QPA_PLATFORM']='offscreen'
from main import *
app=QApplication([])
w=Window()
def verify():
    def loaded(err):
        print('IMPORT:',repr(err),flush=True)
        w.request('getXML()',saved)
    w.request('loadXML('+json.dumps(convert(EXAMPLE))+')',loaded)
def saved(xml):
    print('XML:',len(xml),'exclusiveGateway' in xml,flush=True)
    w.request('getSVG()',svg)
def svg(value):
    print('SVG:',len(value),flush=True)
    app.quit()
QTimer.singleShot(5000,verify)
QTimer.singleShot(18000,app.quit)
app.exec()
