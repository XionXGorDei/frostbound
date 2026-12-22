// Frostbound — ступень 4: Mekanism (+ Generators) — поздняя стадия.
// Вход — сталь IE и точный механизм Create; каждая машина стоит на стальном корпусе
// со стальным механизмом IE. Самое сильное (шахтёр, синтез, антиматерия, MekaSuit) — с Ледяными ядрами.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'
  const CORE = 'frostescalation:frost_core'

  // Металлургический заполнитель — первая машина Mekanism.
  event.remove({ id: 'mekanism:metallurgic_infuser' })
  event.shaped('mekanism:metallurgic_infuser', [
    'SFS',
    'RMR',
    'SOS'
  ], {
    S: '#c:plates/steel',
    F: 'minecraft:furnace',
    R: '#c:dusts/redstone',
    M: 'create:precision_mechanism',
    O: '#c:ingots/osmium'
  }).id('frostbound:mekanism/metallurgic_infuser')

  // Стальной корпус (основа почти всех машин): + стальной механизм IE.
  event.remove({ id: 'mekanism:steel_casing' })
  event.shaped('mekanism:steel_casing', [
    'SGS',
    'GOG',
    'SCS'
  ], {
    S: '#c:ingots/steel',
    G: '#c:glass_blocks/cheap',
    O: '#c:ingots/osmium',
    C: 'immersiveengineering:component_steel'
  }).id('frostbound:mekanism/steel_casing')

  // Ротационный комплекс промышленной турбины: точный механизм Create в центре.
  event.remove({ id: 'mekanismgenerators:rotational_complex' })
  event.shaped('mekanismgenerators:rotational_complex', [
    'SAS',
    'CMC',
    'SAS'
  ], {
    S: '#c:ingots/steel',
    A: '#mekanism:alloys/infused',
    C: '#c:circuits/advanced',
    M: 'create:precision_mechanism'
  }).id('frostbound:mekanism/rotational_complex')

  // Телепортер: 4 Ледяных осколка вместо базовых схем.
  event.remove({ id: 'mekanism:teleporter' })
  event.shaped('mekanism:teleporter', [
    'DXD',
    'XTX',
    'DXD'
  ], {
    D: SHARD,
    X: 'mekanism:steel_casing',
    T: 'mekanism:teleportation_core'
  }).id('frostbound:mekanism/teleporter')

  // Квантовый запутыватель: 2 осколка вместо двух слитков очищенного обсидиана.
  event.remove({ id: 'mekanism:quantum_entangloporter' })
  event.shaped('mekanism:quantum_entangloporter', [
    'DCD',
    'ATA',
    'ICI'
  ], {
    D: SHARD,
    C: '#c:circuits/ultimate',
    A: '#mekanism:alloys/atomic',
    T: 'mekanism:teleportation_core',
    I: '#c:ingots/refined_obsidian'
  }).id('frostbound:mekanism/quantum_entangloporter')

  // Цифровой шахтёр: Ледяное ядро. Тип mek_data — чтобы переносилась энергия из робита.
  event.remove({ id: 'mekanism:digital_miner' })
  event.custom({
    type: 'mekanism:mek_data',
    category: 'misc',
    pattern: [
      'AKA',
      'SRS',
      'TXT'
    ],
    key: {
      A: { tag: 'mekanism:alloys/atomic' },
      K: { item: CORE },
      S: { item: 'mekanism:logistical_sorter' },
      R: { item: 'mekanism:robit' },
      T: { item: 'mekanism:teleportation_core' },
      X: { item: 'mekanism:steel_casing' }
    },
    result: { id: 'mekanism:digital_miner', count: 1 }
  }).id('frostbound:mekanism/digital_miner')

  // Контроллер термоядерного реактора: Ледяное ядро вместо стеклянной панели.
  event.remove({ id: 'mekanismgenerators:reactor/controller' })
  event.shaped('mekanismgenerators:fusion_reactor_controller', [
    'CKC',
    'FTF',
    'FFF'
  ], {
    C: '#c:circuits/ultimate',
    K: CORE,
    F: 'mekanismgenerators:fusion_reactor_frame',
    T: 'mekanism:basic_chemical_tank'
  }).id('frostbound:mekanism/fusion_reactor_controller')

  // Антипротонный нуклеосинтезатор: Ледяное ядро вместо одной ультимативной схемы.
  event.remove({ id: 'mekanism:antiprotonic_nucleosynthesizer' })
  event.shaped('mekanism:antiprotonic_nucleosynthesizer', [
    'LCL',
    'AXA',
    'LKL'
  ], {
    L: 'mekanism:alloy_atomic',
    C: '#c:circuits/ultimate',
    A: '#c:pellets/antimatter',
    X: 'mekanism:steel_casing',
    K: CORE
  }).id('frostbound:mekanism/antiprotonic_nucleosynthesizer')

  // MekaSuit: нагрудник — Ледяное ядро вместо одной гранулы полония,
  // шлем/штаны/ботинки — 2 осколка вместо двух листов HDPE.
  const mekaPiece = (piece, netherite, extra) => {
    event.remove({ id: `mekanism:mekasuit_${piece}` })
    event.shaped(`mekanism:mekasuit_${piece}`, extra.pattern, Object.assign({
      P: 'mekanism:hdpe_sheet',
      C: '#c:circuits/ultimate',
      N: netherite,
      A: '#c:pellets/polonium',
      E: 'mekanism:basic_induction_cell'
    }, extra.keys)).id(`frostbound:mekanism/mekasuit_${piece}`)
  }
  mekaPiece('bodyarmor', 'minecraft:netherite_chestplate', { pattern: ['PCP', 'PNP', 'AEK'], keys: { K: CORE } })
  mekaPiece('helmet', 'minecraft:netherite_helmet', { pattern: ['PCP', 'DND', 'AEA'], keys: { D: SHARD } })
  mekaPiece('pants', 'minecraft:netherite_leggings', { pattern: ['PCP', 'DND', 'AEA'], keys: { D: SHARD } })
  mekaPiece('boots', 'minecraft:netherite_boots', { pattern: ['PCP', 'DND', 'AEA'], keys: { D: SHARD } })

  // Мека-инструмент: Ледяное ядро вместо одной гранулы полония.
  event.remove({ id: 'mekanism:meka_tool' })
  event.shaped('mekanism:meka_tool', [
    'COC',
    'PTP',
    'AEK'
  ], {
    C: '#c:circuits/ultimate',
    O: 'mekanism:configurator',
    P: 'mekanism:hdpe_sheet',
    T: 'mekanism:atomic_disassembler',
    A: '#c:pellets/polonium',
    E: 'mekanism:basic_induction_cell',
    K: CORE
  }).id('frostbound:mekanism/meka_tool')
})
