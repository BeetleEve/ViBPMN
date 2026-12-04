import os,json
os.environ['QT_QPA_PLATFORM']='offscreen'
from main import *
def main():
    app=QApplication([]);w=Window();samples=list(examples(EXAMPLE).items());fail=[]
    def run():
        if not samples:
            print('FAILURES',len(fail),flush=True);app.exit(1 if fail else 0);return
        name,code=samples.pop(0)
        def loaded(error):
            print('IMPORT',name,repr(error),flush=True)
            if error:fail.append(name)
            w.request("JSON.stringify({nodes:modeler.get('elementRegistry').getAll().length, data:modeler.get('elementRegistry').filter(e=>e.type==='bpmn:DataInputAssociation'||e.type==='bpmn:DataOutputAssociation').map(e=>[e.type,e.source.id,e.target.id])})",lambda result:checked(result))
        def checked(result):
            print(result,flush=True)
            w.request('getXML()',roundtrip)
        def roundtrip(xml):
            try: updated=arrange(xml)
            except Exception as e:
                print('ROUNDTRIP ERROR',str(e),flush=True);fail.append(name);run();return
            def reloaded(error):
                if error: fail.append(name)
                w.request('getSVG()',lambda svg:QTimer.singleShot(10,run))
            w.request('loadXML('+json.dumps(updated)+')',reloaded)
        w.request('loadXML('+json.dumps(convert(code))+')',loaded)
    QTimer.singleShot(2000,run);QTimer.singleShot(40000,lambda:app.exit(2));app.exec();sys.exit(1 if fail or samples else 0)

if __name__ == '__main__':
    main()
