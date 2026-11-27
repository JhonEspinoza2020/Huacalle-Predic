import {useEffect,useState} from 'react';
import {API_BASE,authFetchJson,authFetch} from './apiClient';
import {downloadBlob} from './downloadFile';

function Trend({rows,field,max,label}) {
 const series=rows.filter(r=>r[field]!=null);
 return <figure><figcaption>{label}</figcaption><svg viewBox="0 0 320 170" role="img" aria-label={label}>
 <line x1="25" x2="300" y1="140" y2="140" stroke="#64748b"/>
 <polyline points={series.map(r=>`${30+(r.bimestre-1)*85},${140-r[field]/max*110}`).join(' ')} fill="none" stroke="#38bdf8" strokeWidth="3"/>
 {series.map(r=><g key={r.bimestre}><circle cx={30+(r.bimestre-1)*85} cy={140-r[field]/max*110} r="4" fill="#fbbf24"/><text x={25+(r.bimestre-1)*85} y="160">B{r.bimestre}: {r[field].toFixed(1)}</text></g>)}</svg></figure>;
}

export default function V3Panel(){
 const [sections,setSections]=useState([]),[section,setSection]=useState(''),[file,setFile]=useState(null);
 const [review,setReview]=useState(null),[data,setData]=useState({registros:[],historial:[],resumen:{}}),[selected,setSelected]=useState(null);
 const [error,setError]=useState(''),[busy,setBusy]=useState(false),[reason,setReason]=useState('');
 const [filters,setFilters]=useState({anio:'',grado:'',bimestre:'',nivel_final:''});
 const query=new URLSearchParams(Object.entries(filters).filter(([,v])=>v)).toString();
 const load=()=>authFetchJson(`${API_BASE}/api/siagie/v3/resultados?${query}`).then(setData);
 useEffect(()=>{authFetchJson(`${API_BASE}/api/siagie/opciones`).then(d=>setSections(d.secciones)).catch(e=>setError(e.message));},[]);
 useEffect(()=>{load().catch(e=>setError(e.message));},[query]);
 const run=async fn=>{setBusy(true);setError('');try{await fn();}catch(e){setError(e.message);}finally{setBusy(false);}};
 const upload=()=>run(async()=>{const body=new FormData();body.append('file',file);body.append('seccion_id',section);body.append('filtrar_seccion','1');setReview(await authFetchJson(`${API_BASE}/api/siagie/v3/preview`,{method:'POST',body}));});
 const confirm=()=>run(async()=>{await authFetchJson(`${API_BASE}/api/siagie/v3/${review.id}/confirm`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({justificacion:reason})});setReview(null);await load();});
 const download=()=>run(async()=>{const r=await authFetch(`${API_BASE}/api/siagie/v3/reporte?${query}`);if(!r.ok)throw new Error('No se pudo exportar.');await downloadBlob(await r.blob(),'seguimiento_v3.csv');});
 const history=data.historial.filter(r=>r.id_estudiante===selected?.id_estudiante&&r.anio===selected?.anio).map(r=>({...r,asistencia_pct:r.dias_clase_registrados?100*(1-r.faltas_bimestre/r.dias_clase_registrados):null,c_pct:['AD','A','B','C'].reduce((n,c)=>n+(r['competencias_'+c]||0),0)?100*r.competencias_C/['AD','A','B','C'].reduce((n,c)=>n+(r['competencias_'+c]||0),0):null}));
 return <section className="siagie-panel" aria-label="Random Forest V3"><h3>Random Forest V3 · alerta bimestral</h3>
 <aside className="siagie-notice">Modo experimental académico, B1 · puntuación sin calibración demostrada · umbral 0,40. La evaluación original V3 (6 registros de 2025) contiene solo un positivo y cuatro falsos positivos. Requiere revisión humana.</aside>
 {error&&<p className="siagie-error" role="alert">{error}</p>}
 <div className="siagie-fields"><label>Sección para importar<select value={section} onChange={e=>{setSection(e.target.value);setReview(null);}}><option value="">Seleccione año, grado y sección</option>{sections.map(s=><option key={s.id} value={s.id}>{s.anio} · {s.grado}° {s.seccion} · {s.nivel_educativo}</option>)}</select></label>
 <label>Excel bimestral V3<input type="file" accept=".xlsx" onChange={e=>{setFile(e.target.files[0]);setReview(null);}}/></label><button disabled={busy||!section||!file} onClick={upload}>Previsualizar V3</button></div>
 <p>Se importarán únicamente las filas del año y grado seleccionados. Los identificadores seudonimizados se conservan. No se mostrarán etiquetas futuras.</p>
 {review&&<div><p>{review.total} filas seleccionadas · {review.omitidos||0} de otros años/grados omitidas · {review.errores} filas con errores.</p><div className="siagie-table"><table><thead><tr><th>Fila</th><th>Identificador</th><th>Año / Bimestre</th><th>Faltas</th><th>Validación</th></tr></thead><tbody>{review.registros.map((r,i)=><tr key={i}><td>{r.fila}</td><td>{r.id_estudiante}</td><td>{r.anio} / B{r.bimestre}</td><td>{r.faltas_bimestre??'Sin dato'}</td><td>{r.errores.join(' ')||r.faltantes.map(f=>'Falta '+f).join('; ')||'Válido'}</td></tr>)}</tbody></table></div><label>Justificación de actualización<input value={reason} onChange={e=>setReason(e.target.value)}/></label><button disabled={busy||review.errores>0||!review.total} onClick={confirm}>Guardar y evaluar V3</button></div>}
 <div className="siagie-fields">{['anio','grado','bimestre','nivel_final'].map(k=><label key={k}>{{anio:'Año',grado:'Grado',bimestre:'Bimestre',nivel_final:'Alerta final'}[k]}<select value={filters[k]} onChange={e=>setFilters(f=>({...f,[k]:e.target.value}))}><option value="">Todos</option>{(k==='nivel_final'?['ALTO','MEDIO','BAJO','INFORMACIÓN INSUFICIENTE']:[...new Set(data.historial.map(r=>String(r[k])))].sort()).map(v=><option key={v}>{v}</option>)}</select></label>)}</div>
 <div className="siagie-stats"><article><strong>{data.total||0}</strong>Estudiantes / año</article>{Object.entries(data.resumen).map(([k,v])=><article key={k}><strong>{v}</strong>{k}</article>)}</div>
 <h4>Distribución por grado</h4><div className="siagie-stats">{[...new Set(data.registros.map(r=>r.grado))].sort().map(g=><article key={g}>Grado {g}{['ALTO','MEDIO','BAJO','INFORMACIÓN INSUFICIENTE'].map(l=><p key={l}>{l}: {data.registros.filter(r=>r.grado===g&&r.nivel_final===l).length}</p>)}</article>)}</div>
 <button disabled={busy} onClick={download}>Exportar reporte V3</button><div className="siagie-table"><table><thead><tr>{['Identificador','Grado / año / Bimestre','Puntuación RF','Clasificación RF','Reglas','Alerta final','Motivos','Origen / fecha'].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{data.registros.map(r=><tr key={`${r.id_estudiante}-${r.anio}`}><td><button onClick={()=>setSelected(r)}>{r.id_estudiante}</button></td><td>{r.grado}° / {r.anio} / B{r.bimestre}</td><td>{r.rf.disponible?r.rf.puntuacion.toFixed(4):r.rf.motivo}</td><td>{r.rf.clasificacion||'No disponible'} · V3-B1 · 0,40</td><td>{r.reglas.nivel}</td><td>{r.nivel_final}</td><td>{r.reglas.motivos.join(' ')} {r.rf.clasificacion==='ALERTA'?'Puntuación RF supera el umbral experimental.':''}</td><td>{r.origen_alerta||'Sin dato previo'}<br/>{r.analizado_en?new Date(r.analizado_en).toLocaleString():'Sin fecha previa'}</td></tr>)}</tbody></table>{!data.registros.length&&<p>Sin registros V3 importados.</p>}</div>
 {selected&&<section><button onClick={()=>setSelected(null)}>Cerrar detalle V3</button><h4>{selected.id_estudiante} · {selected.anio}</h4><div className="siagie-evolution"><Trend rows={history} field="asistencia_pct" max={100} label="Asistencia registrada (%)"/><Trend rows={history} field="c_pct" max={100} label="Competencias C (%)"/></div><div className="siagie-table"><table><thead><tr>{['Bimestre','AD / A / B / C','Faltas / acumuladas / consecutivas','Días','Tardanzas','RF','Reglas / final'].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{history.map(r=><tr key={r.bimestre}><td>{r.bimestre}</td><td>{['AD','A','B','C'].map(c=>r['competencias_'+c]??'Sin dato').join(' / ')}</td><td>{[r.faltas_bimestre,r.faltas_acumuladas,r.faltas_consecutivas_max].map(v=>v??'Sin dato').join(' / ')}</td><td>{r.dias_clase_registrados??'Sin dato'}</td><td>{r.tardanzas_acumuladas??'Sin dato'}</td><td>{r.rf.disponible?r.rf.puntuacion.toFixed(4):r.rf.motivo}</td><td>{r.reglas.nivel} / {r.nivel_final}</td></tr>)}</tbody></table></div><p>{selected.recomendacion} {selected.reglas.motivos.join(' ')}</p></section>}
 </section>;
}
