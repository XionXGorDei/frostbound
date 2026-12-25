// Frostbound — цепочка «Тепло»: шерсть → войлок → тёплая подкладка → швейный стол, рюкзак, вагонетка.
// Начинается в первый же день, без машин. Подкладку ещё можно вшить в броню на швейном столе
// (тепло задаёт data/frostbound/cold_sweat/item/insulator/lining.json).

ServerEvents.recipes(event => {
  const FELT = 'frostbound:felt'
  const LINING = 'frostbound:lining'

  // Войлок вручную: 4 шерсти → 3. Первая деталь в сборке, нужна сразу.
  event.shaped(Item.of(FELT, 3), [
    'WW',
    'WW'
  ], {
    W: '#minecraft:wool'
  }).id('frostbound:warmth/felt')

  // Войлок под прессом Create: шерсть → войлок один к одному, без потерь.
  event.custom({
    type: 'create:pressing',
    ingredients: [{ tag: 'minecraft:wool' }],
    results: [{ id: FELT }]
  }).id('frostbound:warmth/felt_pressing')

  // Тёплая подкладка: войлок, прошитый к коже. Идёт в рюкзак и вагонетку; вшитая в броню, греет как козий мех.
  event.shaped(LINING, [
    'FSF',
    ' L '
  ], {
    F: FELT,
    S: '#c:strings',
    L: '#c:leathers'
  }).id('frostbound:warmth/lining')

  // Пеммикан: сытная еда в дорогу. Ест быстро — на морозе некогда жевать.
  event.shapeless(Item.of('frostbound:pemmican', 2), [
    '#c:foods/cooked_meat',
    '#c:foods/cooked_meat',
    'minecraft:sweet_berries'
  ]).id('frostbound:warmth/pemmican')

  // Швейный стол: войлок вместо сырой шерсти.
  event.remove({ id: 'cold_sweat:sewing_table' })
  event.shaped('cold_sweat:sewing_table', [
    'FF',
    'PP',
    'PP'
  ], {
    F: FELT,
    P: '#minecraft:planks'
  }).id('frostbound:warmth/sewing_table')

  // Холодильник Cold Sweat: войлок в стенках держит холод внутри.
  event.remove({ id: 'cold_sweat:icebox' })
  event.shaped('cold_sweat:icebox', [
    'CCC',
    'F F',
    'PPP'
  ], {
    C: '#c:cobblestones/normal',
    F: FELT,
    P: '#minecraft:planks'
  }).id('frostbound:warmth/icebox')

  // Теплоизоляция для вагонетки: войлок по бортам, подкладка на дно. Рецепт из козьего меха остался как был.
  event.remove({ id: 'cold_sweat:minecart_insulation' })
  event.shaped('cold_sweat:minecart_insulation', [
    'F F',
    'LNL'
  ], {
    F: FELT,
    L: '#c:leathers',
    N: LINING
  }).id('frostbound:warmth/minecart_insulation')

  // Вагонетка с теплоизоляцией сразу: то же самое вокруг обычной вагонетки.
  event.remove({ id: 'cold_sweat:insul_minecart_raw' })
  event.shaped('cold_sweat:insulated_minecart', [
    'FMF',
    'LNL'
  ], {
    F: FELT,
    M: 'minecraft:minecart',
    L: '#c:leathers',
    N: LINING
  }).id('frostbound:warmth/insulated_minecart')

  // Рюкзак, первая ступень: тёплая подкладка внутри. Дальше рюкзак растёт вместе с цепочками.
  event.remove({ id: 'sophisticatedbackpacks:backpack' })
  event.custom({
    type: 'sophisticatedbackpacks:basic_backpack',
    category: 'misc',
    pattern: [
      'SNS',
      'SCS',
      'LLL'
    ],
    key: {
      S: { tag: 'c:strings' },
      N: { item: LINING },
      C: { tag: 'c:chests/wooden' },
      L: { tag: 'c:leathers' }
    },
    result: { id: 'sophisticatedbackpacks:backpack', count: 1 }
  }).id('frostbound:warmth/backpack')
})
