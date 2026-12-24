# H1R0 FRACTURE · LOST SIGNAL
[![Native C++ checks](https://github.com/h1r0i0/h1r0-fracture/actions/workflows/native.yml/badge.svg)](https://github.com/h1r0i0/h1r0-fracture/actions/workflows/native.yml)

[**Осмотр трёх ножей и R-01 · анимации и проверка хвата**](Docs/Inspect.md)

![Aurora](Docs/Aurora.webp)

## Художественная проверка

| [Ретранслятор A-07](Docs/Relay.md) | [Шлем M4 на манекене](Docs/Helmet.md) |
|---|---|
| ![A-07](Docs/Relay.jpeg) | ![M4](Docs/Helmet.jpeg) |

Рендеры Blender Cycles. [Четыре позы оружия после импорта FBX](Docs/RifleRig.md) · [Сценарий и цели](Docs/LOST_SIGNAL.md) · [Автоматизация и ограничения UE](Docs/Pipeline.md).

## Технический полигон
Одиночный сюжетный FPS для Windows x64. В работе P0. Игрового EXE пока нет.

![Технический полигон с двумя мишенями и четырьмя укрытиями](Docs/Range.jpg)

*Рендер Blender Cycles. Тестовая геометрия для проверки видимости. Игровой кадр UE5 пока недоступен.*

### Что можно оценить
- [Сюжет и маршрут через четыре зоны](Docs/GDD.md) · [Художественное направление](Docs/ART_DIRECTION.md)
- [Результаты проверок](Reports/TEST_RESULTS.md) · [Ограничения](Docs/BLOCKERS.md)
- [Логика винтовки](Source/Fracture/Weapons/WeaponState.h) · [Автотесты](Tests/WeaponState.cpp) · [Генератор полигона](Tools/Range.py)

### Локальная проверка
Для работы с ассетами нужен Blender 4.5.6. Подставь путь к своему blender.exe, если переносимая версия не распакована в .local.
Из корня в PowerShell запусти `./Tools/Check.ps1`. Код 1 означает недостающие зависимости. Параметры -UE и -VS принимают корни установок.
Для проверки обмена моделями запусти `& ./.local/blender-4.5.6-windows-x64/blender.exe -b -t 2 --factory-startup --python-exit-code 1 --python Tools/AssetSmoke.py`.
[Состояние](Docs/PROJECT_STATE.md) · [Этапы](Docs/ROADMAP.md) · [Приёмка](Docs/ACCEPTANCE.md)

## Полигон P1
Для воспроизведения замени Tools/AssetSmoke.py в команде выше на Tools/Range.py. В Artifacts/Range создаются Range.blend и два FBX. Повторная генерация перезаписывает эти результаты. Редактируй исходник Tools/Range.py.
Импортировать SM_Range и SM_Plate раздельно с UCX без автогенерации коллизий. Начало координат на полу. В Blender направление стрельбы +Y, позиции мишеней в метрах (-3,5,0) и (0,25,0). При импорте проверить ориентацию осей, габариты площадки 1400 × 3200 см, 9 и 2 выпуклых объёма соответственно. Повторить трассировки из отчёта в UE.
Автономные проверки C++ выполняются командой clang++ -std=c++20 -Wall -Wextra -Werror -fsyntax-only Tests/WeaponState.cpp Tests/FirstPerson.cpp. На этой машине вместо clang++ использовать & ./.local/cc/package/zig.exe clang.

## R-01 · проверка движения деталей
![R-01, технический рендер Blender](Docs/Rifle.jpg)

Черновой макет для проверки осмотра и хода магазина. Руки, скелет, финальные поверхности и анимации UE ещё не готовы.
Запусти команду Blender из раздела локальной проверки с Tools/Rifle.py вместо Tools/AssetSmoke.py. В Artifacts/Rifle появятся R01.blend и R01.fbx. Открой .blend и запусти воспроизведение с первого кадра. Осмотр занимает кадры 1–60, движение магазина 66–126, маркер фиксации установлен на 116. Генерация перезаписывает эти файлы и Docs/Rifle.jpg.

## Проверка патрульного
После генерации полигона запусти Blender в фоне с Tools/PatrolSight.py вместо Tools/AssetSmoke.py. Скрипт создаст Artifacts/Range/Sight.cpp по трассировкам от глаз и ствола до движущейся точки. Проверить все сценарии из PowerShell можно командой
```powershell
clang++ -std=c++20 -Wall -Wextra -Werror -fsyntax-only Tests/Encounter.cpp Tests/HumanPatrol.cpp Tests/WeaponState.cpp Tests/FirstPerson.cpp Artifacts/Range/Sight.cpp
```
