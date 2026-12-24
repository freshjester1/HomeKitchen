const systemColors=matchMedia('(prefers-color-scheme: dark)');
let themeChoice=localStorage.getItem('cookingpup-theme')||'system';
if(!['system','light','dark'].includes(themeChoice))themeChoice='system';
function applyTheme(){
 const systemTheme=['light','dark'].includes(tg?.colorScheme)?tg.colorScheme:(systemColors.matches?'dark':'light');
 const theme=themeChoice==='system'?systemTheme:themeChoice;
 document.documentElement.dataset.theme=theme;
 tg?.setBackgroundColor?.(theme==='dark'?'#22292e':'#f8f8f2');
}
applyTheme();
systemColors.addEventListener?.('change',applyTheme);
tg?.onEvent?.('themeChanged',applyTheme);
function productLabel(value){return value ? value[0].toLocaleUpperCase('ru')+value.slice(1) : value}

let uiLanguage=localStorage.getItem('cookingpup-language')||'ru';
const englishLabels={"Наша кухня": "HomeKitchen", "Общее меню и покупки": "Shared meals and shopping", "Сегодня": "Today", "Меню": "Menu", "Покупки": "Shopping", "Готовка": "Cooking", "Запасы": "Stock", "Ещё": "More", "Мой профиль": "My profile", "Общие настройки кухни": "Kitchen settings", "Настройки ИИ": "AI settings", "👥 Профили": "👥 Profiles", "❤️ Рецепты": "❤️ Recipes", "📊 Статистика": "📊 Statistics", "⚙ Настройки ИИ": "⚙ AI settings", "Меню недели": "Weekly menu", "Сколько блюд готовим?": "How many dishes?", "Формировать меню": "Generate menu", "Сформировать меню": "Generate menu", "Сравнить три варианта": "Compare three options", "Варианты меню": "Menu options", "Выбрать меню": "Choose menu", "Обычный": "Balanced", "Использовать запасы": "Use stock", "Экономный": "Economy", "Быстрая готовка": "Quick cooking", "Любимые блюда": "Favorites", "Разнообразие": "Variety", "Режим подбора": "Selection mode", "Изменить отдельный приём пищи": "Edit a meal", "Заменить блюдо": "Replace dish", "План готовки": "Cooking plan", "Режим готовки": "Cooking mode", "Параллельное расписание": "Parallel schedule", "Начать готовку": "Start cooking", "Завершить готовку и списать продукты": "Finish and use stock", "Продукты дома": "Food at home", "Что приготовить из запасов?": "What can I cook from stock?", "Подобрать с минимальной закупкой": "Find recipes with least shopping", "Добавить недостающее в покупки": "Add missing ingredients", "Приготовлено — списать продукты": "Cooked — use ingredients", "Постоянный запас": "Minimum stock", "Пополнить минимальные запасы": "Restock minimum quantities", "Добавить продукт": "Add product", "Добавить партию": "Add lot", "База рецептов": "Recipes", "Добавить свой рецепт": "Add recipe", "Изменить рецепт": "Edit recipe", "Только избранные": "Favorites only", "Показать исключённые рецепты": "Show excluded recipes", "Сохранить оценку": "Save rating", "В избранное": "Favorite", "Убрать из избранного": "Remove favorite", "Уведомления": "Notifications", "Сохранить уведомления": "Save notifications", "Сохранить мои предпочтения": "Save my preferences", "Сохранить график и бюджет": "Save schedule and budget", "Люблю": "Like", "Не люблю": "Dislike", "Исключить": "Exclude", "Размер порции (1 — обычный)": "Portion size (1 = standard)", "Количество человек": "Number of people", "Готовящих одновременно": "Cooks working together", "Конфорки": "Burners", "Есть духовка": "Oven available", "Бюджет на неделю, ₽": "Weekly budget, ₽", "Максимальный расход на неделю, ₽": "Maximum weekly spending, ₽", "Максимальный расход, ₽": "Maximum spending, ₽", "Максимальное время, мин": "Maximum time, min", "Количество вариантов": "Number of options", "Порции": "Portions", "Завтрак": "Breakfast", "Обед": "Lunch", "Ужин": "Dinner", "Понедельник": "Monday", "Вторник": "Tuesday", "Среда": "Wednesday", "Четверг": "Thursday", "Пятница": "Friday", "Суббота": "Saturday", "Воскресенье": "Sunday", "Сохранить партию": "Save lot", "Списать партию": "Discard lot", "Магазин": "Store", "Продукт": "Product", "Количество": "Quantity", "Хранение": "Storage", "Годен до": "Expires", "Сохранить минимум": "Save minimum", "Удалить": "Delete", "Съели": "Eaten", "Статистика кухни": "Kitchen statistics", "История меню": "Menu history", "Перенос настроек кухни": "Transfer kitchen settings", "Экспортировать настройки": "Export settings", "Импортировать настройки": "Import settings", "Первоначальная настройка": "Initial setup", "Язык интерфейса": "Interface language", "Без ограничения": "No limit", "Выберите продукт": "Select product", "Поиск по каталогу": "Search catalog", "Выбрать блюдо": "Select dish", "Найти блюдо": "Find dish", "Время до обеда": "Cooking time", "Покупки и разморозка": "Shopping and thawing", "День готовки": "Cooking day", "Сроки годности": "Expiry dates", "Новая версия": "New release", "Настройки": "Settings", "Настройки приложения": "App settings", "Оборудование кухни": "Kitchen equipment", "Дни готовки": "Cooking days", "Приёмы пищи": "Meal types", "Внешний вид": "Appearance", "Тема оформления": "Theme", "Системная": "System", "Светлая": "Light", "Тёмная": "Dark", "Сохранить настройки кухни": "Save kitchen settings"};
function translateText(value){return uiLanguage==='en'?(englishLabels[value]||value):value}
Object.assign(englishLabels,{'К плану готовки':'Open cooking plan','Рецепты':'Recipes','Профили':'Profiles','Статистика':'Statistics'});
function refreshLanguage(){
 document.documentElement.lang=uiLanguage;
 const title=document.querySelector('.top h1');if(title?.firstChild)title.firstChild.nodeValue=translateText('Наша кухня')+' ';
 const subtitle=document.querySelector('.top p');if(subtitle)subtitle.textContent=translateText('Общее меню и покупки');
 const labels={home:'Сегодня',menu:'Меню',shop:'Покупки',inventory:'Запасы',more:'Ещё'};
 for(const element of document.querySelectorAll('nav [data-page]'))element.lastChild.nodeValue=translateText(labels[element.dataset.page]);
}
let kitchenStats=null,stockIdeas=null,stockIdeaFilters={};const pendingStockRequests=new Map();let catalog = [], catalogSearch = '', aiIdeas = [], timers = {};
const dayLabels = ['Понедельник','Вторник','Среда','Четверг','Пятница','Суббота','Воскресенье'];

