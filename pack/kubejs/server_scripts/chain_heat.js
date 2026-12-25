// Frostbound — цепочка «Жар»: огнеупорная глина → огнеупорный кирпич → нагревательная спираль → печи и нагреватели.
// Кирпич и провод можно принести из руин, а можно сделать самому.

ServerEvents.recipes(event => {
  const BRICK = 'frostescalation:firebrick'
  const COIL = 'frostbound:heating_coil'

  // Огнеупорная глина: глина, песок и уголь.
  event.shapeless(Item.of('frostbound:fireclay', 2), [
    'minecraft:clay_ball',
    'minecraft:clay_ball',
    '#minecraft:smelts_to_glass',
    '#minecraft:coals'
  ]).id('frostbound:heat/fireclay')

  // Обжиг в печи: огнеупорный кирпич — такой же, как в руинах старого мира.
  event.custom({
    type: 'minecraft:smelting',
    category: 'misc',
    ingredient: { item: 'frostbound:fireclay' },
    result: { id: BRICK, count: 1 },
    experience: 0.3,
    cookingtime: 200
  }).id('frostbound:heat/firebrick_smelting')

  // Нагревательная спираль: медный провод (из руин, IE или Create) на огнеупорном сердечнике.
  event.shaped(COIL, [
    'WWI',
    'WBW',
    'IWW'
  ], {
    W: '#frostbound:copper_wires',
    B: BRICK,
    I: '#c:nuggets/iron'
  }).id('frostbound:heat/heating_coil')

  // Кухонная плита Farmer's Delight: огнеупорная топка вместо обычных кирпичей.
  event.remove({ id: 'farmersdelight:stove' })
  event.shaped('farmersdelight:stove', [
    'III',
    'B B',
    'BCB'
  ], {
    I: '#c:ingots/iron',
    B: BRICK,
    C: 'minecraft:campfire'
  }).id('frostbound:heat/stove')

  // Кирпич доменной печи IE без Незера: огнеупорный кирпич и ведро лавы. Незерский рецепт тоже работает.
  event.shaped(Item.of('immersiveengineering:blastbrick', 3), [
    'FBF',
    'BLB',
    'FBF'
  ], {
    F: BRICK,
    B: 'minecraft:bricks',
    L: 'minecraft:lava_bucket'
  }).id('frostbound:heat/blastbrick')

  // Внешний нагреватель IE: спираль вместо верхнего мотка провода.
  event.remove({ id: 'immersiveengineering:crafting/furnace_heater' })
  event.shaped('immersiveengineering:furnace_heater', [
    'PCP',
    'WSW',
    'PRP'
  ], {
    P: '#c:plates/copper',
    C: COIL,
    W: 'immersiveengineering:wirecoil_copper',
    S: '#c:sheetmetals/iron',
    R: '#c:dusts/redstone'
  }).id('frostbound:heat/furnace_heater')

  // Теплогенератор Mekanism: спираль над топкой.
  event.remove({ id: 'mekanismgenerators:generator/heat' })
  event.shaped('mekanismgenerators:heat_generator', [
    'IHI',
    'WOW',
    'CFC'
  ], {
    I: '#c:ingots/iron',
    H: COIL,
    W: '#minecraft:planks',
    O: '#c:ingots/osmium',
    C: '#c:ingots/copper',
    F: 'minecraft:furnace'
  }).id('frostbound:heat/heat_generator')

  // Твердотопливный нагреватель Mekanism: спираль в основании.
  event.remove({ id: 'mekanism:fuelwood_heater' })
  event.shaped('mekanism:fuelwood_heater', [
    'SCS',
    'FXF',
    'SHS'
  ], {
    S: '#c:ingots/steel',
    C: '#c:circuits/basic',
    F: 'minecraft:furnace',
    X: 'mekanism:steel_casing',
    H: COIL
  }).id('frostbound:heat/fuelwood_heater')

  // Устойчивый нагреватель Mekanism: две спирали вместо редстоуна по бокам.
  event.remove({ id: 'mekanism:resistive_heater' })
  event.custom({
    type: 'mekanism:mek_data',
    category: 'misc',
    pattern: [
      'IRI',
      'HXH',
      'IEI'
    ],
    key: {
      I: { tag: 'c:ingots/tin' },
      R: { tag: 'c:dusts/redstone' },
      H: { item: COIL },
      X: { item: 'mekanism:steel_casing' },
      E: { item: 'mekanism:energy_tablet' }
    },
    result: { id: 'mekanism:resistive_heater', count: 1 }
  }).id('frostbound:heat/resistive_heater')

  // Нагреватель кирки (Artifacts): раньше только из сундуков. Плавит руду прямо при добыче.
  event.shaped('artifacts:pickaxe_heater', [
    'HHH',
    ' R ',
    ' R '
  ], {
    H: COIL,
    R: 'minecraft:blaze_rod'
  }).id('frostbound:heat/pickaxe_heater')
})
