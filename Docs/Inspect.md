# LOST SIGNAL · осмотр оружия

Рендеры Blender 4.5.6 Cycles. Нажми на ссылку под анимацией для проверки позы крупным планом. В каждом осмотре кисть поворачивает клинок под движущимся источником света и возвращается в исходное положение. Большой палец теперь согнут и лежит поверх обхвата. Манжета следует за запястьем.

## Aurora · дуга с импульсом подсветки
![Aurora](Aurora.webp)

[Начало](Aurora1.jpeg) · [Хват крупно](Aurora37.jpeg) · [Обратная сторона](AuroraReverse.jpeg)

## Vector · угловатое остриё и холодный блик
![Vector](Vector.webp)

[Начало](Vector1.jpeg) · [Поворот](Vector37.jpeg) · [Обратная сторона](VectorReverse.jpeg)

## Ember · медная кромка и кольцо
![Ember](Ember.webp)

[Начало](Ember1.jpeg) · [Поворот](Ember37.jpeg) · [Обратная сторона](EmberReverse.jpeg)

## R-01 · прицеливание, осмотр и перезарядка
![R-01](Viewmodel.webp)

[Исходная поза](FPS1.jpeg) · [Прицел](FPS22.jpeg) · [Осмотр](FPS65.jpeg) · [Магазин](FPS130.jpeg) · [Внешний вид](FPSReverse.jpeg) · [Детали](RifleDetail.md)

У винтовки и рук 43 кости, включая 30 фаланг. В сцене осмотра ножа используется отдельный хват. Вид снаружи показывает границу рукава модели первого лица. Перчатка ещё требует доработки складок и переходов между пальцами. При перезарядке магазин частично уходит за нижнюю границу кадра. Блики и свечение настроены для Blender. FBX ножей содержит статические клинки, позы и свет воспроизводятся в сценах Blender.

## Проверка

На каждом из 73 кадров каждого ножа проверены привязка к кисти и положение острия в кадре. На всех четырёх сценах проверены смещение в запястье и возврат кисти в исходную точку. Эти тесты не измеряют глубину контакта каждого пальца с рукоятью.

[Аудит сеток и коллизий](MeshAudit.md) · [Облегчённые версии](SkeletalLOD.md) · [Персонаж](PatrolBody.md) · [Шлем и ретранслятор](Optimized.md) · [Окружение](City.md) · [Импорт](Import.md)

## Воспроизведение

Из корня после генерации [детальной винтовки](RifleDetail.md). Для упаковки WebP нужен Python с Pillow. Превью используют каждый третий кадр при 10 кадрах в секунду.

~~~powershell
blender -b Artifacts/Rifle/R01Detail.blend --python-exit-code 1 -P Tools/FPSHands.py
foreach ($i in 0..2) {
    blender -b Artifacts/Hands/Viewmodel.blend --python-exit-code 1 -P Tools/Knives.py -- $i
    $name = @('Aurora','Vector','Ember')[$i]
    blender -b "Artifacts/Knives/$name.blend" --python-exit-code 1 -P Tools/GripReverse.py
    blender -b "Artifacts/Knives/$name.blend" --python-exit-code 1 -P Tools/InspectMotion.py
}
blender -b Artifacts/Hands/Viewmodel.blend --python-exit-code 1 -P Tools/InspectMotion.py
python Tools/PackMotion.py
~~~
