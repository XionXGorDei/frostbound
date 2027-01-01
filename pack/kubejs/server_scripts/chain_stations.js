// Frostbound — станции (Frost Escalation): снеготопка, метеостанция, радиовышка, пульт базы (docs/stations.md).
// Черновик рецептов сессии «Механики»; вписать в лестницу ступеней и квесты — у сессии «крафты».

ServerEvents.recipes(event => {
  const BRICK = 'frostescalation:firebrick'

  // ---------------------------------------------------------------- снеготопка (ступень 1: медь, огнеупорный кирпич)

  // Топка снеготопки: печь в огнеупорной кладке, медная вьюшка, чугунная решётка.
  event.shaped('frostescalation:snow_melter', [
    'BCB',
    'BFB',
    'BIB'
  ], {
    B: BRICK,
    C: '#c:ingots/copper',
    F: 'minecraft:furnace',
    I: 'minecraft:iron_bars'
  }).id('frostbound:station/snow_melter')

  // Бак снеготопки: клёпаная медь вокруг ведра. На котёл уходит 9.
  event.shaped(Item.of('frostescalation:melter_tank', 6), [
    'CCC',
    'CBC',
    'CCC'
  ], {
    C: '#c:ingots/copper',
    B: 'minecraft:bucket'
  }).id('frostbound:station/melter_tank')

  // Снегоприёмник: железная чаша с решёткой. На верх уходит 9.
  event.shaped(Item.of('frostescalation:melter_hopper', 4), [
    'IBI',
    'B B',
    'IBI'
  ], {
    I: '#c:ingots/iron',
    B: 'minecraft:iron_bars'
  }).id('frostbound:station/melter_hopper')
})
