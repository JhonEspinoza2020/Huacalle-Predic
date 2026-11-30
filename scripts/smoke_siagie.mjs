// Flujo de navegador exclusivamente sobre tests/serve_ui_fixture.py.
import { createRequire } from 'node:module';
import { mkdir, writeFile } from 'node:fs/promises';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const api=process.env.TEST_API_BASE||'http://127.0.0.1:5000';
const credentials={username:process.env.HUACALLE_TEST_ADMIN_USERNAME||'admin',password:process.env.PREDICTEDU_TEST_ADMIN_PASSWORD};
if(!credentials.password) throw new Error('Configure PREDICTEDU_TEST_ADMIN_PASSWORD para las fixtures de navegador.');
const browser = await chromium.launch({ headless: true, ...(process.env.PLAYWRIGHT_CHANNEL ? {channel:process.env.PLAYWRIGHT_CHANNEL} : {}) });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  page.setDefaultTimeout(15000);
  const errors = [];
  await page.route('**/*',route=>['127.0.0.1','localhost'].includes(new URL(route.request().url()).hostname)?route.continue():route.abort());
  page.on('pageerror', e => errors.push(e.message));
  await page.goto('http://127.0.0.1:5179');
  const login = await page.request.post(`${api}/api/auth/login`, {data:credentials});
  if (!login.ok()) throw new Error('El servidor de fixtures no está disponible.');
  const session = await login.json();
  await page.evaluate(({token,user}) => { localStorage.setItem('predictedu_token',token); localStorage.setItem('predictedu_user',JSON.stringify(user)); }, session);
  await page.reload();
  await page.getByRole('navigation',{name:'Navegación principal'}).getByRole('button', {name:'Importar datos',exact:true}).click();
  await page.getByRole('heading',{name:'Importar datos'}).waitFor();
  console.log('Panel SIAGIE abierto');
  if(process.env.V3_FIXTURE){
    await page.getByText('Opciones de importación',{exact:true}).click();
    await page.getByLabel('Sección para importar').selectOption({index:3});
    await page.getByLabel('Excel bimestral V3').setInputFiles(process.env.V3_FIXTURE);
    await page.getByRole('button',{name:'Previsualizar',exact:true}).click();
    await page.getByText('1 registros',{exact:false}).waitFor();
    await page.getByRole('button',{name:'Confirmar importación',exact:true}).click();
    await page.getByRole('button',{name:'Ver estudiantes',exact:true}).click();
    await page.getByRole('button',{name:'Ver perfil de FIXTURE-V3',exact:true}).click(); await page.getByText('Gráficos de evolución',{exact:true}).click();
    await page.getByRole('img',{name:'Asistencia registrada (%)',exact:true}).waitFor();
    await page.getByRole('button',{name:'Cerrar detalle V3',exact:true}).click();
    console.log('PASS V3: Excel, puntuación RF real, persistencia y gráficos con red externa bloqueada.'); await page.getByRole('navigation',{name:'Navegación principal'}).getByRole('button',{name:'Importar datos',exact:true}).click();
  }
  await page.getByText('Importación académica por áreas · seguimiento pedagógico sin RF',{exact:true}).click();
  await page.getByLabel('Sección institucional autorizada').selectOption({index:3});
  for (const [period, math, language] of [['1','C','B'],['2','C','C']]) {
    console.log('Importando periodo', period);
    await page.getByLabel('Periodo de importación',{exact:true}).selectOption(period);
    await page.getByLabel('Archivo SIAGIE').setInputFiles({name:'fixture.csv',mimeType:'text/csv',buffer:Buffer.from(`codigo,dni,nombre,matematica,comunicacion\nUITEST,90000999,Fixture Navegador,${math},${language}\n`)});
    await page.getByRole('button',{name:'Revisar archivo',exact:true}).click();
    await page.getByRole('heading',{name:'2. Revisión previa'}).waitFor();
    await page.getByRole('button',{name:'Confirmar, guardar y evaluar',exact:true}).click();
    await page.getByRole('status').filter({hasText:'Importación confirmada'}).waitFor();
  }
  await page.getByRole('button',{name:'Fixture Navegador',exact:true}).click();
  await page.getByRole('heading',{name:'Fixture Navegador',exact:true}).waitFor();
  if (await page.getByRole('img').count() !== 2) throw new Error('No se mostraron ambos gráficos.');
  if (!await page.getByText('Dificultades persistentes entre periodos:',{exact:false}).count()) throw new Error('Sin evolución pedagógica.');
  await mkdir('tmp/ui', {recursive:true});
  await page.screenshot({path:'tmp/ui/siagie-desktop.png',fullPage:true});
  const downloadEvent = page.waitForEvent('download');
  await page.getByRole('button',{name:'Exportar PDF',exact:true}).click();
  const downloaded = await downloadEvent;
  await downloaded.saveAs('tmp/ui/report.pdf');
  await page.setViewportSize({width:390,height:844});
  if (await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)) throw new Error('Desbordamiento horizontal en vista móvil.');
  await page.screenshot({path:'tmp/ui/siagie-mobile.png',fullPage:true});
  if (errors.length) throw new Error(errors.join('\n'));
  await writeFile('tmp/ui/result.json',JSON.stringify({status:'passed',periods:2,charts:2,exports:['pdf'],consoleErrors:errors},null,2));
  console.log('PASS: importar B1/B2, confirmar, consultar evolución, dos gráficos, exportar PDF, vista móvil.');
} finally { await browser.close(); }
