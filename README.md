# ViBPMN

Редактор BPMN для Windows. Можно рисовать схему мышкой или вставить PlantUML: приложение построит блоки и расставит стрелки. Работает без интернета.

Скачайте **ViBPMN.exe** в [Releases](https://github.com/BeetleEve/ViBPMN/releases) и запустите. Python устанавливать не нужно.

- «Вставить код» — построить схему из PlantUML Activity (действия, дорожки, условия, циклы и параллельные ветки).
- Для точных типов BPMN есть расширенные команды: хранилища, документы, связи данных, таймеры, задачи и события. В окне вставки — готовые примеры и вкладка «Все команды и варианты».
- «Авторасстановка» — привести блоки и стрелки в порядок.
- Ctrl+S — сохранить BPMN. Есть экспорт в SVG.

Из исходников: установите зависимости из `requirements.txt` и запустите `main.py`.
Сборка EXE: `python -m pip install pyinstaller`, затем `python -m PyInstaller --noconfirm ViBPMN.spec`.

Сделано на Python, PySide6 и bpmn.io. Лицензия bpmn-js — в `assets/package/LICENSE`.
