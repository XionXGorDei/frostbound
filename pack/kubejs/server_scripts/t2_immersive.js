// Frostbound — ступень 2: Immersive Engineering открывается через детали Create.
// Молот — андезитовый сплав, железный механизм — шестерня, стальной — латунь,
// лёгкий инженерный блок — андезитовый корпус. Турели и катушка Теслы — с Ледяными осколками.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'

  // Молот инженера — вход в IE (мультиблоки, ранние пластины).
  event.remove({ id: 'immersiveengineering:crafting/hammer' })
  event.shaped('immersiveengineering:hammer', [
    ' IA',
    ' RI',
    'R  '
  ], {
    I: '#c:ingots/iron',
    A: 'create:andesite_alloy',
    R: '#c:rods/wooden'
  }).id('frostbound:ie/hammer')

  // Железный механизм: вместо медного слитка — шестерня Create (верстак и чертёж).
  event.remove({ id: 'immersiveengineering:crafting/component_iron' })
  event.shaped('immersiveengineering:component_iron', [
    'P P',
    ' G ',
    'P P'
  ], {
    P: '#c:plates/iron',
    G: 'create:cogwheel'
  }).id('frostbound:ie/component_iron')

  event.remove({ id: 'immersiveengineering:blueprint/component_iron' })
  event.custom({
    type: 'immersiveengineering:blueprint',
    category: 'components',
    inputs: [
      { basePredicate: { tag: 'c:plates/iron' }, count: 2 },
      { item: 'create:cogwheel' }
    ],
    result: { id: 'immersiveengineering:component_iron' }
  }).id('frostbound:ie/blueprint_component_iron')

  // Стальной механизм: вместо меди — латунь Create (верстак и чертёж).
  event.remove({ id: 'immersiveengineering:crafting/component_steel' })
  event.shaped('immersiveengineering:component_steel', [
    'P P',
    ' B ',
    'P P'
  ], {
    P: '#c:plates/steel',
    B: '#c:ingots/brass'
  }).id('frostbound:ie/component_steel')

  event.remove({ id: 'immersiveengineering:blueprint/component_steel' })
  event.custom({
    type: 'immersiveengineering:blueprint',
    category: 'components',
    inputs: [
      { basePredicate: { tag: 'c:plates/steel' }, count: 2 },
      { tag: 'c:ingots/brass' }
    ],
    result: { id: 'immersiveengineering:component_steel' }
  }).id('frostbound:ie/blueprint_component_steel')

  // Лёгкий инженерный блок: в центре андезитовый корпус Create вместо меди.
  event.remove({ id: 'immersiveengineering:crafting/light_engineering' })
  event.shaped(Item.of('immersiveengineering:light_engineering', 4), [
    'SCS',
    'CAC',
    'SCS'
  ], {
    S: '#c:sheetmetals/iron',
    C: 'immersiveengineering:component_iron',
    A: 'create:andesite_casing'
  }).id('frostbound:ie/light_engineering')

  // Турели (пулемётная и огнемётная): +2 Ледяных осколка — защита от осад надо заслужить.
  event.remove({ id: 'immersiveengineering:crafting/turret_gun' })
  event.shaped('immersiveengineering:turret_gun', [
    'DSD',
    ' GC',
    'BTE'
  ], {
    D: SHARD,
    S: 'immersiveengineering:toolupgrade_railgun_scope',
    G: 'immersiveengineering:revolver',
    C: 'immersiveengineering:component_electronic_adv',
    B: 'immersiveengineering:toolupgrade_revolver_magazine',
    T: 'immersiveengineering:turntable',
    E: 'immersiveengineering:rs_engineering'
  }).id('frostbound:ie/turret_gun')

  event.remove({ id: 'immersiveengineering:crafting/turret_chem' })
  event.shaped('immersiveengineering:turret_chem', [
    'DSD',
    ' GC',
    'BTE'
  ], {
    D: SHARD,
    S: 'immersiveengineering:toolupgrade_railgun_scope',
    G: 'immersiveengineering:chemthrower',
    C: 'immersiveengineering:component_electronic_adv',
    B: 'immersiveengineering:metal_barrel',
    T: 'immersiveengineering:turntable',
    E: 'immersiveengineering:rs_engineering'
  }).id('frostbound:ie/turret_chem')

  // Катушка Теслы: +2 Ледяных осколка.
  event.remove({ id: 'immersiveengineering:crafting/tesla_coil' })
  event.shaped('immersiveengineering:tesla_coil', [
    'PPP',
    'DLD',
    'EHC'
  ], {
    P: '#c:plates/aluminum',
    D: SHARD,
    L: 'immersiveengineering:coil_mv',
    E: 'immersiveengineering:component_electronic_adv',
    H: 'immersiveengineering:capacitor_hv',
    C: 'immersiveengineering:component_iron'
  }).id('frostbound:ie/tesla_coil')
})
