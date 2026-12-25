// Frostbound — цепочка «Механика»: лом и ржавые шестерни из руин → пластины и шестерни → восстановленный механизм.
// У каждой детали два пути: дешёвый из находок и дорогой с нуля — руин конечное число, опоздавшие не застрянут.

ServerEvents.recipes(event => {
  const SCRAP = 'frostescalation:scrap_metal'
  const RUSTY = 'frostescalation:rusty_gear'
  const PLATE = 'frostbound:patched_plate'
  const GEAR = 'frostbound:cleaned_gear'
  const MECHANISM = 'frostbound:restored_mechanism'

  // Латаная пластина вручную: 4 металлолома.
  event.shaped(PLATE, [
    'SS',
    'SS'
  ], {
    S: SCRAP
  }).id('frostbound:mechanics/patched_plate')

  // Латаная пластина под прессом Create над чашей: вдвое меньше лома.
  event.custom({
    type: 'create:compacting',
    ingredients: [{ item: SCRAP }, { item: SCRAP }],
    results: [{ id: PLATE }]
  }).id('frostbound:mechanics/patched_plate_compacting')

  // Латаная пластина без руин: железный слиток и 4 самородка на заклёпки.
  event.shaped(PLATE, [
    ' N ',
    'NIN',
    ' N '
  ], {
    N: '#c:nuggets/iron',
    I: '#c:ingots/iron'
  }).id('frostbound:mechanics/patched_plate_from_iron')

  // Очищенная шестерня вручную: песок сдирает ржавчину, но из двух шестерён выходит одна.
  event.shapeless(GEAR, [
    RUSTY,
    RUSTY,
    '#minecraft:smelts_to_glass'
  ]).id('frostbound:mechanics/cleaned_gear')

  // Очищенная шестерня: промывка вентилятором Create, без потерь.
  event.custom({
    type: 'create:splashing',
    ingredients: [{ item: RUSTY }],
    results: [{ id: GEAR }]
  }).id('frostbound:mechanics/cleaned_gear_splashing')

  // Очищенная шестерня: наждачная бумага Create, без машин и без потерь.
  event.custom({
    type: 'create:sandpaper_polishing',
    ingredients: [{ item: RUSTY }],
    results: [{ id: GEAR }]
  }).id('frostbound:mechanics/cleaned_gear_sandpaper')

  // Очищенная шестерня без руин: 4 железа вокруг андезитового сплава → 2.
  event.shaped(Item.of(GEAR, 2), [
    ' I ',
    'IAI',
    ' I '
  ], {
    I: '#c:ingots/iron',
    A: 'create:andesite_alloy'
  }).id('frostbound:mechanics/cleaned_gear_from_iron')

  // Восстановленный механизм: 2 шестерни и 2 пластины на валу Create. Главная деталь цепочки.
  event.shaped(MECHANISM, [
    ' G ',
    'PSP',
    ' G '
  ], {
    G: GEAR,
    P: PLATE,
    S: 'create:shaft'
  }).id('frostbound:mechanics/restored_mechanism')

  // Механизм точности Create из восстановленного: 2 прохода вместо 5 и без брака. Обычная сборка тоже работает.
  event.custom({
    type: 'create:sequenced_assembly',
    ingredient: { item: MECHANISM },
    loops: 2,
    results: [{ id: 'create:precision_mechanism' }],
    sequence: [
      {
        type: 'create:deploying',
        ingredients: [{ item: 'create:incomplete_precision_mechanism' }, { tag: 'c:plates/gold' }],
        results: [{ id: 'create:incomplete_precision_mechanism' }]
      },
      {
        type: 'create:deploying',
        ingredients: [{ item: 'create:incomplete_precision_mechanism' }, { tag: 'c:nuggets/iron' }],
        results: [{ id: 'create:incomplete_precision_mechanism' }]
      }
    ],
    transitional_item: { id: 'create:incomplete_precision_mechanism' }
  }).id('frostbound:mechanics/precision_mechanism')

  // Железный рюкзак: углы усилены латаными пластинами.
  event.remove({ id: 'sophisticatedbackpacks:iron_backpack' })
  event.custom({
    type: 'sophisticatedbackpacks:backpack_upgrade',
    category: 'misc',
    pattern: [
      'PIP',
      'IBI',
      'PIP'
    ],
    key: {
      P: { item: PLATE },
      I: { tag: 'c:ingots/iron' },
      B: { item: 'sophisticatedbackpacks:backpack' }
    },
    result: { id: 'sophisticatedbackpacks:iron_backpack', count: 1 }
  }).id('frostbound:mechanics/iron_backpack')

  // Железный рюкзак из медного: по пластине с боков.
  event.remove({ id: 'sophisticatedbackpacks:iron_backpack_from_copper' })
  event.custom({
    type: 'sophisticatedbackpacks:backpack_upgrade',
    category: 'misc',
    pattern: [
      ' I ',
      'PBP',
      ' I '
    ],
    key: {
      P: { item: PLATE },
      I: { tag: 'c:ingots/iron' },
      B: { item: 'sophisticatedbackpacks:copper_backpack' }
    },
    result: { id: 'sophisticatedbackpacks:iron_backpack', count: 1 }
  }).id('frostbound:mechanics/iron_backpack_from_copper')

  // Золотой рюкзак: восстановленный механизм вместо одного слитка — застёжка-замок.
  event.remove({ id: 'sophisticatedbackpacks:gold_backpack' })
  event.custom({
    type: 'sophisticatedbackpacks:backpack_upgrade',
    category: 'misc',
    pattern: [
      'GMG',
      'GBG',
      'GGG'
    ],
    key: {
      G: { tag: 'c:ingots/gold' },
      M: { item: MECHANISM },
      B: { item: 'sophisticatedbackpacks:iron_backpack' }
    },
    result: { id: 'sophisticatedbackpacks:gold_backpack', count: 1 }
  }).id('frostbound:mechanics/gold_backpack')

  // Основа улучшений рюкзака: латаная пластина сверху вместо железа.
  event.remove({ id: 'sophisticatedbackpacks:upgrade_base' })
  event.shaped('sophisticatedbackpacks:upgrade_base', [
    'SPS',
    'ILI',
    'SIS'
  ], {
    S: '#c:strings',
    P: PLATE,
    I: '#c:ingots/iron',
    L: '#c:leathers'
  }).id('frostbound:mechanics/upgrade_base')

  // Стойкие шипы (Artifacts): раньше только из сундуков. С ними не отбрасывает — пригодится в осаду.
  event.shaped('artifacts:steadfast_spikes', [
    'PLP',
    'G G'
  ], {
    P: PLATE,
    L: '#c:leathers',
    G: GEAR
  }).id('frostbound:mechanics/steadfast_spikes')
})