function button(text, fn, cls='secondary') { const b=node('button',cls,text); b.onclick=fn; return b; }
function input(type,value,placeholder='') {const x=node('input','field');x.type=type;x.value=value??'';x.placeholder=placeholder;return x;}
function field(label,element) {const box=node('label','fieldrow');box.append(node('span','',label),element);return box;}
function dropdown(values,current) {const s=node('select','field');for(const [v,t] of values){const o=node('option','',t);o.value=v;o.selected=String(v)===String(current);s.append(o)}return s;}
const saveMessages={
 '/api/preferences':['Предпочтения сохранены','Preferences saved'],
 '/api/kitchen':['Настройки кухни сохранены','Kitchen settings saved'],
 '/api/reminders':['Уведомления настроены','Notification settings saved'],
 '/api/inventory':['Запасы обновлены','Stock updated'],
 '/api/inventory/lot':['Запасы обновлены','Stock updated'],
 '/api/inventory/minimum':['Минимальный запас обновлён','Minimum stock updated'],
 '/api/packaging':['Упаковка сохранена','Package saved'],
 '/api/shop':['Список покупок обновлён','Shopping list updated'],
 '/api/shop/extra':['Список покупок обновлён','Shopping list updated'],
 '/api/receive':['Покупки перенесены в запасы','Purchases moved to stock'],
 '/api/receive/partial':['Покупки перенесены в запасы','Purchases moved to stock'],
 '/api/cost':['Расходы сохранены','Spending saved'],
 '/api/recipes':['Рецепт сохранён','Recipe saved'],
 '/api/recipe/photo':['Фото сохранено','Photo saved'],
 '/api/recipe/favorite':['Избранное обновлено','Favorites updated'],
 '/api/rating':['Оценка сохранена','Rating saved'],
 '/api/menu/choose':['Меню сохранено','Menu saved'],
 '/api/meal/edit':['Меню обновлено','Menu updated'],
 '/api/replace':['Меню обновлено','Menu updated'],
 '/api/week/confirm':['Меню следующей недели подтверждено','Next week’s menu confirmed'],
 '/api/history/restore':['Меню восстановлено','Menu restored'],
 '/api/history/delete':['История меню обновлена','Menu history updated'],
 '/api/cook/start':['Готовка началась','Cooking started'],
 '/api/finish':['Готовка завершена','Cooking complete'],
};
function showSaveNotice(ru,en){
 const message=node('div','save-notice');
 message.textContent=uiLanguage==='en'?en:ru;
 document.querySelector('#save-notice').replaceChildren(message);
 message.addEventListener('animationend',()=>message.remove(),{once:true});
}
async function mutate(path,data){
 if(busy)return false;
 busy=true;
 try{
  state=await api(path,data);
  if(path==='/api/inventory/lot'||path==='/api/inventory'||(path==='/api/stock/action'&&data.action==='cook'))stockIdeas=null;
  editing=false;
  clearSyncError();
  status.textContent='';
  showSaveNotice(...(saveMessages[path]||['Изменения сохранены','Changes saved']));
  busy=false;
  render();
  return true;
 }catch(e){status.textContent=e.message;return false}
 finally{busy=false}
}
const morePages=new Set(['more','profile','recipes','statistics','app-settings','settings']);
let cookReturnPage='home';
async function openPage(name){if(name==='cook'&&['home','menu'].includes(page))cookReturnPage=page;editing=false;page=name;if(name==='settings'){try{settings=await api('/api/settings')}catch(e){status.textContent=e.message}}if(name==='statistics'){try{kitchenStats=await api('/api/statistics')}catch(e){status.textContent=e.message}}if(['recipes','replace'].includes(name)){try{catalog=await api('/api/catalog')}catch(e){status.textContent=e.message}}if(page===name){render();window.scrollTo(0,0)}}
function renderMore(){
 view.append(node('h2','','Ещё'));
 const list=node('div','more-links');
 const destinations=[['Рецепты','recipes'],['Профили','profile'],['Статистика','statistics'],['Настройки','app-settings']];
 for(const [label,destination] of destinations)list.append(button(label,()=>openPage(destination),'secondary'));
 view.append(list);
}
function cookEntryButton(){
 return button('К плану готовки',()=>openPage('cook'),'secondary cook-entry');
}
const privatePhotos=new Map();
function photo(name,info=null){
 info=info||state.features.photos?.[name]||catalog.find(r=>r.name===name)?.photo;
 if(!info)return node('div','food-photo food-placeholder','🍽️');
 const image=node('img','food-photo');image.alt='';image.loading='lazy';image.decoding='async';
 if(info.private){if(!privatePhotos.has(info.url))privatePhotos.set(info.url,fetch(info.url,{headers:{Authorization:'Telegram '+(tg?.initData||'')}}).then(r=>{if(!r.ok)throw Error('Фото');return r.blob()}).then(blob=>URL.createObjectURL(blob)).catch(()=>{privatePhotos.delete(info.url);return ''}));privatePhotos.get(info.url).then(url=>{if(url)image.src=url})}else image.src=info.url;
 return image;
}
function renderHome(){const now=new Date(),day=(now.getDay()+6)%7,meal=state.plan.days[day],cfg=state.features.settings;view.append(node('h2','',state.plan.week_start===state.weeks[0]?'Сегодня · '+meal.day:'Меню недели с '+state.plan.week_start));for(const [label,name] of mealEntries(meal)){const box=card(name,label);box.classList.add('home-meal');box.firstElementChild.classList.add('home-meal-copy');box.prepend(photo(name));const mealType=Object.keys(mealLabels).find(key=>mealLabels[key]===label);const carried=(state.plan.carryover||[]).find(r=>r.day===day&&r.meal===mealType);const ready=state.features.ready.find(r=>r.seed===state.plan.seed&&r.day===day&&r.meal===mealType);if(carried){box.append(node('span','chip','Из морозилки'));const done=(state.features.carried_consumed||[]).some(r=>r.day===day&&r.meal===mealType);if(!done)box.append(button('Съели',()=>mutate('/api/consume/carried',{seed:state.plan.seed,day,meal:mealType}),'quick'))}else if(ready)box.append(button('Съели',()=>mutate('/api/consume',{seed:ready.seed,day:ready.day,meal:ready.meal}),'quick'));view.append(box)}const next=[...cfg.cook_days].sort((a,b)=>(a-day+7)%7-(b-day+7)%7)[0];view.append(card('Следующая готовка',dayLabels[next]+' · '+cfg.time),cookEntryButton(),card('Покупки',state.features.purchases.filter(x=>x.bought).length+' из '+state.features.purchases.length+' куплено'))}
function preferencePicker(products,initial){
 const box=node('div','preference-picker');const selectedBox=node('div','preference-selected');
 const normalize=value=>value.toLowerCase().replaceAll('ё','е').trim();
 const known=new Map();for(const product of products)for(const name of [product.name,...(product.aliases||[])])known.set(normalize(name),product.name);
 const selected=new Set((initial||'').split(/[,;\n]+/).map(x=>x.trim()).filter(Boolean).map(x=>known.get(normalize(x))||x));
 const disclosure=node('details','card details');const summary=node('summary','','Выбрать из каталога');const search=input('search','','Найти продукт');search.setAttribute('aria-label','Поиск по каталогу продуктов');const list=node('div','preference-list');
 const categories=[...new Set(products.map(product=>product.category))];const category=dropdown([['','Все категории'],...categories.map(name=>[name,name])],'');category.setAttribute('aria-label','Категория продуктов');
 function fill(){
  selectedBox.replaceChildren();if(!selected.size)selectedBox.append(node('p','note','Ничего не выбрано'));
  for(const name of selected){const chip=button(productLabel(name)+' ×',()=>{editing=true;selected.delete(name);fill()},'quick preference-chip');chip.setAttribute('aria-label','Убрать '+name);selectedBox.append(chip)}
  list.replaceChildren();const query=normalize(search.value);
  for(const product of products.filter(p=>(!category.value||p.category===category.value)&&[p.name,...(p.aliases||[])].some(n=>normalize(n).includes(query)))){
   const checked=selected.has(product.name);const choose=button((checked?'✓ ':'+ ')+productLabel(product.name),()=>{editing=true;checked?selected.delete(product.name):selected.add(product.name);fill()},'quick preference-option');choose.setAttribute('aria-pressed',String(checked));list.append(choose)
  }
  if(!list.children.length)list.append(node('p','note','Продукт не найден'));
 }
 search.oninput=fill;category.onchange=fill;fill();disclosure.append(summary,search,category,list);box.append(selectedBox,disclosure);return {box,value:()=>[...selected]};
}
function preferenceSection(label,picker){const section=node('section','preference-section');section.append(node('h3','',label),picker.box);return section;}
function renderStatistics(){
 view.append(node('h2','','Статистика кухни'));if(!kitchenStats)return;const s=kitchenStats;
 view.append(card('Приготовлено порций',String(s.total_portions||0)),card('Использовано замороженных порций',String(s.reused_portions||0)),card('Время готовки',s.timed_batches?Math.floor(s.cooking_minutes/60)+' ч '+s.cooking_minutes%60+' мин · '+s.timed_batches+' сеансов':'Отмечайте начало и завершение готовки'));
 function bars(title,rows){view.append(node('h3','',title));const max=Math.max(1,...rows.map(row=>row[1]));for(const [label,value] of rows){const chart=node('div','card details');chart.append(card(label,value.toFixed(0)+' ₽'));const track=node('div','stats-track'),bar=node('div','stats-bar');bar.style.width=(100*value/max)+'%';track.append(bar);chart.append(track);view.append(chart)}}
 bars('Расходы по месяцам (по неделе меню)',s.monthly_costs||[]);bars('Расходы по неделям',s.weekly_costs);
 view.append(node('h3','','План и фактические расходы'));for(const row of s.weekly_comparison||[]){const d=card(row.week,(row.planned_known?'План '+Math.round(row.planned)+' ₽ · ':'')+'Факт '+Math.round(row.actual)+' ₽'+(row.cost_per_portion!==null?' · '+Math.round(row.cost_per_portion)+' ₽ / приготовленная порция':''));view.append(d)}
 view.append(node('h3','','Приготовленные блюда'));for(const [name,count] of s.popular_dishes)view.append(card(name,count+' готовок'));view.append(node('h3','','Использованные продукты'));for(const [name,quantity,unit] of s.used_products)view.append(card(productLabel(name),quantity+' '+unit));
}
function renderProfile(){
 const {preferences,uid,preference_catalog,ingredient_catalog,settings}=state.features;
 view.append(node('h2','','Мой профиль'));
 if(settings.setup_complete===false)view.append(card('Первоначальная настройка','Заполните предпочтения, затем сохраните параметры кухни и сформируйте меню.'));
 const me=preferences.find(person=>person.id===uid);
 const products=preference_catalog||ingredient_catalog;
 const liked=preferencePicker(products,me?.liked);
 const disliked=preferencePicker(products,[me?.disliked,me?.excluded].filter(Boolean).join(', '));
 const scale=input('number',me?.scale??1);scale.min='.6';scale.max='1.6';scale.step='.1';
 view.append(preferenceSection('Люблю',liked),preferenceSection('Не люблю',disliked),node('p','note','Эти продукты исключаются из подбора блюд.'),field('Размер порции (1 — обычный)',scale));
 view.append(button('Сохранить мои предпочтения',()=>mutate('/api/preferences',{liked:liked.value(),disliked:disliked.value(),merge_exclusions:true,scale:Number(scale.value)}),'primary'));
 for(const person of preferences.filter(person=>person.id!==uid))view.append(card(person.name,`Порция ×${person.scale} · любимое: ${person.liked||'не указано'}`));
 view.append(renderKitchenSettings(settings),button('Настройки приложения',()=>openPage('app-settings'),'secondary'));
}

