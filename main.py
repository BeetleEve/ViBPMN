import json
import sys
from pathlib import Path
from PySide6.QtCore import QObject, QUrl, Slot, QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QMainWindow, QFileDialog, QMessageBox, QDialog, QVBoxLayout, QPlainTextEdit, QDialogButtonBox, QLabel, QComboBox, QTabWidget
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel
from plantuml import convert, EXAMPLE
from layout import arrange
from code_examples import examples, REFERENCE

BASE = Path(__file__).resolve().parent
EMPTY = convert('@startuml\nstart\n@enduml')

class Bridge(QObject):
    def __init__(self, window): super().__init__(window); self.window=window
    @Slot()
    def ready(self): self.window.load(self.window.autosave.read_text('utf-8') if self.window.autosave.exists() else EMPTY)
    @Slot(str)
    def result(self, payload):
        data=json.loads(payload)
        callback=self.window.callbacks.pop(data["id"], None)
        if "error" in data:
            QMessageBox.warning(self.window,"Ошибка",data["error"]); return
        if callback: callback(data.get("value"))
    @Slot()
    def changed(self):
        self.window.dirty=True; self.window.title(); self.window.timer.start(1500)

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.resize(1440,900); self.path=None; self.dirty=False; self.callbacks={}; self.request_id=0
        self.autosave=Path.home()/'.vibpmn'/'recovery.bpmn'; self.autosave.parent.mkdir(exist_ok=True)
        self.view=QWebEngineView(); self.setCentralWidget(self.view)
        self.channel=QWebChannel(); self.bridge=Bridge(self); self.channel.registerObject('bridge',self.bridge); self.view.page().setWebChannel(self.channel)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.recover)
        bar=self.addToolBar('Файл'); bar.setMovable(False)
        def action(text, fn, shortcut=None):
            a=QAction(text,self); a.triggered.connect(fn)
            if shortcut: a.setShortcut(QKeySequence(shortcut))
            bar.addAction(a); return a
        action('＋ Новая',self.new,'Ctrl+N'); action('Открыть',self.open,'Ctrl+O'); action('Сохранить',self.save,'Ctrl+S'); action('Сохранить как…',lambda:self.save(True),'Ctrl+Shift+S')
        bar.addSeparator(); action('Вставить код',self.paste,'Ctrl+Shift+V'); action('Экспорт SVG',self.export); action('Авторасстановка',self.auto_layout)
        bar.addSeparator(); action('↶',lambda:self.js("modeler.get('commandStack').undo()"),'Ctrl+Z'); action('↷',lambda:self.js("modeler.get('commandStack').redo()"),'Ctrl+Y'); action('Вписать',lambda:self.js('fit()'),'Ctrl+0')
        self.statusBar().showMessage('Двойной щелчок — текст • Delete — удалить • Ctrl + колесо — масштаб • Перетаскивайте элементы из палитры')
        self.view.setUrl(QUrl.fromLocalFile(str(BASE/'assets'/'editor.html'))); self.title()
    def title(self): self.setWindowTitle(f"{'* ' if self.dirty else ''}{self.path.name if self.path else 'Новая схема'} — ViBPMN")
    def js(self, code, callback=None):
        self.view.page().runJavaScript(code, callback or (lambda _:None))
    def request(self, expression, callback):
        # Async JS results are delivered through a short-lived WebChannel slot.
        self.request_id+=1
        ident=self.request_id
        self.callbacks[ident]=callback
        self.js(f"(async()=>{{try{{bridge.result(JSON.stringify({{id:{ident},value:await ({expression})}}))}}catch(e){{bridge.result(JSON.stringify({{id:{ident},error:e.message}}))}}}})()")
    def load(self, xml):
        self.request('loadXML('+json.dumps(xml)+')',self.loaded)
    def loaded(self,error):
        if error: QMessageBox.warning(self,'Ошибка BPMN',str(error))
        else: self.title()
    def confirm(self):
        if not self.dirty: return True
        return QMessageBox.question(self,'Несохранённая схема','Продолжить без сохранения изменений?',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes
    def new(self):
        if self.confirm(): self.path=None; self.dirty=False; self.load(EMPTY)
    def open(self):
        if not self.confirm(): return
        p,_=QFileDialog.getOpenFileName(self,'Открыть BPMN','','BPMN (*.bpmn *.xml)')
        if p:
            try: xml=Path(p).read_text('utf-8-sig'); self.path=Path(p); self.dirty=False; self.load(xml)
            except OSError as e: QMessageBox.warning(self,'Ошибка',str(e))
    def write(self,path,text):
        try:
            temp=path.with_suffix(path.suffix+'.tmp'); temp.write_text(text,'utf-8'); temp.replace(path)
            return True
        except OSError as e: QMessageBox.warning(self,'Ошибка записи',str(e)); return False
    def save(self,as_new=False):
        p=self.path
        if as_new or p is None:
            name,_=QFileDialog.getSaveFileName(self,'Сохранить BPMN',str(p or 'diagram.bpmn'),'BPMN (*.bpmn)')
            if not name: return
            p=Path(name)
        def done(xml):
            if self.write(p,xml): self.path=p; self.dirty=False; self.title(); self.statusBar().showMessage('Сохранено: '+str(p),4000)
        self.request('getXML()',done)
    def recover(self): self.request('getXML()',lambda xml:self.write(self.autosave,xml))
    def export(self):
        name,_=QFileDialog.getSaveFileName(self,'Экспорт SVG','diagram.svg','SVG (*.svg)')
        if name: self.request('getSVG()',lambda svg:self.write(Path(name),svg))
    def auto_layout(self):
        def apply(xml):
            try: result=arrange(xml)
            except (ValueError, KeyError) as e:
                QMessageBox.warning(self,"Авторасстановка",str(e)); return
            self.load(result); self.dirty=True; self.title(); self.timer.start(1500)
        self.request("getXML()",apply)
    def paste(self):
        dialog=QDialog(self); dialog.setWindowTitle('Вставить код — PlantUML'); dialog.resize(780,650)
        layout=QVBoxLayout(dialog); layout.addWidget(QLabel('Выберите пример или вставьте свой код. Построение заменит текущую схему.'))
        samples=examples(EXAMPLE); selector=QComboBox(); selector.addItems(samples); layout.addWidget(selector)
        tabs=QTabWidget(); layout.addWidget(tabs)
        edit=QPlainTextEdit(); edit.setStyleSheet('font-family: Consolas; font-size: 14px')
        reference=QPlainTextEdit(REFERENCE); reference.setReadOnly(True)
        tabs.addTab(edit,'Код схемы'); tabs.addTab(reference,'Все команды и варианты')
        def select_example(name): edit.setPlainText(samples[name]); tabs.setCurrentIndex(0)
        selector.currentTextChanged.connect(select_example)
        selector.setCurrentIndex(1); select_example(selector.currentText())
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel); buttons.button(QDialogButtonBox.Ok).setText('Построить схему'); layout.addWidget(buttons)
        buttons.rejected.connect(dialog.reject)
        def build():
            try: xml=convert(edit.toPlainText())
            except (ValueError, KeyError) as e: QMessageBox.warning(dialog,'Ошибка PlantUML',str(e)); return
            if self.confirm(): self.path=None; self.load(xml); self.dirty=True; self.title(); dialog.accept()
        buttons.accepted.connect(build); dialog.exec()
    def closeEvent(self,event):
        if self.confirm(): event.accept()
        else: event.ignore()

if __name__=='__main__':
    app=QApplication(sys.argv); app.setApplicationName('ViBPMN'); window=Window(); window.show(); sys.exit(app.exec())
