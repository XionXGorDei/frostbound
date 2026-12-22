// Frostbound — ступень 5: поздний эндгейм. MEGA Cells, AdvancedAE, рельсотрон IE, сентри SecurityCraft.
// По одному Ледяному ядру на самые сильные вещи — их добывают только на осадах.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'
  const CORE = 'frostescalation:frost_core'

  // Рельсотрон IE: Ледяное ядро в свободный слот.
  event.remove({ id: 'immersiveengineering:crafting/railgun' })
  event.shaped('immersiveengineering:railgun', [
    ' VG',
    'ICP',
    'CIK'
  ], {
    V: 'immersiveengineering:capacitor_hv',
    G: 'immersiveengineering:wooden_grip',
    I: '#c:ingots/steel',
    C: 'immersiveengineering:coil_mv',
    P: 'immersiveengineering:component_electronic_adv',
    K: CORE
  }).id('frostbound:endgame/railgun')

  // Сентри SecurityCraft: стальные слитки вместо железных и Ледяное ядро в основании.
  event.remove({ id: 'securitycraft:sentry' })
  event.shaped('securitycraft:sentry', [
    'RDR',
    'SPS',
    'BKB'
  ], {
    R: '#c:dusts/redstone',
    D: 'securitycraft:reinforced_dispenser',
    S: '#c:ingots/steel',
    P: 'securitycraft:portable_radar',
    B: 'securitycraft:reinforced_iron_block',
    K: CORE
  }).id('frostbound:endgame/sentry')

  // MEGA Cells: компонент 1M — осколок, 16M (и всё выше) — Ледяное ядро вместо яркого стекла.
  event.remove({ id: 'megacells:cells/cell_component_1m' })
  event.shaped('megacells:cell_component_1m', [
    'ABA',
    'CDC',
    'ACA'
  ], {
    A: 'ae2:sky_dust',
    B: 'megacells:accumulation_processor',
    C: 'ae2:cell_component_256k',
    D: SHARD
  }).id('frostbound:endgame/cell_component_1m')

  event.remove({ id: 'megacells:cells/cell_component_16m' })
  event.shaped('megacells:cell_component_16m', [
    'ABA',
    'CKC',
    'ACA'
  ], {
    A: '#c:dusts/ender_pearl',
    B: 'megacells:accumulation_processor',
    C: 'megacells:cell_component_4m',
    K: CORE
  }).id('frostbound:endgame/cell_component_16m')

  // AdvancedAE: реакционная камера — 2 осколка вместо светопыли.
  event.remove({ id: 'advanced_ae:reactionchamber' })
  event.shaped('advanced_ae:reaction_chamber', [
    'FMF',
    'FVF',
    'DBD'
  ], {
    F: 'ae2:fluix_dust',
    M: 'ae2:condenser',
    V: 'ae2:vibration_chamber',
    B: 'minecraft:bucket',
    D: SHARD
  }).id('frostbound:endgame/reaction_chamber')

  // AdvancedAE: квантовое ядро (сердце квантового компьютера) — Ледяное ядро.
  event.remove({ id: 'advanced_ae:quantumcore' })
  event.shaped('advanced_ae:quantum_core', [
    'SKS',
    'AUT',
    'SES'
  ], {
    S: 'ae2:singularity',
    K: CORE,
    E: 'advanced_ae:shattered_singularity',
    A: 'advanced_ae:quantum_accelerator',
    U: 'advanced_ae:quantum_unit',
    T: 'advanced_ae:quantum_storage_256'
  }).id('frostbound:endgame/quantum_core')
})