const equipmentLabels={fridge:'Холодильник',freezer:'Морозилка',stove:'Плита',oven:'Духовка',microwave:'Микроволновка',kettle:'Чайник',multicooker:'Мультиварка',air_fryer:'Аэрогриль',blender:'Блендер',grill:'Гриль'};
function settingChecks(title,options,selected){
 const group=node('fieldset','compact-checks');group.append(node('legend','',title));
 const row=node('div','check-row');const inputs=[];
 for(const [key,label,shortLabel] of options){
  const check=input('checkbox',false);check.checked=selected.includes(key);
  const item=node('label','check-choice');item.title=label;check.setAttribute('aria-label',label);
  item.append(check,node('span','',shortLabel||label));row.append(item);inputs.push([key,check]);
 }
 group.append(row);return {group,values:()=>inputs.filter(([,check])=>check.checked).map(([key])=>key)};
}
function renderKitchenSettings(cfg){
 const section=node('section','kitchen-settings');section.append(node('h2','','Общие настройки кухни'));
 const days=settingChecks('Дни готовки',dayLabels.map((label,i)=>[i,label,['Пн','Вт','Ср','Чт','Пт','Сб','Вс'][i]]),cfg.cook_days);
 days.group.classList.add('week-days');
 const meals=settingChecks('Приёмы пищи',Object.entries(mealLabels),cfg.meal_types||['lunch','dinner']);
 const time=input('time',cfg.time),people=input('number',cfg.people),cooks=input('number',cfg.cooks||Math.min(2,cfg.people));
 people.min=Math.max(1,state.features.preferences.length);people.max=12;cooks.min=1;cooks.max=Math.min(4,cfg.people);
 people.oninput=()=>{cooks.max=Math.max(1,Math.min(4,Number(people.value)));if(Number(cooks.value)>Number(cooks.max))cooks.value=cooks.max};
 const grid=node('div','kitchen-settings-grid');grid.append(field('Время готовки',time),field('Количество человек',people),field('Готовят одновременно',cooks));
 const equipment=node('details','card details equipment-picker');const summary=node('summary');const selection=node('span','equipment-selection');summary.append(node('span','','Оборудование кухни'),selection);
 const tools=settingChecks('Что есть на кухне',Object.entries(equipmentLabels),cfg.equipment||[]);
 const describe=()=>{const chosen=tools.values();selection.textContent=chosen.length?'Выбрано '+chosen.length:'Не выбрано'};
 tools.group.addEventListener('change',describe);describe();equipment.append(summary,tools.group);
 section.append(days.group,meals.group,grid,equipment,button('Сохранить настройки кухни',()=>{
  if(!days.values().length||!meals.values().length||!time.value||!people.checkValidity()||!cooks.checkValidity()){status.textContent='Проверьте дни готовки, приёмы пищи, время и число людей.';return}
  mutate('/api/kitchen',{cook_days:days.values(),meal_types:meals.values(),time:time.value,people:Number(people.value),cooks:Number(cooks.value),equipment:tools.values()});
 },'primary'));return section;
}

function renderAppSettings(){
 view.append(node('h2','','Настройки'));
 const appearance=node('section','card settings-section');appearance.append(node('h3','','Внешний вид'));
 const theme=dropdown([['system','Системная'],['light','Светлая'],['dark','Тёмная']],themeChoice);
 theme.onchange=()=>{themeChoice=theme.value;localStorage.setItem('cookingpup-theme',themeChoice);applyTheme();editing=false};
 const language=dropdown([['ru','Русский'],['en','English']],uiLanguage);
 language.onchange=()=>{uiLanguage=language.value;localStorage.setItem('cookingpup-language',uiLanguage);refreshLanguage();editing=false;render()};
 appearance.append(field('Тема оформления',theme),field('Язык интерфейса',language));
 const reminders=node('section','card settings-section');reminders.append(node('h3','','Уведомления'));
 const controls={};
 for(const [key,label] of Object.entries({menu:'Планирование меню',shopping:'Покупки и разморозка',cooking:'День готовки',expiry:'Сроки годности',version:'Новая версия'})){
  const check=input('checkbox',false);check.checked=state.features.reminders[key];controls[key]=check;reminders.append(field(label,check));
 }
 reminders.append(button('Сохранить уведомления',()=>mutate('/api/reminders',Object.fromEntries(Object.entries(controls).map(([key,check])=>[key,check.checked]))),'primary'));
 view.append(appearance,reminders,portableSettings());
 if(state.owner)view.append(button('Настройки ИИ',()=>openPage('settings'),'secondary'));
}

