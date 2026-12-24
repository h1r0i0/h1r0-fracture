# Aurora · локальная сборка

Из корня, CPython с Pillow, Blender 4.5.6 LTS и готовая сцена Artifacts/Hands/Viewmodel.blend. Путь и число потоков задаются в Tools/Production.json. Для альтернативного пути есть --blender.

```powershell
python Tools/Production.py --list
python Tools/Production.py --self-test
python Tools/Production.py --plan
python Tools/Production.py --module "Asset Validator"
python Tools/Production.py
```

По умолчанию Render Studio запускает все этапы последовательно. Asset Generator строит Aurora через Knives.py с индексом 0. GripReverse.py создаёт AuroraReverse.jpeg и AuroraClose.jpeg. Animation Pipeline запускает InspectMotion.py для 24 кадров и Inspect.blend. Asset Validator запускает GripQA.py для Reports/Grip.json. AuroraSheet.py создаёт Docs/AuroraSheet.jpeg и Docs/Aurora.webp. Остальные имена зарезервированы и возвращают ошибку при попытке запуска. Встроенные эффекты Aurora не означают готовности отдельных модулей VFX и материалов.

Режим --plan ничего не записывает, показывает ожидающие этапы, включая зависимые. При обычном запуске действительное решение принимается после проверки новых входов. Ключи SHA-256 включают сценарий, конфигурацию, CLI, входные файлы и исполняемый файл Blender для его этапов. Проверяется содержимое всех выходов. Локальный каталог .local/Production/Aurora содержит записи по этапам и изолированные ресурсы Blender. Первый запуск перестраивает ранее созданные производные файлы. --force отключает повторное использование для выбранной цепочки. Не запускать несколько процессов CLI одновременно.

Ошибка останавливает сборку и лишает этап валидного кэша. Повторная попытка перезаписывает производные файлы. Архивировать ручные изменения отдельно. --self-test проверяет временный каталог, изменение входа и выхода, повторное использование, отказ при устаревшем результате и принудительное планирование. Это тест механизма кэша без рендера.
