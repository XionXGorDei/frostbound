# Идеи обороны и мультиблоков: модели, картинки, расписанные механики

Доска идей: https://claude.ai/artifact/Mqdn9TYpPmfRCfwcwzwM8x — отметки «беру / потом / не надо» пользователь ставит там
(база страницы: коллекция `picks`, документ = id идеи; заметка — `notes/main`).

Это **концепт, а не игра**: картинки — рендер наших моделей программой `tools/model_render.py`, в игре модели ещё не
стояли. Снеготопку, метеостанцию, радиовышку и пульт базы делает сессия «Механики» (её ветка), здесь их нет.

## Инструменты

| Файл | Что делает |
|---|---|
| `tools/defense_models.py` | Модели блоков (ванильный JSON: элементы с поворотами, только −45/−22,5/0/22,5/45°, в пределах −16…32) и текстуры 16×16 для всех идей обороны и скважины. Пишет `assets/frostescalation/models/block/defense/*.json`, `textures/block/defense/*.png` и `_pivots.json` в `build/defense_assets` (не в мод). |
| `tools/defense_guardian.py` | Механический страж: геометрия (17 костей, 144 куба) и текстура 256×256 со свечением. Соглашения — как `tools/mobs/mobkit.py` на ветке Нижней Стужи. Его анимации — черновик; рабочие сделаны в Blockbench (ниже). |
| `tools/blockbench/guardian/` | Страж, собранный в Blockbench: проект `frost_guardian.bbmodel` (редактировать дальше — его) и экспорт плагина GeckoLib: `guardian.geo.json`, `guardian.animation.json` (idle, walk, attack, repair, hurt, death — ключи сделаны в аниматоре Blockbench), `guardian.png`, `guardian_glowmask.png`. |
| `tools/defense_preview.py` | Картинки для доски: `hero_*` (вещь крупно на куске стены), `scene_*` (ночь, стена базы, мобы Ледяной ночи), `spin_*` (вращение, анимированный WebP). |
| `tools/render_fx.py` | Эффекты и реквизит для картинок: небо, туман, затенение углов (SSAO), свечение, объёмный луч, частицы (снег, пар, искры, вспышка), ванильные мобы Ледяной ночи коробками. |
| `tools/model_render.py` | Расширен: перспективная камера (`fov=`, `distance=`), тени от дальнего света (`set_sun`), готовые квадраты (`add_quads`), буферы кадра для эффектов (`post=`). Старые вызовы печей рисуют то же, что раньше (проверено попиксельно). |

```
python tools/defense_models.py [out_dir] [--preview sheet.png]
python tools/defense_guardian.py [out_dir]
python tools/defense_preview.py out_dir [hero_nailgun scene_nailgun spin_nailgun ...]
```

Текстурам Create и IE для сцен нужен `server/mods` основного checkout; рисуется минуту на картинку, вращение — полторы.

## Как брать модели при реализации

- Каждая подвижная часть — своя модель вокруг оси из `_pivots.json`: голова турели (рыскание), ствол или носик
  (тангаж, ось — у его модели, рыскание — у родителя), стрелка компаса поста, лампа прожектора, лук баллисты, болт.
  Рендер блока (BlockEntityRenderer) крутит их так же, как `defense_preview.pivot_matrix`.
- Светящееся — отдельные модели на полной яркости: `searchlight_lens`, `heat_pylon_glow`, `trap_brazier_glow`
  (как `*_glow` у печей). В JSON можно вместо этого дать элементу `neoforge_data.block_light`.
- Текстуры — небольшие атласы 16×16 с областями (`UV` в скрипте), 1 тексель = 1 пиксель модели.
- Стены: `wall_palisade(_top)`, `wall_rubble`, `wall_concrete`, `wall_frost_plate`, трещины `crack_1..3` (слой поверх
  блока), предмет `repair_hammer`. Баллиста и буровая — модели на 3×3 вокруг центрального блока.
