// Frostbound — цепочка «Электрика»: старая плата из руин → восстановленная плата → блок управления → приборы.
// Блок управления сводит вместе механику и электрику.

ServerEvents.recipes(event => {
  const BOARD = 'frostbound:restored_board'
  const UNIT = 'frostbound:control_unit'
  const WIRES = '#frostbound:copper_wires'

  // Восстановленная плата: старая плата, перепаянная медным проводом и редстоуном.
  event.shaped(BOARD, [
    ' W ',
    'ROR',
    ' W '
  ], {
    W: WIRES,
    R: '#c:dusts/redstone',
    O: 'frostescalation:old_circuit'
  }).id('frostbound:electric/restored_board')

  // Плата без руин: электронная лампа IE на медной пластине.
  event.shaped(BOARD, [
    'RTR',
    'WPW'
  ], {
    R: '#c:dusts/redstone',
    T: 'immersiveengineering:electron_tube',
    W: WIRES,
    P: '#c:plates/copper'
  }).id('frostbound:electric/restored_board_from_tube')

  // Блок управления: плата и шестерня в корпусе из латаных пластин.
  event.shaped(UNIT, [
    'PBP',
    'RGR'
  ], {
    P: 'frostbound:patched_plate',
    B: BOARD,
    R: '#c:dusts/redstone',
    G: 'frostbound:cleaned_gear'
  }).id('frostbound:electric/control_unit')

  // Портативный радар SecurityCraft: внутри восстановленная плата. Показывает, кто подходит к базе.
  event.remove({ id: 'securitycraft:portable_radar' })
  event.shaped('securitycraft:portable_radar', [
    'IBI',
    'ITI',
    'IRI'
  ], {
    I: '#c:ingots/iron',
    B: BOARD,
    T: 'minecraft:redstone_torch',
    R: '#c:dusts/redstone'
  }).id('frostbound:electric/portable_radar')

  // Зарядная станция IE: плата вместо средней лампы.
  event.remove({ id: 'immersiveengineering:crafting/charging_station' })
  event.shaped('immersiveengineering:charging_station', [
    'GIG',
    'TBT',
    'WLW'
  ], {
    G: '#c:glass_blocks',
    I: '#c:plates/iron',
    T: 'immersiveengineering:electron_tube',
    B: BOARD,
    W: '#immersiveengineering:treated_wood',
    L: 'immersiveengineering:coil_lv'
  }).id('frostbound:electric/charging_station')

  // Базовые схемы управления Mekanism из платы: 2 штуки за одну плату. Обычный рецепт из осмия тоже работает.
  event.custom({
    type: 'mekanism:metallurgic_infusing',
    chemical_input: { amount: 20, tag: 'mekanism:redstone' },
    item_input: { count: 1, item: BOARD },
    output: { count: 2, id: 'mekanism:basic_control_circuit' },
    per_tick_usage: false
  }).id('frostbound:electric/basic_control_circuit')

  // Ветрогенератор Mekanism: блок управления вместо базовой схемы.
  event.remove({ id: 'mekanismgenerators:generator/wind' })
  event.custom({
    type: 'mekanism:mek_data',
    category: 'misc',
    pattern: [
      ' O ',
      'OAO',
      'EUE'
    ],
    key: {
      O: { tag: 'c:ingots/osmium' },
      A: { tag: 'mekanism:alloys/infused' },
      E: { item: 'mekanism:energy_tablet' },
      U: { item: UNIT }
    },
    result: { id: 'mekanismgenerators:wind_generator', count: 1 }
  }).id('frostbound:electric/wind_generator')

  // Сейсмический вибромеханизм Mekanism: блок управления вместо лазурита.
  event.remove({ id: 'mekanism:seismic_vibrator' })
  event.shaped('mekanism:seismic_vibrator', [
    'IUI',
    'CXC',
    'III'
  ], {
    I: '#c:ingots/tin',
    U: UNIT,
    C: '#c:circuits/basic',
    X: 'mekanism:steel_casing'
  }).id('frostbound:electric/seismic_vibrator')

  // Колонковый бур IE: блок управления в основании.
  event.remove({ id: 'immersiveengineering:crafting/sample_drill' })
  event.shaped('immersiveengineering:sample_drill', [
    'SFS',
    'SFS',
    'EUE'
  ], {
    S: 'immersiveengineering:steel_scaffolding_standard',
    F: 'immersiveengineering:steel_fence',
    E: 'immersiveengineering:light_engineering',
    U: UNIT
  }).id('frostbound:electric/sample_drill')
})
