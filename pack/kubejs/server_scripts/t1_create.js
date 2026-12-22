// Frostbound — ступень 1: Create (андезит → латунь) — база всей сборки.
// Базовые рецепты Create не трогаем; детали Create (шестерни, корпуса, латунь, точные механизмы)
// становятся «ключами» к IE, AE2 и Mekanism в следующих файлах. Здесь — только зимние рецепты.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'
  const CORE = 'frostescalation:frost_core'

  // Дробилка: Ледяное ядро → 4–6 осколков. Обратно ядро не собрать — ядра только за осады.
  event.custom({
    type: 'create:crushing',
    ingredients: [{ item: CORE }],
    processing_time: 250,
    results: [
      { id: SHARD, count: 4 },
      { id: SHARD, count: 2, chance: 0.5 }
    ]
  }).id('frostbound:create/crushing_frost_core')

  // Миксер: 4 плотного льда + осколок → 4 синего льда (ледяные дороги для лодок).
  event.custom({
    type: 'create:mixing',
    ingredients: [
      { item: 'minecraft:packed_ice' },
      { item: 'minecraft:packed_ice' },
      { item: 'minecraft:packed_ice' },
      { item: 'minecraft:packed_ice' },
      { item: SHARD }
    ],
    results: [{ id: 'minecraft:blue_ice', count: 4 }]
  }).id('frostbound:create/mixing_blue_ice')
})
