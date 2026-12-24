# Импорт P1

Из корня проекта выполнить без UE и без записи в Content:

```powershell
python -m unittest discover -s Tests -p test_import.py
python Tools/ImportP1.py --check
python Tools/ImportP1.py --check --group optimized
```

| Группа | Исходные файлы в Artifacts |
|---|---|
| p1 (по умолчанию) | Range/SM_Range.fbx, Range/SM_Plate.fbx, RifleRig/SK_R01.fbx |
| optimized | Optimized — четыре FBX и шесть PNG из [генератора](Optimized.md) |
| city | City/SM_City_Court.fbx и City/SM_City_Plant.fbx |
| patrol | Patrol/SK_Patrol.fbx |
| hands | Hands/SK_Viewmodel.fbx |
| knives | Knives/SM_Aurora.fbx, SM_Vector.fbx, SM_Ember.fbx |
| all | Все 20 входов в порядке таблицы |

После подготовки UE и сборочного окружения выбрать группу в текущем процессе. Параметр --group действует только в режиме проверки. Без переменной окружения сохранён исходный вызов RunP1.ps1 для p1.

```powershell
$previous = $env:FRACTURE_IMPORT_GROUP
try {
    $env:FRACTURE_IMPORT_GROUP = 'hands'
    python Tools/ImportP1.py --check
    if ($LASTEXITCODE) { throw 'Preflight failed' }
    ./Tools/RunP1.ps1 -Action Import
} finally {
    $env:FRACTURE_IMPORT_GROUP = $previous
}
```

План проверяет доступность файлов, заголовки бинарного FBX или PNG 1536 × 1536. Имена каталогов в /Game/Technical/P1 содержат первые 16 символов SHA-256 файла. Изменение байтов при новом экспорте может создать новый каталог. При совпадении имени и класса существующего объекта импорт пропускается. Другой объект без ожидаемой пары останавливает пакет до начала записи. Замена запрещена. Ошибка внутри импорта не откатывает уже созданные объекты.

Шесть тестов на временных файлах и имитации Asset Registry проверяют группы, режим чтения, повреждённые и отсутствующие файлы, изменение данных, частичный каталог и повторный запуск. Реальные заголовки проверены для p1, optimized и hands. Функциональность в UE остаётся непроверенной. Нужна сверка имён, созданных Interchange, привязка LOD1 к LOD0, настройка PBR, UCX, скелета и клипов. Импортирует отдельные ассеты без автоматической сборки уровня.
