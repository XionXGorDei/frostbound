// Frostbound — цепочка «Мороз»: Ледяной осколок → морозная пыль → морозная сталь и ледяная линза.
// Осколки падают с элитных мобов, так что эта цепочка держится на бою, а не на шахте.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'
  const DUST = 'frostbound:frost_dust'
  const STEEL = 'frostbound:frost_steel'
  const LENS = 'frostbound:ice_lens'

  // Морозная пыль вручную: осколок → 2.
  event.shapeless(Item.of(DUST, 2), [
    SHARD
  ]).id('frostbound:frost/frost_dust')

  // Морозная пыль в жёрнове Create: осколок → 3.
  event.custom({
    type: 'create:milling',
    ingredients: [{ item: SHARD }],
    processing_time: 150,
    results: [{ id: DUST, count: 3 }]
  }).id('frostbound:frost/frost_dust_milling')

  // Морозная сталь в Плавильной печи IE: слиток стали и пыль → 1.
  event.custom({
    type: 'immersiveengineering:alloy',
    input0: { tag: 'c:ingots/steel' },
    input1: { item: DUST },
    result: { id: STEEL, count: 1 },
    time: 200
  }).id('frostbound:frost/frost_steel_alloy')

  // Морозная сталь в механическом смешивателе Create над горелкой: пыли уходит вдвое меньше.
  event.custom({
    type: 'create:mixing',
    heat_requirement: 'heated',
    ingredients: [
      { tag: 'c:ingots/steel' },
      { tag: 'c:ingots/steel' },
      { item: DUST }
    ],
    results: [{ id: STEEL, count: 2 }]
  }).id('frostbound:frost/frost_steel_mixing')

  // Ледяная линза: морозная пыль на стекле, аметист в центре.
  event.shaped(LENS, [
    ' D ',
    'GAG',
    ' D '
  ], {
    D: DUST,
    G: '#c:glass_blocks/cheap',
    A: '#c:gems/amethyst'
  }).id('frostbound:frost/ice_lens')

  // Алмазный рюкзак: морозная сталь по углам вместо 4 алмазов. Последняя ступень общей лестницы рюкзаков.
  event.remove({ id: 'sophisticatedbackpacks:diamond_backpack' })
  event.custom({
    type: 'sophisticatedbackpacks:backpack_upgrade',
    category: 'misc',
    pattern: [
      'FDF',
      'DBD',
      'FDF'
    ],
    key: {
      F: { item: STEEL },
      D: { tag: 'c:gems/diamond' },
      B: { item: 'sophisticatedbackpacks:gold_backpack' }
    },
    result: { id: 'sophisticatedbackpacks:diamond_backpack', count: 1 }
  }).id('frostbound:frost/diamond_backpack')

  // Термолит (Cold Sweat): ледяная линза вместо чешуи хамелеона — в снегах его не найти. Старый рецепт остался.
  event.shaped('cold_sweat:thermolith', [
    'LT ',
    'CT ',
    'CTT'
  ], {
    L: LENS,
    C: '#c:ingots/copper',
    T: '#minecraft:terracotta'
  }).id('frostbound:frost/thermolith')

  // Очки ночного видения (Artifacts): раньше только из сундуков. Две линзы и плата на ремне.
  event.shaped('artifacts:night_vision_goggles', [
    'LSL',
    'NBN'
  ], {
    L: '#c:leathers',
    S: '#c:strings',
    N: LENS,
    B: 'frostbound:restored_board'
  }).id('frostbound:frost/night_vision_goggles')

  // Землеройные когти (Artifacts): раньше только из сундуков. Лезвия из морозной стали.
  event.shaped('artifacts:digging_claws', [
    'FFF',
    'LSL'
  ], {
    F: STEEL,
    L: '#c:leathers',
    S: '#c:strings'
  }).id('frostbound:frost/digging_claws')
})
