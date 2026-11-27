// Ejecutar exclusivamente contra tests/serve_ui_fixture.py y su base desechable.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const api='http://127.0.0.1:5001',ui='http://127.0.0.1:5179';
const browser=await chromium.launch({headless:true,channel:process.env.PLAYWRIGHT_CHANNEL||'msedge'});
const failures=[];const requests=[];const evidence={};
await mkdir('tmp/ui-v3',{recursive:true});
try{
 const context=await browser.newContext({viewport:{width:1440,height:1100},acceptDownloads:true});
 // El flujo completo sólo puede usar recursos locales, incluido el modelo.
 await context.route('**/*',route=>['127.0.0.1','localhost'].includes(new URL(route.request().url()).hostname)?route.continue():route.abort());
 const page=await context.newPage();page.setDefaultTimeout(20000);
 page.on('pageerror',e=>failures.push(e.message));
 page.on('request',r=>requests.push({method:r.method(),path:new URL(r.url()).pathname}));
 await page.goto(ui);
 await page.getByLabel('Usuario',{exact:true}).fill('admin');
 await page.getByLabel('Contraseña',{exact:true}).fill('admin2026');
 await page.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
 await page.getByRole('heading',{name:'Resumen de estudiantes procesados',exact:true}).waitFor();
 const mainNav=page.getByRole('navigation',{name:'Navegación principal',exact:true});
 assert.equal(await mainNav.getByRole('button').count(),5);
 const positions=await mainNav.getByRole('button').evaluateAll(nodes=>nodes.map(n=>n.getBoundingClientRect().top));
 assert.ok(positions.every(y=>Math.abs(y-positions[0])<2),'El menú principal debe ocupar una sola fila en escritorio.');
 await mainNav.getByRole('button',{name:'Resumen',exact:true}).focus();await page.keyboard.press('Tab');
 assert.equal(await page.evaluate(()=>document.activeElement.textContent),'Importar SIAGIE');
 const token=await page.evaluate(()=>localStorage.getItem('predictedu_token'));
 const headers={Authorization:`Bearer ${token}`};
 const get=async path=>{const r=await page.request.get(api+path,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 const options=await get('/api/siagie/opciones');
 const section=options.secciones.find(s=>s.anio===2023&&s.grado===1&&s.nivel_educativo==='secundaria');assert.ok(section);
 const asset='backend-sidecar/resources/v3/Demostracion_Ficticia_V3.xlsx';
 if(process.env.VERIFY_RESTART){
   await page.getByLabel('Datos mostrados').selectOption('demostracion');
   const previous=JSON.parse(await readFile('tmp/ui-v3/before-restart.json','utf8'));
   const current=await get('/api/siagie/v3/resultados?tipo_datos=demostracion');assert.deepEqual(current,previous);
   const previousActions=JSON.parse(await readFile('tmp/ui-v3/actions-before-restart.json','utf8'));
   assert.deepEqual(await get('/api/siagie/v3/seguimiento?tipo_datos=demostracion'),previousActions);
   await page.getByRole('button',{name:'DEMO-V3-005',exact:true}).waitFor();
   await page.reload();await page.getByRole('button',{name:'DEMO-V3-004',exact:true}).waitFor();
   await writeFile('tmp/ui-v3/restart.json',JSON.stringify({status:'passed',total:current.total,identicalDatesAndScores:true,identicalFollowups:true,followupCount:previousActions.total},null,2));
   console.log('PASS: registros, puntuaciones, fechas e historial conservados tras reiniciar backend y navegador.');
 }else{
   await page.getByRole('button',{name:'Importar SIAGIE',exact:true}).click();
   await page.getByRole('heading',{name:'Detección SIAGIE · Random Forest V3',exact:true}).waitFor();
   assert.equal(await page.locator('.technical-details').count(),1);
   await page.getByText('Detalles técnicos y limitaciones de Random Forest V3',{exact:true}).click();
   await page.getByText('Modelo V3: disponible para B1',{exact:false}).waitFor();
   await page.getByText('Detalles técnicos y limitaciones de Random Forest V3',{exact:true}).click();
   const download=page.waitForEvent('download');await page.getByRole('button',{name:'Descargar plantilla Excel',exact:true}).click();
   await (await download).saveAs('tmp/ui-v3/plantilla-descargada.xlsx');
   // Reconocer año/grado/sección sin selección previa.
   await page.getByLabel('Excel bimestral V3').setInputFiles({name:'estructura-incompatible.xlsx',mimeType:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',buffer:await readFile('docs/siagie_demo_5toA.xlsx')});
   await page.getByRole('button',{name:'Previsualizar V3',exact:true}).click();
   await page.getByRole('alert').filter({hasText:'Columnas obligatorias ausentes'}).waitFor();
   evidence.incompatible='XLSX válido: columnas obligatorias ausentes';
   const preview=async(path=asset)=>{
     await page.getByLabel('Excel bimestral V3').setInputFiles(path);
     const response=page.waitForResponse(r=>r.url()===api+'/api/siagie/v3/preview'&&r.request().method()==='POST');
     await page.getByRole('button',{name:'Previsualizar V3',exact:true}).click();
     const r=await response;assert.equal(r.status(),200);const body=await r.json();
     assert.equal(body.total,6);assert.equal(body.errores,0);assert.equal(body.hoja,'Registro_Estudiantes');
     await page.getByText('6 filas seleccionadas',{exact:false}).waitFor();
     return body;
   };
   evidence.preview=await preview();
   await page.screenshot({path:'tmp/ui-v3/previsualizacion.png',fullPage:true});
   const confirm=page.waitForResponse(r=>r.url().endsWith('/confirm'));
   await page.getByRole('button',{name:'Guardar y evaluar V3',exact:true}).click();
   assert.equal((await confirm).status(),200);
   await page.getByRole('button',{name:'DEMO-V3-001',exact:true}).waitFor();
   await page.getByText('Modo demostración: 6 registros ficticios',{exact:false}).waitFor();
   const first=await get('/api/siagie/v3/resultados?tipo_datos=demostracion');
   assert.equal(first.total,6);assert.equal(first.historial.length,6);assert.equal(first.registros_demostracion,6);
   assert.ok(first.registros.every(r=>r.rf.disponible&&r.modo_demostracion));
   for(const level of ['ALTO','MEDIO','BAJO'])assert.ok(first.resumen[level]>0);
   await preview('tmp/v3-demo-fixture.zip');const secondConfirm=page.waitForResponse(r=>r.url().endsWith('/confirm'));
   await page.getByRole('button',{name:'Guardar y evaluar V3',exact:true}).click();assert.equal((await secondConfirm).status(),200);
   assert.deepEqual(await get('/api/siagie/v3/resultados?tipo_datos=demostracion'),first);
   evidence.reimport='idéntico: sin duplicados ni cambios de fechas';
   for(const [tab,heading,count] of [['Resumen','Resumen de estudiantes procesados',first.resumen.ALTO+first.resumen.MEDIO],['Estudiantes','Estudiantes importados e historial',6],['Alertas','Alertas guardadas',first.resumen.ALTO+first.resumen.MEDIO]]){
     await page.getByRole('button',{name:tab,exact:true}).click();await page.getByRole('heading',{name:heading,exact:true}).waitFor();
     await page.locator('.siagie-table tbody tr').first().waitFor();assert.equal(await page.locator('.siagie-table tbody tr').count(),count);
     assert.equal(await page.getByLabel('Excel bimestral V3').count(),0);
     await page.screenshot({path:`tmp/ui-v3/${tab.toLowerCase()}.png`,fullPage:true});
   }
   await page.getByRole('button',{name:'Estudiantes',exact:true}).click();
   const lowOnly=page.waitForResponse(r=>r.url().includes('/api/siagie/v3/resultados?')&&r.url().includes('BAJO'));
   await page.getByLabel('Alerta final').selectOption('BAJO');await lowOnly;
   await page.getByRole('button',{name:'DEMO-V3-001',exact:true}).waitFor();
   assert.equal(await page.locator('.siagie-table tbody tr').count(),2);
   await page.getByLabel('Alerta final').selectOption('');
   await page.getByRole('button',{name:'DEMO-V3-001',exact:true}).click();
   await page.getByRole('img',{name:'Asistencia registrada (%)',exact:true}).waitFor();
   await page.getByRole('img',{name:'Competencias C (%)',exact:true}).waitFor();
   await page.getByRole('button',{name:'Cerrar detalle V3',exact:true}).click();
   await page.getByRole('button',{name:'Registrar intervención para DEMO-V3-005',exact:true}).click();
   await page.getByLabel('Nota de seguimiento',{exact:true}).fill('Intervención ficticia registrada durante la prueba de navegación.');
   const saved=page.waitForResponse(r=>r.url().endsWith('/seguimiento')&&r.request().method()==='POST');
   await page.getByRole('button',{name:'Guardar acción',exact:true}).click();assert.equal((await saved).status(),201);
   await page.getByText('Acción guardada en Seguimiento.',{exact:true}).waitFor();
   await page.getByRole('button',{name:'Seguimiento',exact:true}).click();
   await page.getByRole('heading',{name:'Acciones sobre alertas SIAGIE',exact:true}).waitFor();
   await page.getByText('Intervención ficticia registrada durante la prueba de navegación.',{exact:true}).first().waitFor();
   for(const tab of ['Intervenciones','Reforzamiento','Convivencia','Contactos anteriores']){
     await page.getByRole('navigation',{name:'Tipos de seguimiento'}).getByRole('button',{name:tab,exact:true}).click();
     assert.equal(await page.getByRole('navigation',{name:'Navegación principal'}).count(),1);
   }
   await page.getByRole('button',{name:'Estudiantes',exact:true}).click();
   await page.getByRole('button',{name:'DEMO-V3-001',exact:true}).waitFor();
   await page.setViewportSize({width:390,height:844});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Desbordamiento móvil');
   await page.screenshot({path:'tmp/ui-v3/movil.png',fullPage:true});
   await page.setViewportSize({width:1440,height:1100});
   const teacher=await context.newPage();teacher.on('pageerror',e=>failures.push(e.message));await teacher.goto(ui);
   await teacher.evaluate(()=>localStorage.clear());await teacher.reload();
   await teacher.getByLabel('Usuario',{exact:true}).fill('v3docente');await teacher.getByLabel('Contraseña',{exact:true}).fill('fixture-v3-only');
   await teacher.getByRole('button',{name:'Iniciar sesión',exact:true}).click();
   await teacher.getByRole('heading',{name:'Resumen de estudiantes procesados',exact:true}).waitFor();
   assert.equal(await teacher.getByRole('navigation',{name:'Navegación principal'}).getByRole('button').count(),5);
   await teacher.getByLabel('Datos mostrados').selectOption('demostracion');
   await teacher.getByRole('button',{name:'DEMO-V3-005',exact:true}).waitFor();
   assert.equal(await teacher.getByText('Formulario de predicción',{exact:true}).count(),0);
   await teacher.getByText('Herramientas',{exact:true}).click();
   await teacher.getByRole('button',{name:'Evaluación manual',exact:true}).click();
   await teacher.getByText('Evaluación manual pedagógica independiente.',{exact:false}).waitFor();
   for(const [tab,heading] of [['Estudiantes','Estudiantes importados e historial'],['Alertas','Alertas guardadas']]){
     await teacher.getByRole('button',{name:tab,exact:true}).click();await teacher.getByRole('heading',{name:heading,exact:true}).waitFor();
     await teacher.getByText('Modo demostración: 6 registros ficticios',{exact:false}).waitFor();
   }
   await teacher.getByRole('button',{name:'Registrar intervención para DEMO-V3-005',exact:true}).click();
   await teacher.getByLabel('Tipo de acción',{exact:true}).selectOption('contacto');
   await teacher.getByLabel('Nota de seguimiento',{exact:true}).fill('Contacto ficticio de docente autorizado para probar permisos.');
   const teacherSaved=teacher.waitForResponse(r=>r.url().endsWith('/seguimiento')&&r.request().method()==='POST');
   await teacher.getByRole('button',{name:'Guardar acción',exact:true}).click();assert.equal((await teacherSaved).status(),201);
   await teacher.getByText('Acción guardada en Seguimiento.',{exact:true}).waitFor();
   const registry=teacher.waitForResponse(r=>new URL(r.url()).pathname==='/api/estudiantes'&&r.request().method()==='GET');
   await teacher.getByText('Configuración',{exact:true}).click();
   await teacher.getByRole('button',{name:'Registro institucional',exact:true}).click();
   assert.equal((await registry).status(),200);
   assert.equal(requests.filter(r=>r.method==='POST'&&r.path.includes('predict')).length,0);
   assert.equal(requests.filter(r=>r.method==='DELETE').length,0,'Navegar nunca debe eliminar registros.');
   assert.equal(failures.length,0,failures.join('\n'));
   await writeFile('tmp/ui-v3/before-restart.json',JSON.stringify(first,null,2));
   await writeFile('tmp/ui-v3/actions-before-restart.json',JSON.stringify(await get('/api/siagie/v3/seguimiento?tipo_datos=demostracion'),null,2));
   await writeFile('tmp/ui-v3/result.json',JSON.stringify({status:'passed',total:6,resumen:first.resumen,offline:true,roles:['admin','docente'],principalModules:5,keyboard:true,autoContext:true,formats:['xlsx','zip'],followup:'intervención guardada y visible',reimport:evidence.reimport,preview:{total:evidence.preview.total,errores:evidence.preview.errores,hoja:evidence.preview.hoja},incompatible:evidence.incompatible,consoleErrors:failures},null,2));
   console.log('PASS: previsualizar, confirmar, RF real, reimportar sin duplicar, Resumen/Estudiantes/Alertas, detalle, docente, móvil y recursos sólo locales.');
 }
}finally{await browser.close();}
