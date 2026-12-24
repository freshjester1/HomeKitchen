import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import assert from 'node:assert/strict';

const fixture=spawn('python',['-u','tests/ui_fixture.py'],{stdio:['ignore','pipe','inherit']});
let browser;
try {
  const lines=createInterface({input:fixture.stdout});
  const config=await new Promise((resolve,reject)=>{
    const timer=setTimeout(()=>reject(new Error('Fixture did not start')),15000);
    lines.once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
    fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture exited '+code));});
  });
  browser=await chromium.launch({headless:true,executablePath:process.env.COOKINGPUP_TEST_BROWSER||undefined});
  for(const viewport of [{width:390,height:844},{width:1280,height:800}]){
    const page=await browser.newPage({viewport});
    const errors=[];page.on('pageerror',error=>errors.push(error.message));
    await page.route('https://telegram.org/**',route=>route.abort());
    await page.addInitScript(initData=>{window.Telegram={WebApp:{initData,ready(){},expand(){},HapticFeedback:{notificationOccurred(){}}}}},config.initData);
    await page.goto(config.origin);
    await page.locator('#view h2').first().waitFor();
    for(const section of ['menu','shop','more','inventory']){
      await page.locator(`[data-page="${section}"]`).click();
      await page.locator('#view h2').first().waitFor();
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),`${section} overflows ${viewport.width}`);
    }
    await page.getByText('Что приготовить из запасов?',{exact:true}).click();
    await page.getByText('Подобрать с минимальной закупкой',{exact:true}).click();
    await page.getByText('Добавить недостающее в покупки',{exact:true}).waitFor();
    assert(await page.locator('.stock-idea-note').count()>0);
    await page.getByRole('spinbutton',{name:'Максимальное время, мин'}).fill('1');
    await page.getByRole('button',{name:'Подобрать с минимальной закупкой'}).click();
    await page.getByText('По свободным запасам и выбранным условиям подходящих блюд нет.').waitFor();
    assert.equal(await page.getByRole('spinbutton',{name:'Максимальное время, мин'}).inputValue(),'1');
    let priceRequests=0;
    await page.route('**/api/shopping/prices',route=>{priceRequests++;return route.fulfill({json:{}})});
    await page.locator('[data-page="shop"]').click();
    const purchase=page.locator('summary.shopping-summary');
    await purchase.first().waitFor();
    assert.equal(priceRequests,0);
    await Promise.all([page.waitForResponse('**/api/shopping/prices'),purchase.first().locator('.summary-label').click()]);
    await purchase.nth(1).locator('.summary-label').click();
    assert.equal(priceRequests,1);
    await page.locator('[data-page="inventory"]').click();
    await page.route('**/api/ideas',route=>route.fulfill({json:{ideas:[{
      name:'Рис с морковью из запасов',description:'Проверка подбора',ingredients:[{name:'Рис',qty:100,unit:'г'}],
      stock:[{name:'Рис',have:100,missing:0,unit:'г'},{name:'Морковь',have:0,missing:80,unit:'г'}],
      steps:[{minutes:10,text:'Отварить рис'}],
    }]}}));
    await page.getByRole('button',{name:'Попросить ИИ придумать новые блюда из запасов'}).click();
    await page.getByText('Рис с морковью из запасов',{exact:true}).click();
    await page.getByText('Морковь · Из запасов 0 г · Докупить 80 г',{exact:true}).waitFor();
    await page.locator('[data-page="home"]').click();
    const home=page.locator('.home-meal').first();
    await home.waitFor();
    const gap=await home.evaluate(box=>box.querySelector('.home-meal-copy').getBoundingClientRect().left-box.querySelector('.food-photo').getBoundingClientRect().right);
    assert(gap>=8&&gap<=16,`Inconsistent meal card spacing: ${gap}`);
    for(const entry of ['home','menu']){
      await page.locator(`[data-page="${entry}"]`).click();
      await page.getByRole('button',{name:'К плану готовки',exact:true}).click();
      await page.getByRole('heading',{name:'Режим готовки',exact:true}).waitFor();
      assert.equal(await page.locator(`[data-page="${entry}"]`).getAttribute('aria-current'),'page');
    }
    await page.locator('[data-page="more"]').click();
    await page.getByRole('button',{name:/Рецепты/}).click();
    assert.equal(await page.locator('[data-page="more"]').getAttribute('aria-current'),'page');
    const recipe=page.locator('.recipe-card').first();
    await recipe.locator('summary').click();
    const photo=await recipe.locator('.recipe-hero').boundingBox();
    const ingredients=await recipe.locator('.ingredients').boundingBox();
    assert(photo.width>=260&&Math.abs(photo.width-photo.height)<2&&ingredients.y>photo.y+photo.height);
    await page.locator('[data-page="more"]').click();
    await page.getByRole('button',{name:/Профили/}).click();
    assert.equal(await page.getByRole('heading',{name:'Исключить',exact:true}).count(),0);
    assert.equal(await page.getByText('Бюджет на неделю', {exact:false}).count(),0);
    const monday=await page.getByRole('checkbox',{name:'Понедельник',exact:true}).boundingBox();
    const tuesday=await page.getByRole('checkbox',{name:'Вторник',exact:true}).boundingBox();
    assert.equal(monday.y,tuesday.y);
    await page.getByText('Оборудование кухни',{exact:true}).click();
    await page.getByRole('checkbox',{name:'Микроволновка',exact:true}).check();
    await page.getByRole('button',{name:'Сохранить настройки кухни',exact:true}).click();
    const notice=page.locator('#save-notice .save-notice');
    await notice.filter({hasText:'Настройки кухни сохранены'}).waitFor();
    assert.equal(await notice.evaluate(box=>getComputedStyle(box).animationName),'save-notice');
    await notice.waitFor({state:'detached',timeout:5000});
    const kitchenRoute=route=>route.fulfill({status:400,json:{error:'Не удалось сохранить настройки'}});
    await page.route('**/api/kitchen',kitchenRoute);
    await page.getByRole('button',{name:'Сохранить настройки кухни',exact:true}).click();
    await page.locator('#status').filter({hasText:'Не удалось сохранить настройки'}).waitFor();
    assert.equal(await notice.count(),0);
    await page.unroute('**/api/kitchen',kitchenRoute);
    await page.getByRole('button',{name:'Настройки приложения',exact:true}).click();
    const theme=page.getByLabel('Тема оформления');
    await theme.selectOption('dark');assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');
    await page.emulateMedia({colorScheme:'dark'});await theme.selectOption('system');assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');
    await theme.selectOption('light');assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
    const language=page.getByLabel('Язык интерфейса');
    await language.selectOption('en');
    assert.match(await page.locator('h1').innerText(),/^HomeKitchen /);
    await page.getByLabel('Interface language').selectOption('ru');
    assert.match(await page.locator('h1').innerText(),/^Наша кухня /);
    await page.locator('[data-page="menu"]').click();
    assert.equal(await page.locator('[data-page="menu"]').getAttribute('aria-current'),'page');
    assert.equal(await page.locator('.tabs button').count(),5);
    await page.reload();
    assert.equal(await page.locator('html').getAttribute('data-theme'),'light');
    if(viewport.width===1280){
      await page.locator('[data-page="inventory"]').click();
      const rice=page.locator('details').filter({has:page.getByText('Рис · 2000 г',{exact:true})});
      await rice.locator('summary').click();
      assert.equal(await page.getByText('Отменить последнее ручное изменение',{exact:true}).count(),0);
      assert.equal(await rice.getByRole('button',{name:'Списать партию'}).count(),0);
      const quantity=rice.getByRole('spinbutton',{name:'Количество, г'});
      const save=rice.getByRole('button',{name:'Сохранить партию'});
      await quantity.fill('');
      await save.click();
      assert.equal(await quantity.evaluate(field=>field.validity.valueMissing),true);
      await quantity.fill('0');
      await save.click();
      await rice.waitFor({state:'detached'});
    }
    assert.deepEqual(errors,[]);
    await page.close();
  }
  console.log('Mobile and desktop browser flows passed');
} finally { await browser?.close();fixture.kill(); }
