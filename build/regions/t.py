import asyncio,sys
from playwright.async_api import async_playwright
H=sys.argv[1:]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=swiftshader'])
    for h in H:
      pg=await b.new_page(viewport={'width':1300,'height':850})
      errs=[]
      pg.on('console',lambda m: errs.append(m.type+': '+m.text) if m.type in('error','warning') else None)
      pg.on('pageerror',lambda e: errs.append('PAGEERR '+str(e)))
      await pg.goto('http://localhost:8765/index.html#'+h)
      await pg.wait_for_timeout(9000)
      n=h.replace('/','_')
      await pg.screenshot(path=f'/tmp/shot_{n}.png')
      txt=await pg.evaluate("document.body.innerText.slice(0,600)")
      print('==',h,'\n',txt.replace('\n',' | ')[:600],'\n',errs[:8])
      await pg.close()
    await b.close()
asyncio.run(main())
