# Проверки и передача в UE 5.7

В публичной main и PR стандартные Windows 2022 и Ubuntu 24.04 собирают Tests/*.cpp после изменений Source, Tests или workflow. Ручной запуск во вкладке Actions. Права только на чтение содержимого. В приватном репозитории job пропускается.

## Облачная проверка 24 декабря

* [GitHub Actions](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) предоставляет бесплатные стандартные машины публичным репозиториям. На Windows заявлено 14 ГБ SSD. Используем для C++ без движка.
* [Azure Pipelines](https://learn.microsoft.com/en-us/azure/devops/pipelines/agents/hosted?view=azure-devops) выделяет 10 ГБ под исходники и результаты на hosted agent.
* Оба варианта не дают готовой среды UE 5.7. Для редактора, SDK, кэша и упаковки нет подтверждённого запаса места. [Автономный установщик Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/offline-installer-of-unreal-engine) требует отдельного доступа организации. Доступ для проекта не подтверждён. Бинарники UE не публикуются.

## Проверка до импорта

Создать полигон по README и скелет по RifleRig.md. В корне выполнить

    python Tools/ImportP1.py --check
    ./Tools/RunP1.ps1 -Action Import -Plan
    ./Tools/RunP1.ps1 -Action Package -Plan

Проверка читает заголовки трёх бинарных FBX и вычисляет имена каталогов по содержимому. При изменении FBX создаётся новый каталог. При наличии ранее импортированного ожидаемого типа скрипт пропускает каталог. Частичные импорты проверять вручную.

После установки UE и MSVC запустить Import без -Plan. Это собирает Editor и вызывает [Python commandlet](https://dev.epicgames.com/documentation/en-us/unreal-engine/scripting-the-unreal-editor-using-python) с [AssetImportTask](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/AssetImportTask?application_version=5.7). Проверить ориентацию, единицы, UCX, материалы, шесть костей, клипы и совпадение с кадрами в RifleRig.md.

После создания /Game/Maps/Range задать её картой запуска. Package без -Plan запустит BuildCookRun для Development Win64 и проверит наличие Fracture.exe в новом каталоге Artifacts/Win64. Проверка запуска и прохождения обязательна отдельно.

## Проба текстур

После генерации A-07 выполнить

    blender -b Artifacts/Relay/Relay.blend -t 2 --python-exit-code 1 --python Tools/BakeDoor.py

В Artifacts/Relay/Door появляются FBX дверцы и три PNG 1024². Base Color в sRGB, Roughness линейная, Normal с отрицательной зелёной осью для DirectX. Metallic 0.22. Назначить вручную при пробном импорте. Остальные детали ретранслятора не запечены.
