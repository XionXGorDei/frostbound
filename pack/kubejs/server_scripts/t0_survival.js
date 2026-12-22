// Frostbound — ступень 0: выживание в холоде (Cold Sweat).
// Очаг и тёплые вещи доступны в первый же день, но не даром.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'

  // Очаг (Hearth): в оригинале нужны незерские кирпичи и песок душ — до Незера в вечной зиме
  // ещё дожить надо. Собираем из верхнего мира: железо, печь, костёр и кирпичи.
  event.remove({ id: 'cold_sweat:hearth' })
  event.shaped('cold_sweat:hearth', [
    ' S ',
    'BCB',
    'IFI'
  ], {
    S: 'cold_sweat:smokestack',
    B: 'minecraft:bricks',
    C: 'minecraft:campfire',
    I: '#c:ingots/iron',
    F: 'minecraft:furnace'
  }).id('frostbound:survival/hearth')

  // Бойлер — дешёвый обогреватель; добавляем печь и медь, чтобы не стоил одних булыжников.
  event.remove({ id: 'cold_sweat:boiler' })
  event.shaped('cold_sweat:boiler', [
    'CCC',
    'KFK',
    'DDD'
  ], {
    C: '#c:cobblestones/normal',
    K: '#c:ingots/copper',
    F: 'minecraft:furnace',
    D: '#cold_sweat:boiler_craftable_deepslate'
  }).id('frostbound:survival/boiler')

  // Снегоступы (Artifacts) — обычно только из сундуков; здесь их можно сшить с Ледяным осколком.
  event.shaped('artifacts:snowshoes', [
    'RDR',
    'LTL'
  ], {
    R: '#c:rods/wooden',
    D: SHARD,
    L: '#c:leathers',
    T: '#c:strings'
  }).id('frostbound:survival/snowshoes')
})
