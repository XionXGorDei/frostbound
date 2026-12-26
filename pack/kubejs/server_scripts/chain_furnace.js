// Frostbound — печь поселения (Frost Escalation): мультиблок 3×3, пять в высоту, вокруг сердца с термоэлементом.
// Схема: 7 огнеупорной кладки, 16 котловой обшивки, 3 колосника, 2 дымохода и сердце (docs/settlement-furnace.md).
// Термоэлемент не крафтится — только из котельных в руинах, так первая печь начинается с экспедиции.

ServerEvents.recipes(event => {
  const ELEMENT = 'frostescalation:thermal_element'
  const BRICK = 'frostescalation:firebrick'
  const PLATE = 'frostbound:patched_plate'
  const COIL = 'frostbound:heating_coil'

  // Сердце печи: термоэлемент в медном корпусе над топкой, спираль сверху.
  event.shaped('frostescalation:furnace_heart', [
    'CHC',
    'PTP',
    'CFC'
  ], {
    C: '#c:ingots/copper',
    H: COIL,
    P: PLATE,
    T: ELEMENT,
    F: 'minecraft:furnace'
  }).id('frostbound:furnace/heart')

  // Огнеупорная кладка: огнеупорный кирпич вперемешку с обычным.
  event.shaped(Item.of('frostescalation:furnace_firebrick', 2), [
    'FB',
    'BF'
  ], {
    F: BRICK,
    B: 'minecraft:brick'
  }).id('frostbound:furnace/firebrick_masonry')

  // Котловая обшивка: латаные пластины на медной раме.
  event.shaped(Item.of('frostescalation:furnace_casing', 8), [
    'PCP',
    'C C',
    'PCP'
  ], {
    P: PLATE,
    C: '#c:ingots/copper'
  }).id('frostbound:furnace/casing')

  // Колосник: решётки на железных поперечинах.
  event.shaped(Item.of('frostescalation:furnace_grate', 2), [
    'RIR',
    'R R',
    'RIR'
  ], {
    R: 'minecraft:iron_bars',
    I: '#c:ingots/iron'
  }).id('frostbound:furnace/grate')

  // Дымоход: железная труба; лишние блоки ведут дым сквозь крышу.
  event.shaped(Item.of('frostescalation:furnace_flue', 4), [
    'I I',
    'I I',
    'I I'
  ], {
    I: '#c:ingots/iron'
  }).id('frostbound:furnace/flue')
})
