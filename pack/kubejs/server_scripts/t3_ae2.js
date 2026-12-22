// Frostbound — ступень 3: Applied Energistics 2 (+ ExtendedAE) — середина игры.
// Нужны сталь IE и точные механизмы Create; ключевые блоки сети — с Ледяными осколками.

ServerEvents.recipes(event => {
  const SHARD = 'frostescalation:frost_shard'

  // Высекатель — первая машина AE2: стальные пластины IE + точный механизм Create + липкие поршни.
  event.remove({ id: 'ae2:network/blocks/inscribers' })
  event.shaped('ae2:inscriber', [
    'SPS',
    'M C',
    'SPS'
  ], {
    S: '#c:plates/steel',
    P: 'minecraft:sticky_piston',
    M: 'create:precision_mechanism',
    C: '#c:ingots/copper'
  }).id('frostbound:ae2/inscriber')

  // Зарядник: сталь вместо железа.
  event.remove({ id: 'ae2:network/blocks/crystal_processing_charger' })
  event.shaped('ae2:charger', [
    'SCS',
    'S  ',
    'SCS'
  ], {
    S: '#c:ingots/steel',
    C: '#c:ingots/copper'
  }).id('frostbound:ae2/charger')

  // ME-контроллер: 2 Ледяных осколка вместо двух кристаллов флюикса.
  event.remove({ id: 'ae2:network/blocks/controller' })
  event.shaped('ae2:controller', [
    'AFA',
    'DED',
    'AFA'
  ], {
    A: 'ae2:smooth_sky_stone_block',
    F: 'ae2:fluix_crystal',
    D: SHARD,
    E: 'ae2:engineering_processor'
  }).id('frostbound:ae2/controller')

  // ME-привод: сталь вместо железа.
  event.remove({ id: 'ae2:network/blocks/storage_drive' })
  event.shaped('ae2:drive', [
    'SES',
    'C C',
    'SES'
  ], {
    S: '#c:ingots/steel',
    E: 'ae2:engineering_processor',
    C: 'ae2:fluix_glass_cable'
  }).id('frostbound:ae2/drive')

  // Квантовое звено (мост между базами): осколок в центр.
  event.remove({ id: 'ae2:network/blocks/quantum_link' })
  event.shaped('ae2:quantum_link', [
    'GPG',
    'PDP',
    'GPG'
  ], {
    G: 'ae2:quartz_glass',
    P: 'ae2:fluix_pearl',
    D: SHARD
  }).id('frostbound:ae2/quantum_link')

  // Компонент хранения 256k: осколок вместо кварцевого стекла.
  event.remove({ id: 'ae2:network/cells/item_storage_components_cell_256k_part' })
  event.shaped('ae2:cell_component_256k', [
    'ABA',
    'CDC',
    'ACA'
  ], {
    A: '#c:dusts/sky_stone',
    B: 'ae2:calculation_processor',
    C: 'ae2:cell_component_64k',
    D: SHARD
  }).id('frostbound:ae2/cell_component_256k')

  // ExtendedAE: каркас машин — сталь вместо железа (оба варианта рецепта заменяем одним).
  event.remove({ id: 'extendedae:machine_frame' })
  event.remove({ id: 'extendedae:machine_frame_mirror' })
  event.shaped('extendedae:machine_frame', [
    'ECE',
    'SGS',
    'ECE'
  ], {
    E: '#c:ingots/infused_entro',
    C: '#c:ingots/copper',
    S: '#c:ingots/steel',
    G: 'ae2:quartz_glass'
  }).id('frostbound:ae2/extendedae_machine_frame')
})
