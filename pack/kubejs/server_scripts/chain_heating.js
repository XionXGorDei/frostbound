// Frostbound — отопление сетью (Frost Escalation): печь II «Котельная», печь III «Оттепель», теплотрубы, батареи,
// криоконденсатор. Печь I (печь поселения, chain_furnace.js) греет комнату вокруг себя; II и III — только батареи
// на теплотрассе, которую игрок прокладывает сам (docs/heating.md).
// Сердце прошлой печи входит в сердце следующей: печь I → сердце котла → пульт Оттепели, ничего не пропадает.

ServerEvents.recipes(event => {
  const COIL = 'frostbound:heating_coil'
  const PLATE = 'frostbound:patched_plate'
  const CONTROL = 'frostbound:control_unit'
  const FELT = 'frostbound:felt'
  const FROST_STEEL = 'frostbound:frost_steel'
  const LENS = 'frostbound:ice_lens'
  const STEEL_PLATE = '#c:plates/steel'

  // ---------------------------------------------------------------- печь II: котельная (ступень IE)

  // Сердце котла: сердце печи поселения, блок управления и стальные механизмы IE.
  event.shaped('frostescalation:boiler_heart', [
    'KCK',
    'MHM',
    'PPP'
  ], {
    K: COIL,
    C: CONTROL,
    M: 'immersiveengineering:component_steel',
    H: 'frostescalation:furnace_heart',
    P: STEEL_PLATE
  }).id('frostbound:heating/boiler_heart')

  // Котельная сталь: стальные листы на латаных пластинах.
  event.shaped(Item.of('frostescalation:boiler_plate', 8), [
    'SPS',
    'P P',
    'SPS'
  ], {
    S: STEEL_PLATE,
    P: PLATE
  }).id('frostbound:heating/boiler_plate')

  // Тепловой вывод: фланец, с которого начинается теплотрасса.
  event.shapeless('frostescalation:heat_outlet', ['frostescalation:boiler_plate', 'create:fluid_pipe',
    '#c:ingots/copper', '#c:ingots/copper']).id('frostbound:heating/heat_outlet')

  // Теплотруба: медная, теряет 1 % тепла на блок.
  event.shaped(Item.of('frostescalation:heat_pipe', 4), [
    'CCC'
  ], {
    C: '#c:ingots/copper'
  }).id('frostbound:heating/heat_pipe')

  // Утеплённая теплотруба: обмотка из войлока, теряет в десять раз меньше.
  event.shaped(Item.of('frostescalation:insulated_heat_pipe', 4), [
    'PFP',
    'F F',
    'PFP'
  ], {
    P: 'frostescalation:heat_pipe',
    F: FELT
  }).id('frostbound:heating/insulated_heat_pipe')

  // Батарея: медные секции на решётках, вход трубы Create.
  event.shaped('frostescalation:radiator', [
    'CBC',
    'BPB',
    'CBC'
  ], {
    C: '#c:ingots/copper',
    B: 'minecraft:iron_bars',
    P: 'create:fluid_pipe'
  }).id('frostbound:heating/radiator')

  // ---------------------------------------------------------------- печь III: Оттепель (Mekanism + Стужа)

  // Пульт Оттепели: сердце котла под линзами, корпус Mekanism.
  event.shaped('frostescalation:reactor_controller', [
    'FCF',
    'LHL',
    'FSF'
  ], {
    F: FROST_STEEL,
    C: CONTROL,
    L: LENS,
    H: 'frostescalation:boiler_heart',
    S: 'mekanism:steel_casing'
  }).id('frostbound:heating/reactor_controller')

  // Ядро Оттепели: Ледяное ядро (ровно одно), спирали, линзы, морозная сталь.
  event.shaped('frostescalation:reactor_core', [
    'FKF',
    'LXL',
    'FKF'
  ], {
    F: FROST_STEEL,
    K: COIL,
    L: LENS,
    X: 'frostescalation:frost_core'
  }).id('frostbound:heating/reactor_core')

  event.shaped(Item.of('frostescalation:reactor_plate', 4), [
    'DFD',
    'F F',
    'DFD'
  ], {
    D: 'minecraft:polished_deepslate',
    F: FROST_STEEL
  }).id('frostbound:heating/reactor_plate')

  event.shaped(Item.of('frostescalation:reactor_casing', 4), [
    'FSF',
    'S S',
    'FSF'
  ], {
    F: FROST_STEEL,
    S: STEEL_PLATE
  }).id('frostbound:heating/reactor_casing')

  // Крио-стекло: кварц из криокварцевой руды Стужи.
  event.shaped(Item.of('frostescalation:cryo_glass', 4), [
    'QGQ',
    'G G',
    'QGQ'
  ], {
    Q: 'minecraft:quartz',
    G: '#c:glass_blocks'
  }).id('frostbound:heating/cryo_glass')

  // Сверхпроводящая катушка: медный провод на морозной стали, в плотном льду.
  event.shaped(Item.of('frostescalation:superconducting_coil', 2), [
    'WWW',
    'FIF',
    'WWW'
  ], {
    W: 'frostescalation:copper_wire',
    F: FROST_STEEL,
    I: 'minecraft:packed_ice'
  }).id('frostbound:heating/coil')

  event.shapeless('frostescalation:reactor_energy_port', ['frostescalation:reactor_casing', 'mekanism:basic_control_circuit',
    'minecraft:redstone', 'minecraft:redstone']).id('frostbound:heating/energy_port')

  event.shapeless('frostescalation:reactor_nitrogen_port', ['frostescalation:reactor_casing', 'create:fluid_tank',
    FELT, FELT]).id('frostbound:heating/nitrogen_port')

  // Криоконденсатор: сжижает азот прямо из морозного воздуха; чем холоднее, тем быстрее.
  event.shaped('frostescalation:cryo_condenser', [
    'FLF',
    'PSP',
    'FCF'
  ], {
    F: FROST_STEEL,
    L: LENS,
    P: 'create:mechanical_pump',
    S: 'frostescalation:frost_shard',
    C: CONTROL
  }).id('frostbound:heating/cryo_condenser')
})
