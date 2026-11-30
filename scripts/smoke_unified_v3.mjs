// Regresión del ejemplo V3 anterior de seis registros, en fixture independiente.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE||'playwright');
const browser=await chromium.launch({headless:true,channel:'msedge'});
const api='http://127.0.0.1:5001';
const credentials={username:process.env.HUACALLE_TEST_ADMIN_USERNAME||'admin',password:process.env.PREDICTEDU_TEST_ADMIN_PASSWORD};
if(!credentials.password) throw new Error('Configure PREDICTEDU_TEST_ADMIN_PASSWORD para las fixtures de navegador.');
try{
 const ctx=await browser.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});
 await ctx.route('**/*',r=>['127.0.0.1','localhost'].includes(new URL(r.request().url()).hostname)?r.continue():r.abort());
 const page=await ctx.newPage();page.setDefaultTimeout(20000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('http://127.0.0.1:5179');
 await page.getByLabel('Usuario',{exact:true}).fill(credentials.username);await page.getByLabel('Contraseña',{exact:true}).fill(credentials.password);await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
 await page.getByRole('heading',{name:'Inicio',exact:true}).waitFor();
 const nav=page.getByRole('navigation',{name:'Navegación principal'});assert.equal(await nav.getByRole('button').count(),5);
 const token=await page.evaluate(()=>localStorage.getItem('predictedu_token'));const headers={Authorization:`Bearer ${token}`};
 const get=async path=>{const r=await page.request.get(api+path,{headers});assert.equal(r.status(),200);return r.json();};
 const path='/api/siagie/v3/resultados?tipo_datos=demostracion';
 if(process.env.VERIFY_RESTART){
   const before=JSON.parse(await readFile('tmp/ui-v3/before-restart.json','utf8'));assert.deepEqual(await get(path),before);
   console.log('PASS: registros V3 anteriores conservados tras reiniciar.');
 }else{
   const available=await get('/api/siagie/v3/estado-modelo');assert.equal(available.estado,'disponible');
   await nav.getByRole('button',{name:'Importar datos',exact:true}).click();
   const asset='backend-sidecar/resources/v3/Demostracion_Ficticia_V3.xlsx';
   await page.getByLabel('Excel bimestral V3').setInputFiles(asset);
   const preview=page.waitForResponse(r=>r.url().endsWith('/preview'));
   await page.getByRole('button',{name:'Previsualizar',exact:true}).click();const result=await(await preview).json();assert.equal(result.total,6);assert.equal(result.errores,0);
   const confirm=page.waitForResponse(r=>r.url().endsWith('/confirm'));await page.getByRole('button',{name:'Confirmar importación',exact:true}).click();assert.equal((await confirm).status(),200);
   const first=await get(path);assert.equal(first.total,6);assert.equal(first.historial.length,6);assert.ok(first.registros.every(r=>r.rf.disponible&&r.rf.version==='V3-B1'));
   for(const k of ['ALTO','MEDIO','BAJO'])assert.equal(first.resumen[k],2);
   await page.getByLabel('Excel bimestral V3').setInputFiles('tmp/v3-demo-fixture.zip');
   const again=page.waitForResponse(r=>r.url().endsWith('/preview'));await page.getByRole('button',{name:'Previsualizar',exact:true}).click();assert.equal((await again).status(),200);
   const saved=page.waitForResponse(r=>r.url().endsWith('/confirm'));await page.getByRole('button',{name:'Confirmar importación',exact:true}).click();assert.equal((await saved).status(),200);assert.deepEqual(await get(path),first);
   await page.getByRole('button',{name:'Ver estudiantes',exact:true}).click();await page.getByRole('button',{name:'Ver perfil de DEMO-V3-001',exact:true}).waitFor();assert.equal(await page.locator('.academic-table tbody tr').count(),6);
   await page.getByRole('button',{name:'Ver perfil de DEMO-V3-001',exact:true}).click();await page.getByText('Gráficos de evolución',{exact:true}).click();await page.getByRole('img',{name:'Asistencia registrada (%)'}).waitFor();await page.getByRole('img',{name:'Competencias C (%)'}).waitFor();
   await page.getByRole('button',{name:'Cerrar detalle V3',exact:true}).click();
   await nav.getByRole('button',{name:'Alertas',exact:true}).click();await page.getByRole('button',{name:'Atender de DEMO-V3-005',exact:true}).waitFor();assert.equal(await page.locator('.academic-table tbody tr').count(),4);
   await page.getByRole('button',{name:'Atender de DEMO-V3-005',exact:true}).click();await page.getByLabel('Nota de seguimiento').fill('Orientación ficticia para comprobar el flujo anterior.');
   const action=page.waitForResponse(r=>r.url().endsWith('/seguimiento')&&r.request().method()==='POST');await page.getByRole('button',{name:'Guardar acción',exact:true}).click();assert.equal((await action).status(),201);
   await nav.getByRole('button',{name:'Seguimiento',exact:true}).click();await page.getByRole('heading',{name:'Seguimiento',exact:true}).waitFor();
   const history=await get('/api/siagie/v3/seguimiento?tipo_datos=demostracion');assert.equal(history.total,1);
   await page.setViewportSize({width:390,height:844});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));assert.equal(errors.length,0);
   await mkdir('tmp/ui-v3',{recursive:true});await writeFile('tmp/ui-v3/before-restart.json',JSON.stringify(await get(path),null,2));
   await writeFile('tmp/ui-v3/result.json',JSON.stringify({status:'passed',total:6,model:'V3-B1',realInference:true,threeRiskLevels:true,duplicateFree:true,history:true,charts:2,followup:true,mobile:true,consoleErrors:errors},null,2));
   console.log('PASS: ejemplo V3 anterior, RF real, tres niveles, ZIP, idempotencia, perfil, gráficos, alertas y seguimiento.');
 }
}finally{await browser.close();}