- Страж собран в Blockbench (GeckoLib Animated Model, modid `frostescalation`, geometry.guardian): геометрию дал
  `defense_guardian.py` (импорт geo в проект), анимации сделаны в аниматоре Blockbench, экспорт — плагином GeckoLib.
  Валидатор GeckoLib — без замечаний; проверка наложений граней (`find_coplanar_faces.mjs --poses` из навыка
  Blockbench) — ноль и в покое, и во всех позах. В игре ещё не проверен. Ключи анимаций — прибавки к позе покоя.
  Восьмигранник из четырёх кубов даёт наложение торцов: кубы кончаются на 0,05 px друг от друга.

## Машины мёрзнут (расписано, не делаем)

Температура машины раз в 5 с: комната печи/батареи (`FurnaceRooms.celsiusAt`) → иначе улица
(`OutsideTemperature.at`, с Cold Sweat — `WorldHelper.getRoughTemperatureAt`) + метель/Ледяная ночь → поправки
(теплотруба вплотную +20 °C за 100 ед. тепла/с, кожух +10, горячий источник в 3 блоках +15, соседняя «сама греется»
+10). Инерция 30–60 с, гистерезис 3 °C.

| Температура | Состояние | Обработка | Нагрузка Create |
|---|---|---|---|
| выше −5 °C | норма | 100 % | ×1 |
| −5…−20 °C | густая смазка | 75 % | ×1,25 |
| −20…−35 °C | мёрзнет | 50 % | ×1,5 |
| ниже −35 °C | замёрзла | стоп | ×2 |

Точки в коде (проверены javap по jar-ам сборки):
- Create 6.0.10: `KineticBlockEntity.calculateStressApplied()` (+ `KineticNetwork.updateStressFor` при смене
  множителя), `MillstoneBlockEntity.getProcessingSpeed()`, `PressingBehaviour.getRunningTickSpeed()`,
  `DeployerBlockEntity.getTimerSpeed()`, `CrushingWheelControllerBlockEntity.crushingspeed`, `getSpeed()` только внутри
  `SawBlockEntity.tick()` и `MechanicalMixerBlockEntity.tick()`, `BlockBreakingKineticBlockEntity.getBreakSpeed()`,
  `BeltBlockEntity.getBeltMovementSpeed()`. Глобально `getSpeed()` не трогать: его читает `RotationPropagator`.
- IE 12.4.2: `MultiblockProcess.doProcessTick(ctx, level)` — одна точка для всех мультиблоков с процессами;
  `ExcavatorLogic.tickServer`, `DieselGeneratorLogic.tickServer`.
- Mekanism 10.7.20: `TileEntityProgressMachine.getTicksRequired()`, `TileEntityFactory.getTicksRequired()`,
  `TileEntityDigitalMiner.getDelay()`.
- Не мёрзнут (теги `frostescalation:self_heated`, `frostescalation:cold_proof`): блейз-нагреватель и бассейн над ним,
  паровой двигатель и котёл Create; коксовая и доменная печи IE; нагреватели, плавильня и бойлер Mekanism; все наши
  печи и криоконденсатор. Термоэлектрогенератор IE мороз радует.

Видно: иней слоем поверх машины (3 стадии), частицы, строка Jade (снежинка и процент), очки Create показывают рост SU.
Конфиг `frostescalation-machines-server.toml`, проверка `/frost machines info`. Открытые вопросы — на доске.

## Геотермальная скважина (расписано, не делаем)

Источник теплосети без топлива. Буровая (помост 3×3, мачта в 6 ярусов, кронблок, лебёдка) бурит виртуальный ствол:
блок за 5 с в камне, за 8 с в глубинном сланце, расход — обсадные трубы (одна на 4 блока) и коронки (~40 блоков),
охлаждение водой 100 мБ/с (зимой нужна снеготопка). События по глубине: водоносный слой, газовый карман (выброс пара,
мобы на шум), плывун, лавовая жила. После бурения — устье с арматурой и теплообменником: 15 000 ед/с у y 0,
30 000 у y −30, 45 000 у y −55 (×0,7…1,3 по месту), разгон 10 минут, насос 1 000 FE/т. Код:
`GeothermalWellBlockEntity extends HeatSourceBlockEntity`, фазы DRILLING / RUNNING, конфиг
`frostescalation-geothermal-server.toml`, проверка `/frost well depth <n>`.
