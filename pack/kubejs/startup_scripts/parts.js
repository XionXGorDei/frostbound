// Frostbound — свои детали (13 шт.). Из них собраны цепочки крафтов chain_*.js в server_scripts.
// Текстуры рисует tools/parts_art.py. Новый предмет появляется только после перезапуска игры и сервера.

StartupEvents.registry('item', event => {
  // Тепло
  event.create('frostbound:felt').displayName('Войлок')
  event.create('frostbound:lining').displayName('Тёплая подкладка')
  event.create('frostbound:pemmican').displayName('Пеммикан')
    .food(food => food.nutrition(8).saturation(0.8).fastToEat())

  // Жар
  event.create('frostbound:fireclay').displayName('Огнеупорная глина')
  event.create('frostbound:heating_coil').displayName('Нагревательная спираль')

  // Механика
  event.create('frostbound:patched_plate').displayName('Латаная пластина')
  event.create('frostbound:cleaned_gear').displayName('Очищенная шестерня')
  event.create('frostbound:restored_mechanism').displayName('Восстановленный механизм')

  // Электрика
  event.create('frostbound:restored_board').displayName('Восстановленная плата')
  event.create('frostbound:control_unit').displayName('Блок управления')

  // Мороз
  event.create('frostbound:frost_dust').displayName('Морозная пыль')
  event.create('frostbound:frost_steel').displayName('Морозная сталь')
  event.create('frostbound:ice_lens').displayName('Ледяная линза')
})
