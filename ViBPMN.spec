# Build: .venv\Scripts\python.exe -m PyInstaller --noconfirm ViBPMN.spec
datas = [
    ('assets/editor.html', 'assets'),
    ('assets/package/LICENSE', 'assets/package'),
    ('assets/package/dist/bpmn-modeler.production.min.js', 'assets/package/dist'),
    ('assets/package/dist/assets', 'assets/package/dist/assets'),
]
a = Analysis(['main.py'], pathex=[], binaries=[], datas=datas,
             hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='ViBPMN',
          debug=False, strip=False, upx=False, console=False)
