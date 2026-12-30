// Frostbound — теплица (Frost Escalation): климат-контроллер делает теплицей замкнутую комнату, в которой висит.
// Вне теплиц еда не растёт. Контроллер нужен с первых дней, поэтому он дешёвый; дождеватель и увлажнитель —
// ступень Create (docs/greenhouse.md).

ServerEvents.recipes(event => {
  // Климат-контроллер: термолит Cold Sweat под стеклом, медная рама, компостер.
  event.shaped('frostescalation:climate_controller', [
    'GTG',
    'CMC',
    'GCG'
  ], {
    G: '#c:glass_blocks',
    T: 'cold_sweat:thermolith',
    C: '#c:ingots/copper',
    M: 'minecraft:composter'
  }).id('frostbound:greenhouse/climate_controller')

  // Фитолампа: аметист даёт фиолетовый свет, медный патрон, редстоун.
  event.shaped(Item.of('frostescalation:grow_lamp', 2), [
    ' C ',
    'APA',
    ' R '
  ], {
    C: '#c:ingots/copper',
    A: 'minecraft:amethyst_shard',
    P: '#c:glass_panes',
    R: 'minecraft:redstone'
  }).id('frostbound:greenhouse/grow_lamp')

  // Дождеватель: труба Create и медная головка с решёткой.
  event.shaped('frostescalation:sprinkler', [
    ' P ',
    'CBC'
  ], {
    P: 'create:fluid_pipe',
    C: '#c:ingots/copper',
    B: 'minecraft:iron_bars'
  }).id('frostbound:greenhouse/sprinkler')

  // Увлажнитель-осушитель: медный бак с вентилятором Create.
  event.shaped('frostescalation:humidifier', [
    'CFC',
    'PBP',
    'CCC'
  ], {
    C: '#c:ingots/copper',
    F: 'create:encased_fan',
    P: 'create:fluid_pipe',
    B: 'minecraft:bucket'
  }).id('frostbound:greenhouse/humidifier')
})
