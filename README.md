# Frostbound

Зимняя хардкорная техно-сборка: Minecraft **1.21.1**, NeoForge **21.1.268**.
Вечная зима и холод, мобы сильнее с каждым днём, Create / IE / Mekanism / AE2, турели, кланы и PvP.

## Для игроков (TLauncher)

1. В TLauncher установи и один раз запусти версию **NeoForge 1.21.1** (21.1.268).
   Если её нет в списке — скачай установщик с https://neoforged.net, «Install client», затем перезапусти TLauncher.
2. Создай отдельную папку, например `C:\Games\Frostbound`, и в настройках TLauncher укажи её как папку игры.
3. Положи туда `update-frostbound.bat` и запусти его — он скачает все моды и конфиги.
4. Выдели игре **6–8 ГБ** памяти в настройках TLauncher, запускай NeoForge 1.21.1.

Перед каждой игрой (или когда скажут, что вышел патч) — снова запусти `update-frostbound.bat`.

### Шейдеры (по желанию)

В сборке есть **Iris** и шейдерпак **[Complementary Shaders - Reimagined](https://modrinth.com/shader/complementary-reimagined)**
(автор — EminGT, Complementary Development; скачивается с Modrinth без изменений). По умолчанию выключены.
Включить: Настройки → Настройки графики → Наборы шейдеров → `ComplementaryReimagined`. Нужна неплохая видеокарта;
с шейдерами туман метели рисует сам шейдерпак, без них — наш мод. Метель и Ледяная ночь настраиваются у себя:
Моды → Frost Escalation → Настройки.

## Для разработки

```
pack/            packwiz-сборка: mods/*.pw.toml, config/, kubejs/ ...
client/          обновлятор для игроков (update-frostbound.bat + update.ps1)
dist/            manifest.json для обновлятора (генерируется)
tools/           build_manifest.py; локально — jdk21, go, packwiz (не в git)
server/          локальный тестовый сервер (не в git)
```

- Добавить мод: `cd pack && ../tools/bin/packwiz.exe modrinth add <slug>` (или `curseforge add`)
- После любых изменений в `pack/`: `packwiz refresh`, затем `python tools/build_manifest.py`, коммит и push.
- Сервер: `java -jar packwiz-installer-bootstrap.jar -g -s server <url>/pack/pack.toml` в папке сервера.