function portableSettings(){
 const box=node('details','card details');box.append(node('summary','','Перенос настроек кухни'));const text=node('textarea','field');text.rows=8;text.placeholder='JSON настроек';const cfg=state.features.settings;
 box.append(button('Экспортировать настройки',()=>{text.value=JSON.stringify(Object.fromEntries(['cook_days','meal_types','time','people','cooks','equipment'].map(key=>[key,cfg[key]]).filter(([,v])=>v!==undefined)),null,2);text.select()},'secondary'),text,button('Импортировать настройки',async()=>{try{const data=JSON.parse(text.value);if(confirm('Применить настройки кухни для будущих меню?')){delete data.budget;await mutate('/api/kitchen',data)}}catch(e){status.textContent='Некорректный JSON настроек'}},'primary'));return box;
}
function renderInventory(){
 view.append(node('h2','','Запасы'));const f=state.features;renderStockIdeas();
 view.append(node('h3','','Готовые порции · '+f.ready.reduce((s,r)=>s+r.portions,0)));
 for(const r of f.ready){const box=node('details','card details ready-card');const caption=node('div');caption.append(node('div','name',r.name),node('div','amount',r.date+' · '+mealLabels[r.meal]+' · '+r.portions+' порции'+(r.prepared?' · готово '+r.prepared:'')));const summary=node('summary');summary.append(caption);box.append(summary);const reservation=(state.plan.carryover||[]).find(c=>(c.sources||[{seed:c.source_seed,day:c.source_day,meal:c.source_meal}]).some(part=>part.seed===r.seed&&part.day===r.day&&part.meal===r.meal));if(reservation)box.append(node('p','note','В меню: '+dayLabels[reservation.day]+' · '+mealLabels[reservation.meal]));const storage=dropdown([['','Не указано'],['fridge','Холодильник'],['freezer','Морозилка']],r.storage||'');const planned=input('date',r.date);box.append(field('Хранение',storage),field('Съесть',planned),button('Перенести / сохранить',()=>mutate('/api/ready',{seed:r.seed,day:r.day,meal:r.meal,storage:storage.value,date:planned.value}),'quick'));box.append(button('Съели одну порцию',()=>mutate('/api/consume',{seed:r.seed,day:r.day,meal:r.meal,quantity:1}),'quick'),button('Съели все',()=>mutate('/api/consume',{seed:r.seed,day:r.day,meal:r.meal}),'quick'));view.append(box)}
 view.append(node('h3','','Продукты дома'));
 if(f.inventory.length)view.append(node('p','note',uiLanguage==='en'?'Set a batch quantity to 0 and save to remove it.':'Чтобы убрать партию, укажите 0 в поле количества и сохраните.'));
 const name=node('select','field'),quantity=input('number',''),unit=node('p','note',''),search=input('search','','Найти продукт');const location=dropdown([['','Не указано'],['fridge','Холодильник'],['freezer','Морозилка'],['pantry','Шкаф']],'');const expires=input('date','');quantity.min=0;quantity.max=100000;quantity.step='any';
 const updateFields=()=>{const product=f.ingredient_catalog.find(p=>p.name===name.value);unit.textContent=product?product.unit:'';quantity.value='';location.value='';expires.value='';save.disabled=!product};
 const fill=(selected='')=>{name.replaceChildren();const blank=node('option','','Выберите продукт');blank.value='';name.append(blank);const groups=new Map();for(const product of f.ingredient_catalog){const query=search.value.toLowerCase().replaceAll('ё','е').trim();if(query&&![product.name,...(product.aliases||[])].some(label=>label.toLowerCase().replaceAll('ё','е').includes(query)))continue;if(!groups.has(product.category)){const g=node('optgroup');g.label=product.category;groups.set(product.category,g);name.append(g)}const o=node('option','',productLabel(product.name));o.value=product.name;groups.get(product.category).append(o)}name.value=selected;updateFields()};
 const save=button('Добавить партию',()=>{const product=f.ingredient_catalog.find(p=>p.name===name.value);if(product&&quantity.value!=='')mutate('/api/inventory/lot',{name:product.name,quantity:Number(quantity.value),location:location.value,expires:expires.value})},'primary');
 search.oninput=()=>fill(name.value);name.onchange=updateFields;
 for(const item of f.inventory){
  const box=node('details','card details');
  box.append(node('summary','',productLabel(item.name)+' · '+item.quantity+' '+item.unit));
  if(item.available<item.quantity)box.append(node('p','error','Доступно для меню: '+item.available+' '+item.unit));
  for(const lot of item.lots||[]){
   const qty=input('number',lot.quantity),where=dropdown([['','Не указано'],['fridge','Холодильник'],['freezer','Морозилка'],['pantry','Шкаф']],lot.location),until=input('date',lot.expires);
   qty.min=0;qty.max=100000;qty.step='any';qty.required=true;
   const group=node('div','step');
   group.append(node('p',lot.expired?'error':'note',(lot.expired?'Срок истёк · ':'')+'Партия от '+lot.received),field('Количество, '+lot.unit,qty),field('Хранение',where),field('Годен до',until),button('Сохранить партию',()=>{
    if(qty.reportValidity())mutate('/api/inventory/lot',{id:lot.id,name:item.name,quantity:qty.valueAsNumber,location:where.value,expires:until.value});
   },'quick'));
   box.append(group);
  }
  view.append(box);
 }
 const minimum=node('details','card details');minimum.append(node('summary','','Постоянный запас'));const product=dropdown(f.ingredient_catalog.map(p=>[p.name,productLabel(p.name)]),f.ingredient_catalog[0]?.name),minQty=input('number',0),store=input('text','','Магазин');minQty.min=0;minQty.step='any';minimum.append(field('Продукт',product),field('Минимальное количество (г, мл или шт)',minQty),field('Магазин',store),button('Сохранить минимум',()=>mutate('/api/inventory/minimum',{name:product.value,quantity:Number(minQty.value),store:store.value}),'secondary'));for(const rule of f.stock_minimum||[]){const c=card(productLabel(rule.name),rule.quantity+' '+rule.unit+' · докупить '+rule.buy+' '+rule.unit+(rule.store?' · '+rule.store:''));c.append(button('Удалить',()=>mutate('/api/inventory/minimum',{name:rule.name,quantity:0}),'quick'));minimum.append(c)}minimum.append(button('Пополнить минимальные запасы',()=>mutate('/api/inventory/topups',{}),'primary'));view.append(minimum);
 fill(); view.append(node('h3','','Добавить продукт'),field('Поиск по каталогу',search),field('Продукт',name),field('Количество',quantity),unit,field('Хранение',location),field('Годен до',expires),node('p','note','Каждая партия хранится отдельно, с собственным сроком и местом хранения.'),save)
}
function renderStockIdeas(){
 const section=node('details','card details');section.open=stockIdeas!==null;section.append(node('summary','','Что приготовить из запасов?'));
 const count=dropdown([[3,'3 варианта'],[5,'5 вариантов'],[8,'8 вариантов']],stockIdeaFilters.count??5);
 const people=input('number',stockIdeaFilters.people??state.features.settings.people);
 const budget=input('number',stockIdeaFilters.budget??'','Без ограничения'),minutes=input('number',stockIdeaFilters.minutes??'','Без ограничения');
 people.min=1;people.max=12;people.required=true;budget.min=0;budget.max=state.features.settings.max_budget;minutes.min=1;
 const search=button('Подобрать с минимальной закупкой',async()=>{
  if(![people,budget,minutes].every(x=>x.reportValidity()))return;
  search.disabled=true;
  try{
   const filters={count:count.value,people:people.value,budget:budget.value,minutes:minutes.value};
   const params=new URLSearchParams(Object.entries(filters).filter(([,value])=>value!==''));
   stockIdeas=await api('/api/stock-ideas?'+params);
   stockIdeaFilters=filters;
   status.textContent='';
   editing=false;
   render();
  }catch(e){status.textContent=e.message}
  finally{search.disabled=false}
 },'primary');
 section.append(field('Количество вариантов',count),field('Порции',people),field('Максимальный расход, ₽',budget),field('Максимальное время, мин',minutes),node('p','note','Учитываются свободные запасы после резервирования недельного меню.'),search);
 const aiStatus=node('p','note');
 aiStatus.setAttribute('role','status');
 const aiButton=button('Попросить ИИ придумать новые блюда из запасов',async()=>{
  if(ideasBusy)return;
  ideasBusy=true;
  aiButton.disabled=true;
  aiStatus.textContent=uiLanguage==='en'?'Looking for ideas…':'Подбираем идеи…';
  try{
   const result=await api('/api/ideas',{stock:true});
   aiIdeas=result.ideas||[];
   aiStatus.textContent=aiIdeas.length?'':result.text;
   if(aiIdeas.length)await openPage('recipes');
  }catch(e){aiStatus.textContent=e.message}
  finally{ideasBusy=false;aiButton.disabled=false}
 },'secondary');
 section.append(aiButton,aiStatus);
 const ideas=stockIdeas??[];
 if(stockIdeas&&!ideas.length)section.append(node('p','note',uiLanguage==='en'?'No recipes match the available stock and filters.':'По свободным запасам и выбранным условиям подходящих блюд нет.'));
 const selected=new Set();
 for(const row of ideas){
  const d=node('details','card details'),summary=node('summary'),label=node('span');
  const shoppingLabel=row.missing_count
   ? (uiLanguage==='en'?'Products to buy: ':'Докупить продуктов: ')+row.missing_count
   : uiLanguage==='en'?'No shopping needed':'Без покупок';
  label.append(node('span','',row.name),node('small','stock-idea-note',shoppingLabel));
  summary.append(photo(row.name,row.photo),label);
  d.append(summary,node('p','note',row.people+' порций · '+row.minutes+' мин · из запасов '+Math.round(row.coverage*100)+'% · докупить '+row.cost.toFixed(0)+' ₽'+(row.unknown?' · некоторые цены неизвестны':'')));
  const cb=input('checkbox',false);cb.onchange=()=>{if(cb.checked)selected.add(row.name);else selected.delete(row.name)};
  d.append(field('Выбрать блюдо',cb));
  for(const item of row.items)d.append(node('p','note',productLabel(item.name)+' — нужно '+item.needed+' '+item.unit+' · есть '+item.have+' · купить '+item.buy+' '+item.unit));
  for(const [duration,text] of row.steps)d.append(node('p','step',duration+' · '+text));
  section.append(d);
 }
 if(ideas.length){const action=async(kind)=>{if(!selected.size){status.textContent='Выберите блюда';return}if(kind==='cook'&&!confirm('Подтвердить готовку и списать продукты?'))return;const names=[...selected].sort(),key=JSON.stringify([kind,names,ideas[0].people]);if(!pendingStockRequests.has(key))pendingStockRequests.set(key,crypto.randomUUID());if(await mutate('/api/stock/action',{action:kind,names,people:ideas[0].people,request_id:pendingStockRequests.get(key)}))pendingStockRequests.delete(key)};section.append(button('Добавить недостающее в покупки',()=>action('shop'),'secondary'),button('Приготовлено — списать продукты',()=>action('cook'),'primary'))}
 for(const row of state.features.spontaneous||[]){const c=card(row.recipe,row.portions+' готовых порций вне меню');c.append(button('Съели',()=>mutate('/api/stock/consume',{id:row.id}),'quick'));section.append(c)}view.append(section);
}
function renderIdeaIngredients(box,idea){
 if(idea.stock){
  for(const item of idea.stock){
   const quantity=value=>Number(value.toFixed(2))+' '+item.unit;
   const parts=uiLanguage==='en'?['From stock','To buy']:['Из запасов','Докупить'];
   box.append(node('p','note',item.name+' · '+parts[0]+' '+quantity(item.have)+' · '+parts[1]+' '+quantity(item.missing)));
  }
 }else{
  for(const item of idea.ingredients)box.append(node('p','note',productLabel(item.name)+' · '+item.qty+' '+item.unit));
 }
}
function recipeEditor(recipe=null){
 const panel=node('details','card details');panel.append(node('summary','',recipe?'Изменить рецепт':'Добавить свой рецепт'));
 const name=input('text',recipe?.name||'','Название блюда');name.maxLength=100;name.readOnly=!!recipe;
 const ingredientBox=node('div'),stepBox=node('div');const ingredients=[],steps=[];
 function addIngredient(product='',quantity='',unit='г'){if(ingredients.length>=12)return;const row=node('div','step');const n=input('text',productLabel(product),'Название продукта'),q=input('number',quantity),u=dropdown([['г','г'],['мл','мл'],['шт','шт']],unit);q.min=0;q.max=2000;q.step='any';n.onchange=()=>{const found=state.features.ingredient_catalog.find(p=>p.name.toLowerCase()===n.value.toLowerCase());if(found)u.value=found.unit};const entry={n,q,u,row};ingredients.push(entry);row.append(field('Продукт',n),field('Количество на 2 порции',q),field('Единица',u),button('Убрать ингредиент',()=>{ingredients.splice(ingredients.indexOf(entry),1);row.remove()},'quick'));ingredientBox.append(row)}
 function addStep(text='',minutes=10){if(steps.length>=6)return;const row=node('div','step'),t=input('text',text,'Описание шага'),m=input('number',minutes);m.min=1;m.max=180;const entry={t,m,row};steps.push(entry);row.append(field('Действие',t),field('Минуты',m),button('Убрать шаг',()=>{steps.splice(steps.indexOf(entry),1);row.remove()},'quick'));stepBox.append(row)}
 if(recipe){for(const [product,[qty,unit]] of Object.entries(recipe.ingredients))addIngredient(product,qty,unit);for(const [time,text] of recipe.steps)addStep(text,Number(time.match(/\d+/)?.[0]||10))}else{addIngredient();addStep()}
 panel.append(field('Название',name),node('h4','','Ингредиенты на 2 порции'),ingredientBox,button('Добавить ингредиент',()=>addIngredient(),'quick'),node('h4','','Приготовление'),stepBox,button('Добавить шаг',()=>addStep(),'quick'),button('Сохранить рецепт',async()=>{if(await mutate('/api/recipes',{name:name.value,editing:!!recipe,ingredients:ingredients.map(row=>({name:row.n.value,qty:Number(row.q.value),unit:row.u.value})),steps:steps.map(row=>({text:row.t.value,minutes:Number(row.m.value)}))})){catalog=await api('/api/catalog');render()}},'primary'));return panel;
}
async function uploadRecipePhoto(recipe,file){
 if(!file)return;
 try{const img=new Image(),url=URL.createObjectURL(file);try{await new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=reject;img.src=url});const scale=Math.min(1,800/Math.max(img.naturalWidth,img.naturalHeight));const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(img.naturalWidth*scale));canvas.height=Math.max(1,Math.round(img.naturalHeight*scale));canvas.getContext('2d').drawImage(img,0,0,canvas.width,canvas.height);const encoded=canvas.toDataURL('image/jpeg',.76).split(',')[1];if(await mutate('/api/recipe/photo',{name:recipe.name,mime:'image/jpeg',image:encoded})){catalog=await api('/api/catalog');render()}}finally{URL.revokeObjectURL(url)}}catch(e){status.textContent='Не удалось загрузить фото'}
}
function renderRecipes(){
 view.append(node('h2','','База рецептов'),node('p','note',catalog.length+' рецептов'),recipeEditor());for(const idea of aiIdeas){const box=node('details','card details');box.append(node('summary','',idea.name),node('p','note',idea.description));renderIdeaIngredients(box,idea);for(const step of idea.steps)box.append(node('p','note',step.minutes+' мин · '+step.text));box.append(button('Добавить рецепт (подтвердить продукты)',async()=>{if(confirm('Подтвердить ингредиенты и добавить рецепт?')&&await mutate('/api/recipes',idea)){aiIdeas=aiIdeas.filter(x=>x.name!==idea.name);catalog=await api('/api/catalog');render()}},'primary'));view.append(box)}const search=input('search',catalogSearch,'Найти блюдо'),ingredient=dropdown([['','Все продукты'],...state.features.ingredient_catalog.map(p=>[p.name,productLabel(p.name)])],''),minutes=input('number','','Без ограничения'),cost=input('number','','Без ограничения');minutes.min=0;cost.min=0;
 const showExcluded=input('checkbox',false),favorites=input('checkbox',false);showExcluded.className='check';favorites.className='check';const list=node('div');view.append(search,field('Продукт',ingredient),field('Не дольше, мин',minutes),field('Закупка до, ₽',cost),field('Только избранные',favorites),field('Показать исключённые рецепты',showExcluded),list);
 function fill(){catalogSearch=search.value;list.replaceChildren();for(const r of catalog.filter(r=>(r.allowed||showExcluded.checked)&&(!favorites.checked||r.favorite)&&r.name.toLowerCase().includes(catalogSearch.toLowerCase())&&(!ingredient.value||ingredient.value in r.ingredients)&&(!minutes.value||r.minutes<=Number(minutes.value))&&(!cost.value||r.estimated_cost!==null&&r.estimated_cost<=Number(cost.value)))){const d=node('details','card details recipe-card');const summary=node('summary');summary.append(photo(r.name,r.photo),node('span','',r.name+(r.favorite?' ♥':'')));const large=photo(r.name,r.photo);large.classList.add('recipe-hero');if(large.tagName==='IMG')large.alt=r.name;d.append(summary,large,node('p','note',(r.allowed?'Доступно для меню':'Исключено настройками кухни')+' · '+r.minutes+' мин · оценка закупки '+(r.estimated_cost===null?'неизвестна':Math.round(r.estimated_cost)+' ₽')));d.append(button(r.favorite?'Убрать из избранного':'В избранное',async()=>{if(await mutate('/api/recipe/favorite',{name:r.name,favorite:!r.favorite})){catalog=await api('/api/catalog');render()}},'quick'));const ul=node('ul','ingredients');for(const [product,[qty,unit]] of Object.entries(r.ingredients))ul.append(node('li','',productLabel(product)+' — '+qty+' '+unit));d.append(ul);for(const [duration,text] of r.steps)d.append(node('p','note',duration+' · '+text));if(r.custom){d.append(recipeEditor(r));const file=input('file','');file.accept='image/jpeg,image/png,image/webp';file.onchange=()=>uploadRecipePhoto(r,file.files[0]);d.append(field('Фотография блюда',file))}const me=r.ratings.find(a=>a.user===state.features.uid);const rate=dropdown([['1','1 — не понравилось'],['2','2'],['3','3'],['4','4'],['5','5 — любимое']],me?.score??5),comment=input('text',me?.comment||'','Комментарий');d.append(field('Моя оценка',rate),comment,button('Сохранить оценку',async()=>{if(await mutate('/api/rating',{name:r.name,score:Number(rate.value),comment:comment.value})){catalog=await api('/api/catalog');render()}}));for(const a of r.ratings){const person=state.features.preferences.find(x=>x.id===a.user);d.append(node('p','note',(person?.name||'Участник')+' · '+a.score+'/5 '+a.comment))}list.append(d)}if(!list.children.length)list.append(node('p','note','Подходящие рецепты не найдены'))}
 for(const control of [search,ingredient,minutes,cost,showExcluded,favorites])control.oninput=fill;fill();
}
function renderDrafts(){
 for(const draft of state.drafts||[]){
  const plan=draft.plan,section=node('details','card details');section.append(node('summary','',(draft.confirmed?'✅ Подтверждено':'Черновик')+' · '+plan.week_start));
  for(const [i,day] of plan.days.entries()){const carried=(plan.carryover||[]).filter(r=>r.day===i).map(r=>mealLabels[r.meal]);section.append(card(day.day,mealEntries(day).map(([label,name])=>label+': '+name).join(' · ')+(carried.length?' · из морозилки: '+carried.join(', '):'')))}
  if(plan.estimated_cost!==undefined)section.append(node('p','note','Оценка покупок: '+Math.round(plan.estimated_cost)+' ₽ из '+plan.budget_limit+' ₽'));section.append(node('h4','','Продукты на неделю'));for(const [name,quantity] of plan.shopping)section.append(node('p','note',productLabel(name)+' — '+quantity));
  if(!draft.confirmed&&plan.week_start===state.weeks[1])section.append(button('Подтвердить следующую неделю',()=>mutate('/api/week/confirm',{week_start:plan.week_start,seed:plan.seed}),'primary'));
  view.append(section);
 }
}
const SKIP_MEAL='Пропустить приём пищи';
function mealEditor(){
 const plan=state.plan,box=node('details','card details');box.append(node('summary','','Изменить отдельный приём пищи'));
 const positions=[];for(let day=0;day<7;day++)for(const meal of Object.keys(mealLabels)){const session=plan.cook_days.findIndex((start,i)=>(day-start+7)%7<((plan.cook_days[(i+1)%plan.cook_days.length]-start+7)%7||7));if(!state.features.finished.includes(session)&&!(state.features.started||[]).includes(session)&&!(plan.carryover||[]).some(r=>r.day===day&&r.meal===meal))positions.push([day+':'+meal,dayLabels[day]+' · '+mealLabels[meal]+' · '+(plan.days[day][meal]||SKIP_MEAL)])}
 if(!positions.length){box.append(node('p','note','Все приёмы уже приготовлены или зарезервированы. Готовые порции можно перенести в запасах.'));return box;}
 const from=dropdown(positions,positions[0][0]),to=dropdown(positions,positions[positions.length-1][0]),recipe=node('select','field');
 const parse=value=>{const [day,meal]=value.split(':');return {day:Number(day),meal}};
 const edit=(action,extra={})=>mutate('/api/meal/edit',{seed:plan.seed,revision:plan.revision||0,...parse(from.value),action,...extra});
 box.ontoggle=async()=>{if(box.open&&!recipe.options.length){try{catalog=await api('/api/catalog');for(const r of catalog.filter(r=>r.allowed&&!r.previous_week)){const option=node('option','',r.name);option.value=r.name;recipe.append(option)}}catch(e){status.textContent=e.message}}};
 box.append(field('Приём пищи',from),field('Новое блюдо',recipe),button('Заменить только этот приём',()=>{if(recipe.value)edit('replace',{name:recipe.value})},'primary'),field('Поменять местами с',to),button('Поменять местами',()=>edit('swap',{other:parse(to.value)}),'secondary'),button('Пропустить приём пищи',()=>edit('skip'),'secondary'));return box;
}
const oldMenu=renderMenu;
renderMenu=function(){renderDrafts();oldMenu();view.append(mealEditor());const current=[...new Set(state.plan.days.flatMap(d=>mealNames(d)))].filter(name=>name!==SKIP_MEAL);const box=node('details','card details');box.append(node('summary','','Заменить блюдо'));const from=dropdown(current.map(v=>[v,v]),current[0]);const target=node('select','field');const loadOptions=async()=>{catalog=await api('/api/catalog');target.replaceChildren();for(const r of catalog.filter(r=>r.allowed&&!r.previous_week&&!current.includes(r.name))){const o=node('option','',r.name);o.value=r.name;target.append(o)}};box.ontoggle=()=>{if(box.open&&target.options.length===0)loadOptions().catch(e=>status.textContent=e.message)};box.append(field('Какое блюдо',from),field('На какое заменить',target),button('Заменить во всех приёмах пищи',()=>{if(target.value)mutate('/api/replace',{old:from.value,new:target.value})},'primary'));view.append(box);if(aiIdeas.length){const ideasSection=node('section');ideasSection.append(node('h3','','Новые рецепты для согласования'));for(const idea of aiIdeas){const d=node('details','card details');d.append(node('summary','',idea.name),photo(idea.name,idea.photo),node('p','note',idea.description));renderIdeaIngredients(d,idea);for(const s of idea.steps)d.append(node('p','note',s.minutes+' мин. · '+s.text));d.append(button('Отклонить',async()=>{if(await mutate('/api/ideas/reject',{name:idea.name})){aiIdeas=aiIdeas.filter(x=>x.name!==idea.name);render()}},'quick'));d.append(button('Одобрить и сохранить рецепт',async()=>{if(await mutate('/api/recipes',idea)){aiIdeas=aiIdeas.filter(x=>x.name!==idea.name);render()}},'primary'));ideasSection.append(d)}const anchor=view.querySelector('.ideas');if(anchor)anchor.after(ideasSection);else view.append(ideasSection)} const section=node('section');section.append(node('h2','','Как приготовить блюда недели'),node('p','note','Количество специй в инструкции указано примерно на 2 порции; умножайте его пропорционально фактическому весу продуктов.'));for(const name of current){const detail=node('details','card details');detail.dataset.recipe=name;detail.append(node('summary','',name));const carried=(state.plan.carryover||[]).filter(r=>r.name===name);if(carried.length)detail.append(node('p','note','Готовые порции из морозилки: '+carried.length*state.plan.people));const batches=state.plan.sessions.flatMap(session=>session.dishes.filter(dish=>dish.name===name).map(dish=>({day:session.day,dish})));for(const {day,dish} of batches){detail.append(node('h4','',day+' · '+dish.portions+' порций'));for(const ingredient of dish.ingredients)detail.append(node('p','note',ingredient));for(const step of dish.steps)detail.append(node('p','step',step.duration+' · '+step.text))}section.append(detail)}view.append(section)}
const shoppingPrices=new WeakMap();
function showShoppingPrice(details,row){
 const note=node('p','note');
 note.hidden=true;
 details.append(note);
 details.addEventListener('toggle',async()=>{
  if(!details.open)return;
  const snapshot=state;
  if(!shoppingPrices.has(snapshot)){
   shoppingPrices.set(snapshot,api('/api/shopping/prices').catch(error=>{
    shoppingPrices.delete(snapshot);
    throw error;
   }));
  }
  try{
   const observed=(await shoppingPrices.get(snapshot))[row.name];
   if(!details.isConnected||state!==snapshot||!observed)return;
   const factor=row.unit==='шт'?1:1000;
   note.textContent='Средняя цена: '+Math.round(observed.average*factor)+' '+snapshot.features.settings.currency+' / '+(row.unit==='шт'?'шт.':row.unit==='г'?'кг':'л')+(observed.last_purchase?' · последняя покупка '+observed.last_purchase.slice(0,10):'');
   note.hidden=false;
  }catch(error){if(details.isConnected&&details.open)status.textContent=error.message}
 });
}
renderShop=function(){const f=state.features;const total=f.purchases.reduce((s,r)=>s+r.cost,0);const unknown=f.purchases.filter(r=>r.unknown).length;view.append(node('h2','','Покупки'),card('Оценка закупки',total.toFixed(0)+' ₽ / '+(state.plan.budget_limit??f.settings.budget)+' ₽'),node('p','note','Оценка учитывает остатки, ваши цены и справочные цены продуктов. Фактические цены могут отличаться.'));if(unknown)view.append(node('p','error','Цены неизвестны для '+unknown+' позиций; итог неполный.'));const categories=new Map(f.ingredient_catalog.map(p=>[p.name,p.category]));const visible=f.purchases.filter(r=>r.buy>0||r.bought);const sorted=[...visible].sort((a,b)=>(categories.get(a.name)||'').localeCompare(categories.get(b.name)||'','ru')||a.name.localeCompare(b.name,'ru'));let category='';for(const r of sorted){const next=categories.get(r.name)||'Другие продукты';if(category!==next){category=next;view.append(node('h3','',category))}const d=node('details','card details');const summary=node('summary','shopping-summary');summary.append(node('span','summary-label',`${productLabel(r.name)} · ${r.buy} ${r.unit}`));const tick=node('button','check'+(r.bought?' done':''),r.bought?'✓':'+');tick.onclick=e=>{e.preventDefault();e.stopPropagation();mutate('/api/shop',{id:r.id,bought:!r.bought,seed:state.plan.seed,revision:state.plan.revision||0})};summary.append(tick);d.append(summary,node('p','note',`Нужно ${r.need} ${r.unit} · есть ${r.have} ${r.unit}`));for(const session of r.sessions||[])d.append(node('p','note',session.day+' · нужно '+session.need+' '+r.unit+' · докупить '+session.missing+' '+r.unit));if(r.size)d.append(node('p','note',`${r.packs} упаковок · остаток ${Math.max(0,r.buy-Math.max(0,r.need-r.have))} ${r.unit} · ${r.cost.toFixed(0)} ₽${r.estimated?' · оценка':''}`));else if(r.unknown)d.append(node('p','note','Укажите цену'));else if(r.estimated)d.append(node('p','note','Ориентировочная стоимость '+r.cost.toFixed(0)+' ₽'));const actualQuantity=input('number',r.buy||''),actualPrice=input('number',r.cost||'');const learn=input('checkbox',false);learn.checked=true;showShoppingPrice(d,r);const storage=dropdown([['','Не указано'],['fridge','Холодильник'],['freezer','Морозилка'],['pantry','Шкаф']],'');const expiry=input('date','');actualQuantity.min=0;actualQuantity.step='any';actualPrice.min=0;actualPrice.step='0.01';d.append(field('Куплено, '+r.unit,actualQuantity),field('Стоимость покупки, ₽',actualPrice),field('Запомнить цену',learn),field('Хранение',storage),field('Годен до',expiry),button('Добавить купленное в запасы',()=>mutate('/api/receive/partial',{seed:state.plan.seed,revision:state.plan.revision||0,id:r.id,quantity:Number(actualQuantity.value),cost:Number(actualPrice.value),learn_price:learn.checked,location:storage.value,expires:expiry.value,request_id:crypto.randomUUID()}),'primary'));const size=input('number',r.size||''),price=input('number',r.price||'');size.min=0;price.min=0;size.max=100000;price.max=100000;price.step='0.01';d.append(field('Размер упаковки, '+r.unit,size),field('Цена упаковки, ₽',price),button('Сохранить упаковку',()=>{if(!size.checkValidity()||!price.checkValidity()||Number(size.value)<0||Number(price.value)<0){status.textContent='Размер и цена упаковки не могут быть отрицательными';return}mutate('/api/packaging',{name:r.name,size:Number(size.value),price:Number(price.value)})}),button('Добавить этот размер как альтернативу',()=>mutate('/api/packaging',{name:r.name,size:Number(size.value),price:Number(price.value),alternative:true}),'quick'),button(r.bought?'Снять отметку':'Отметить купленным',()=>mutate('/api/shop',{id:r.id,bought:!r.bought,seed:state.plan.seed,revision:state.plan.revision||0}),'primary'));view.append(d)}view.append(node('h3','','Дополнительные покупки'));const extra=dropdown(f.ingredient_catalog.map(p=>[p.name,productLabel(p.name)]),f.ingredient_catalog[0]?.name);const extraQty=input('number','');extraQty.min=0;extraQty.step='any';view.append(extra,field('Количество в единицах каталога',extraQty),button('Добавить',()=>mutate('/api/shop/extra',{name:extra.value,quantity:Number(extraQty.value)}),'quick'));for(const r of f.extra_purchases||[]){const d=card(productLabel(r.name),r.quantity+' '+r.unit);d.append(button(r.bought?'✓ Куплено':'Отметить',()=>mutate('/api/shop/extra',{...r,bought:!r.bought}),'quick'),button('Удалить',()=>mutate('/api/shop/extra',{...r,quantity:0}),'quick'));view.append(d)}view.append(button('Скопировать список',async()=>{const text=[...visible.filter(r=>!r.bought).map(r=>productLabel(r.name)+' — '+r.buy+' '+r.unit),...(f.extra_purchases||[]).filter(r=>!r.bought).map(r=>productLabel(r.name)+' — '+r.quantity+' '+r.unit)].join('\n');try{await navigator.clipboard.writeText(text);status.textContent='Список скопирован'}catch(e){status.textContent='Копирование недоступно'}}));view.append(button('Перенести отмеченные покупки в запасы',()=>mutate('/api/receive',{}),'primary'));const cost=input('number',f.actual_cost);view.append(field('Фактические расходы, ₽',cost),button('Сохранить расходы',()=>mutate('/api/cost',{amount:Number(cost.value)})))};
function timerKey(task){return 'kitchen-timer:'+state.plan.seed+':'+task}
function timerButton(task,minutes){const b=button('⏱ '+minutes+' мин.',async()=>{const key=timerKey(task),running=!!localStorage.getItem(key);try{const next=await api('/api/cook/timer',{seed:state.plan.seed,task,minutes:running?0:minutes});state=next;if(running)localStorage.removeItem(key);else localStorage.setItem(key,String(Date.now()+minutes*60000));status.textContent='';showSaveNotice(...(running?['Таймер остановлен','Timer stopped']:['Таймер запущен','Timer started']));update()}catch(e){status.textContent=e.message}},'quick');function update(){const end=Number(localStorage.getItem(timerKey(task)));if(end){const seconds=Math.max(0,Math.ceil((end-Date.now())/1000));b.textContent=seconds?`⏱ ${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,'0')}`:'⏰ Готово';if(!seconds&&!timers[task]){timers[task]=true;tg?.HapticFeedback?.notificationOccurred('success')}}else b.textContent='⏱ '+minutes+' мин.'}update();const id=setInterval(()=>{if(!b.isConnected){clearInterval(id);return}update()},1000);return b}
renderCook=function(){const f=state.features;view.append(node('h2','','Режим готовки'),node('p','note','Пропорции специй и маринада в инструкции указаны на 2 порции. Пересчитайте по фактическому весу.'));for(let index=0;index<state.plan.sessions.length;index++){const s=state.plan.sessions[index];view.append(card(s.day+' · '+f.settings.time,(s.cook_portions??s.portions)+' порций приготовить'),node('p','note',s.prep),node('p','note',s.parallel));if(!f.finished.includes(index))view.append(button((f.started||[]).includes(index)?'Готовка начата':'Начать готовку',()=>mutate('/api/cook/start',{seed:state.plan.seed,revision:state.plan.revision||0,session:index}),'secondary'));const schedule=node('details','card details');schedule.append(node('summary','','Параллельное расписание'));for(const task of f.schedules?.[index]||[]){const person=f.preferences[task.worker]?.name||'Готовящий '+(task.worker+1);schedule.append(card(task.start+'–'+task.end+' мин · '+person,task.dish+' · шаг '+(task.step+1)+(task.passive?' · ожидание':'')+(task.equipment.length?' · '+task.equipment.join(', '):'')))}view.append(schedule);for(const d of s.dishes){const box=node('div','card details');box.append(node('h3','',d.name));for(const i of d.ingredients)box.append(node('p','note',productLabel(i)));d.steps.forEach((step,i)=>{const task=`${index}:${d.name}:${i}`,saved=f.progress.find(x=>x.task===task),row=node('div','step');row.append(node('strong','',`${i+1}. ${step.duration}`),node('p','',step.text));const assign=dropdown([['','Кто готовит?'],...f.preferences.map(p=>[p.name,productLabel(p.name)])],saved?.assignee||'');assign.onchange=()=>mutate('/api/progress',{seed:state.plan.seed,revision:state.plan.revision||0,task,done:!!saved?.done,assignee:assign.value});row.append(assign,timerButton(task,Number(step.duration.match(/\d+/)?.[0]||10)),button(saved?.done?'✅ Готово · отменить':'Отметить выполненным',()=>mutate('/api/progress',{seed:state.plan.seed,revision:state.plan.revision||0,task,done:!saved?.done,assignee:assign.value}),'quick'));box.append(row)});view.append(box)}view.append(node('p','note',s.finish),button(f.finished.includes(index)?'✅ Готовка завершена':'Завершить готовку и списать продукты',()=>{if(!f.finished.includes(index)&&confirm('Списать ингредиенты этой готовки из запасов?'))mutate('/api/finish',{seed:state.plan.seed,revision:state.plan.revision||0,session:index})},'primary'))}};
const baseRender=render;
render=function(){if(!state?.features)return baseRender();if(['home','more','profile','app-settings','inventory','recipes','statistics'].includes(page)){view.replaceChildren();if(page==='home')renderHome();else if(page==='more')renderMore();else if(page==='profile')renderProfile();else if(page==='app-settings')renderAppSettings();else if(page==='inventory')renderInventory();else if(page==='statistics')renderStatistics();else renderRecipes();updateTabSelection();return}baseRender();if(page==='menu'){const meals=[...view.querySelectorAll('.meal')];for(const meal of meals){const carried=(state.plan.carryover||[]).find(r=>r.day===Number(meal.dataset.day)&&r.meal===meal.dataset.meal);if(carried)meal.append(node('span','chip','Из морозилки')); const name=meal.querySelector('strong')?.textContent;if(name){meal.prepend(photo(name));const open=()=>{const detail=[...view.querySelectorAll('details[data-recipe]')].find(x=>x.dataset.recipe===name);if(detail){detail.open=true;detail.scrollIntoView({behavior:'smooth',block:'start'})}};meal.onclick=open;meal.tabIndex=0;meal.setAttribute('role','button');meal.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();open()}}}}}};

if(state)render();

function showMenuChoices(choices){
 const box=node('div','card');box.append(node('h3','','Варианты меню'));const labels={economy:'Экономный',stock:'Из запасов',ordinary:'Сбалансированный'};
 for(const plan of choices){const details=node('details','card details');details.append(node('summary','',labels[plan.mode]+' · '+Math.round(plan.estimated_cost)+' ₽'));for(const day of plan.days)details.append(node('p','note',day.day+' · '+mealNames(day).join(' / ')));const shopping=node('details','card details');shopping.append(node('summary','','Продукты на неделю'));for(const [name,quantity] of plan.shopping)shopping.append(node('p','note',productLabel(name)+' · '+quantity));details.append(shopping);details.append(button('Выбрать меню',()=>mutate('/api/menu/choose',{seed:plan.seed}),'primary'));box.append(details)}view.prepend(box)
}

refreshLanguage();
