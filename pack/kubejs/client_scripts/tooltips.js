// Frostbound — подсказки к предметам Frost Escalation: откуда берутся и куда идут.
// Полный список рецептов — в JEI (клавиша U на предмете).

ItemEvents.modifyTooltips(event => {
  event.add('frostescalation:frost_shard', [
    Text.aqua('Падает с элитных мобов'),
    Text.gray('Турели и катушка Теслы IE, контроллер AE2,'),
    Text.gray('телепортер Mekanism, MEGA 1M, снегоступы')
  ])
  event.add('frostescalation:frost_core', [
    Text.aqua('Награда за Ледяную ночь и Вестника мороза'),
    Text.gray('Рельсотрон, сентри, цифровой шахтёр, синтез,'),
    Text.gray('MekaSuit, MEGA 16M, квантовое ядро AdvancedAE')
  ])
})
