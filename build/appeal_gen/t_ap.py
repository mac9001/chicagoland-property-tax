import asyncio,sys,base64,json
from playwright.async_api import async_playwright
CASES=[a.split('=') for a in sys.argv[1:]]  # hash=label
MOCK="""window.__saved={};window.claude={use:async n=>n==='downloads'?{save:async({filename,data})=>{const b=new Uint8Array(await data.arrayBuffer());let s='';for(let i=0;i<b.length;i++)s+=String.fromCharCode(b[i]);window.__saved[filename]=btoa(s);return{status:'saved'}}}:null};"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for h,lab in CASES:
      pg=await b.new_page(viewport={'width':1300,'height':900})
      await pg.add_init_script(MOCK)
      errs=[]
      pg.on('console',lambda m: errs.append(m.type+': '+m.text) if m.type in('error',) else None)
      pg.on('response',lambda r: errs.append('HTTP%d %s'%(r.status,r.url)) if r.status>=400 else None)
      pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)))
      await pg.goto('http://localhost:8765/index.html#'+h)
      await pg.wait_for_selector('#apGo',timeout=60000)
      await pg.wait_for_timeout(1500)
      print('==',lab,await pg.inner_text('#apSlot'))
      await pg.click('#apGo')
      await pg.wait_for_selector('#apTop',timeout=60000)
      await pg.wait_for_timeout(500)
      txt=await pg.inner_text('#apPanel')
      print(txt[:2500].replace('\n',' | '))
      el=await pg.query_selector('#apPanel')
      await el.screenshot(path=f'/home/user/work/shots/{lab}.png')
      for k in await pg.eval_on_selector_all('[data-dl]','e=>e.map(x=>x.dataset.dl)'):
        await pg.click(f'[data-dl={k}]'); await pg.wait_for_timeout(4000)
      saved=await pg.evaluate('window.__saved')
      for fn,d in saved.items(): open('/home/user/work/shots/'+fn,'wb').write(base64.b64decode(d))
      print('saved',list(saved),'msg',await pg.inner_text('#apMsg'))
      print('errors',errs[:8])
      await pg.close()
    await b.close()
asyncio.run(main())
