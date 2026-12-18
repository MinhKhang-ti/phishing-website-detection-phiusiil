import {chromium} from 'playwright-core'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const python=process.env.DEMO_PYTHON || (process.platform==='win32'?'../.venv/Scripts/python.exe':'python')
const server=spawn(python,['../src/demo_server.py','--port','0','--temporary-history'],{windowsHide:true,stdio:['ignore','pipe','inherit']})
let browser
try {
  const url=await Promise.race([
    once(server.stdout,'data').then(([line])=>line.toString().match(/http:\/\/127\.0\.0\.1:\d+\//)[0]),
    once(server,'exit').then(()=>{throw Error('Server failed')})
  ])
  browser=await chromium.launch({channel:'chrome',headless:true})
  const page=await browser.newPage({viewport:{width:1440,height:1024}})
  page.setDefaultTimeout(5000)
  const errors=[]
  const submitted=[]
  const bodies=[]
  page.on('request',req=>{if(req.url()===url+'api/scan')bodies.push(req.postDataJSON())})
  page.on('pageerror', e=>errors.push(e.message))
  page.on('request',req=>{if(req.url()===url+'api/scan')submitted.push(req.postDataJSON().url)})
  page.on('request',req=>{if(!req.url().startsWith(url)&&!req.url().startsWith('blob:'))errors.push(req.url())})
  await page.goto(url)
  const capture=async name=>{
    await page.evaluate(()=>document.fonts.ready)
    await page.screenshot({path:'../data/demo/'+name+'.png',fullPage:true})
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  const click=id=>page.locator(id).click()
  const verdict=label=>page.getByText(label,{exact:true}).first().waitFor()
  mkdirSync('../data/demo',{recursive:true})
  await page.locator('#output').waitFor()
  const initial=await page.locator('#score').textContent()
  const initialLabel=await page.locator('#verdict').textContent()
  await capture('desktop')
  await click('#features')
  const report=await page.evaluate(async()=> (await (await fetch('/api/start')).json()).report)
  if(report.popularity)assert((await page.locator('#consensus').textContent()).includes(report.popularity.date))
  assert.equal(await page.locator('#modal tbody tr').count(),report.models.host.features+(report.scopes?0:3))
  await page.keyboard.press('Escape')
  if(report.infrastructure){
    await click('#preview')
    await page.getByText('So sánh hai phiên bản',{exact:true}).waitFor()
    await click('#close')
  }
  await click('.examples button:nth-of-type(2)')
  await page.locator('#output').waitFor()
  assert.equal(await page.locator('#url').inputValue(),'https://www.example.com/docs')
  assert.equal(submitted.at(-1),'https://www.example.com')
  if(report.scopes){
    await page.locator('#path-panel').waitFor()
    assert.deepEqual(bodies.at(-1).pathFeatures,[5,1,4,0,0,0,0,0,0,0,0,0,0,4,0,0,0,0])
    await click('#path-detail')
    await click('#close')
    await click('.examples button:nth-of-type(1)')
    await page.locator('#output').waitFor()
    assert.equal(bodies.at(-1).pathFeatures,null)
    assert(await page.locator('#path-panel').isHidden())
    await click('.examples button:nth-of-type(2)')
    await page.locator('#output').waitFor()
  }
  assert.equal(await page.locator('#score').textContent(),initial)
  assert.equal(await page.locator('#verdict').textContent(),initialLabel)
  await capture('path')
  await click('#reason')
  await page.locator('#modal').waitFor()
  await click('#close')
  const fullUrl='https://example.com/docs/index?arg=1#private'
  await page.locator('#url').fill(fullUrl)
  await click('#submit')
  await page.locator('#output').waitFor()
  assert.equal(await page.locator('#url').inputValue(),fullUrl)
  assert.equal(submitted.at(-1),'https://example.com')
  if(report.scopes){
    assert.deepEqual(bodies.at(-1),{url:'https://example.com',pathFeatures:[11,2,5,1,0,0,0,0,5,1,0,0,0,5,1,0,0,0]})
    const saved=await page.evaluate(async()=>{
      const [latest]=await (await fetch('/api/history')).json()
      return (await fetch('/api/history/'+latest.id)).text()
    })
    assert(!/docs\/index|arg=1|#private/.test(saved))
  }
  assert.equal(await page.locator('#score').textContent(),initial)
  assert.equal(await page.locator('#verdict').textContent(),initialLabel)
  await click('.examples button:nth-of-type(3)')
  await verdict('Nguy cơ cao')
  await click('#reason')
  await page.locator('#modal').getByText('example.org',{exact:true}).waitFor()
  await page.locator('#modal').getByText('secure-100098',{exact:true}).waitFor()
  await click('#close')
  assert.equal(await page.locator('#neighbors tr').count(),5)
  const file=page.waitForEvent('download')
  await click('#download')
  assert((await file).suggestedFilename().endsWith('.json'))
  await page.locator('#url').fill('javascript:alert(1)')
  await click('#submit')
  await page.locator('#error').waitFor()
  await page.locator('#url').fill('https://www.example.com/')
  await page.keyboard.press('Enter')
  await page.locator('#output').waitFor()
  assert.equal(await page.locator('#url').inputValue(),'https://www.example.com')
  await page.locator('#url').evaluate(el=>{
    el.value='https://www.tiktok.com/explore'
    el.dispatchEvent(new InputEvent('input',{inputType:'insertFromPaste',bubbles:true}))
  })
  assert.equal(await page.locator('#url').inputValue(),'https://www.tiktok.com/explore')
  await click('#submit')
  await page.locator('#output').waitFor()
  assert.equal(await page.locator('#url').inputValue(),'https://www.tiktok.com/explore')
  assert.equal(submitted.at(-1),'https://www.tiktok.com')
  if(report.scopes){
    assert.deepEqual(bodies.at(-1).pathFeatures,[8,1,7,0,0,0,0,0,0,0,0,0,0,7,0,0,0,0])
    assert(await page.locator('#path-panel').isVisible())
  }
  await capture('normalized')
  await page.locator('#url').fill('https://music.youtube.com/explore')
  await click('#submit')
  await page.locator('#output').waitFor()
  await page.locator('#path-panel').waitFor()
  await click('#reason')
  await page.locator('#modal').getByText('Trọng số miền cha',{exact:true}).waitFor()
  await page.locator('#modal').getByText('youtube.com',{exact:true}).waitFor()
  await click('#close')
  for(const [address,eligible] of [['docs.google.com',true],['sample.github.io',false],['sub.example.invalid',false]]){
    await page.locator('#url').fill(address)
    await click('#submit')
    await page.locator('#output').waitFor()
    await click('#reason')
    assert.equal(await page.locator('#modal').getByText('Thử nghiệm tách TF-IDF',{exact:true}).count(),Number(eligible))
    if(eligible){
      assert.equal(await page.locator('#verdict').textContent(),'Cần kiểm tra thêm')
      await page.locator('#modal').getByText('Điểm thử nghiệm · 1/3 ký tự',{exact:true}).waitFor()
      await page.locator('#modal').getByText('Điểm thử nghiệm · 30% ký tự',{exact:true}).waitFor()
      await page.locator('#modal').getByText('49,1 / 100',{exact:true}).waitFor()
    }
    await click('#close')
  }
  await page.locator('#url').fill('https://www.tiktok.com')
  await page.keyboard.press('Enter')
  await page.locator('#output').waitFor()
  assert.equal(bodies.at(-1).pathFeatures,null)
  assert(await page.locator('#path-panel').isHidden())
  if(report.popularity){
    await page.locator('#url').fill('https://abc.example.invalid/docs')
    await click('#submit')
    await page.locator('#output').waitFor()
    assert((await page.locator('#consensus').textContent()).includes('Chưa có hạng'))
    await click('#features')
    await page.locator('#modal').getByText('Chưa có hạng').waitFor()
    await page.keyboard.press('Escape')
  }
  for(const [source,expected,visible=source] of [
    ['https://example.org/docs/','https://example.org','https://example.org/docs'],
    ['example.org/docs/index?ref=123#anchor','example.org'],
    ['http://a.example.org:8080/one/two','http://a.example.org:8080'],
    ['https://example.org?redirect=https://example.net/','https://example.org'],
    ['https://example.org#fragment','https://example.org'],
    ['https://example.org','https://example.org']
  ]){
    await page.locator('#url').fill(source)
    await page.keyboard.press('Enter')
    await page.locator('#output').waitFor()
    assert.equal(await page.locator('#url').inputValue(),visible)
    assert.equal(submitted.at(-1),expected)
  }
  const before=submitted.length
  for(const invalid of ['ftp://example.org/a','https://user:secret@example.org/path','https://']){
    await page.locator('#url').fill(invalid)
    await click('#submit')
    await page.locator('#error').waitFor()
  }
  assert.equal(submitted.length,before)
  await click('nav a[href="#history"]')
  await page.locator('#rows tr').first().waitFor()
  await click('#rows tr:first-child button')
  await verdict('Đã lưu')
  assert.equal(await page.locator('#url').inputValue(),'')
  await click('nav a[href="#study"]')
  await click('#prior-studies summary')
  await page.locator('#models').waitFor()
  if(report.comparison||report.legacy?.comparison)assert.equal(await page.locator('#comparisons tr').count(),3)
  if(report.scopes)assert.equal(await page.locator('#scope-rows tr').count(),5)
  if(report.infrastructure)assert.equal(await page.locator('#infra-results tr').count(),7)
  await capture('study')
  await click('#test-path')
  await page.locator('#output').waitFor()
  await page.setViewportSize({width:390,height:844})
  assert.equal(await page.locator('#url').inputValue(),'https://www.example.com/docs')
  await capture('mobile')
  const address='https://www.example.com/docs/section/intro?ref=123#details'
  await page.locator('#url').fill(address)
  await page.keyboard.press('Enter')
  await page.locator('#output').waitFor()
  assert.equal(await page.locator('#url').inputValue(),address)
  assert(await page.locator('#url').evaluate(el=>el.scrollHeight<=el.clientHeight+1&&el.scrollWidth<=el.clientWidth+1))
  assert.equal(submitted.at(-1),'https://www.example.com')
  await click('nav a[href="#history"]')
  await click('#clear')
  await click('#cancel')
  await click('#clear')
  await click('#erase')
  await page.locator('#empty').waitFor()
  assert.deepEqual(errors,[])
  console.log('Browser checks passed')
}finally{
  if(browser)await browser.close()
  server.kill()
}
