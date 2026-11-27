import { useCallback, useEffect, useState } from 'react';
import { API_BASE, authFetch, authFetchJson } from './apiClient';
import { downloadBlob } from './downloadFile';
import './siagie.css';
import V3Panel from './V3Panel';

const periods = [['1', 'Primer bimestre'], ['2', 'Segundo bimestre'], ['3', 'Tercer bimestre'], ['4', 'Cuarto bimestre'], ['FINAL', 'Evaluación final']];
const levels = { prioritaria: 'Atención prioritaria', seguimiento: 'Seguimiento', sin_alerta: 'Sin alertas detectadas', incompleto: 'Registro incompleto' };
const mark = (r, a) => r.notas?.[a]?.valor ?? 'Sin dato';
const number = n => n?.escala === 'literal' ? ({ C: 1, B: 2, A: 3, AD: 4 })[n.valor] : n?.valor;

function Evolution({ history }) {
  return <div className="siagie-evolution">{['matematica', 'comunicacion'].map(area => {
    const groups = {};
    history.forEach(r => {
      const n = r.notas?.[area];
      if (n) (groups[`${r.year} · ${n.escala}`] ||= []).push(r);
    });
    return Object.entries(groups).map(([label, rows]) => {
      const literal = rows[0].notas[area].escala === 'literal';
      const max = literal ? 4 : 20;
      const point = (r) => `${45 + (r.period === 'FINAL' ? 4 : Number(r.period) - 1) * 64},${155 - number(r.notas[area]) / max * 130}`;
      return <figure key={`${area}-${label}`}><figcaption>{area === 'matematica' ? 'Matemática' : 'Comunicación'} · {label}</figcaption>
        <svg viewBox="0 0 330 190" role="img" aria-label={`Evolución de ${area} ${label}`}>
          {(literal ? [1, 2, 3, 4] : [0, 5, 10, 15, 20]).map(v => <g key={v}><line x1="40" x2="310" y1={155 - v / max * 130} y2={155 - v / max * 130} stroke="#334155"/><text x="8" y={159 - v / max * 130}>{literal ? ['', 'C', 'B', 'A', 'AD'][v] : v}</text></g>)}
          <polyline points={rows.map(point).join(' ')} fill="none" stroke="#38bdf8" strokeWidth="3"/>
          {rows.map(r => { const [cx, cy] = point(r).split(','); return <g key={r.id}><circle cx={cx} cy={cy} r="4" fill="#fbbf24"><title>{r.period}: {mark(r, area)}</title></circle><text x={cx - 8} y="180">{r.period === 'FINAL' ? 'Fin' : `B${r.period}`}</text></g>; })}
        </svg></figure>;
    });
  })}</div>;
}

export default function SiagiePanel() {
  const [options, setOptions] = useState([]);
  const [context, setContext] = useState({ anio: '', grado: '', seccion: '', periodo: '' });
  const [filters, setFilters] = useState({ anio: '', grado: '', seccion: '', periodo: '', nivel_atencion: '', estado_evaluacion: '' });
  const [file, setFile] = useState(null);
  const [review, setReview] = useState(null);
  const [corrections, setCorrections] = useState({});
  const [reason, setReason] = useState('');
  const [data, setData] = useState({ registros: [], resumen: {}, total: 0 });
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
  const reload = useCallback(async () => {
    setData(await authFetchJson(`${API_BASE}/api/siagie/resultados?${query}`));
  }, [query]);
  useEffect(() => {
    authFetchJson(`${API_BASE}/api/siagie/opciones`).then(d => setOptions(d.secciones)).catch(e => setError(e.message));
  }, []);
  useEffect(() => { reload().catch(e => setError(e.message)); }, [reload]);
  const run = async fn => {
    setBusy(true); setError(''); setMessage('');
    try { await fn(); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  const preview = () => run(async () => {
    const body = new FormData(); body.append('file', file);
    Object.entries(context).forEach(([k, v]) => body.append(k, v));
    setReview(await authFetchJson(`${API_BASE}/api/siagie/preview`, { method: 'POST', body }));
    setCorrections({}); setReason('');
  });
  const confirm = () => run(async () => {
    const response = await authFetch(`${API_BASE}/api/siagie/${review.id}/confirm`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ correcciones: corrections, justificacion: reason }),
    });
    const result = await response.json();
    if (!response.ok) { if (result.registros) setReview(result); throw new Error(result.error); }
    setMessage(`Importación confirmada. ${result.creados ?? 0} registros nuevos, ${result.actualizados ?? 0} actualizados y ${result.sin_cambios ?? 0} sin cambios.`);
    setReview(null); setDetail(null); await reload();
  });
  const report = fmt => run(async () => {
    const response = await authFetch(`${API_BASE}/api/siagie/reportes/${fmt}?${query}`);
    if (!response.ok) throw new Error('No se pudo exportar el reporte.');
    await downloadBlob(await response.blob(), `seguimiento_siagie.${fmt}`);
  });
  const changeContext = (k, v) => { setContext(c => ({ ...c, [k]: v })); setReview(null); };
  const chooseSection = id => {
    const s = options.find(o => String(o.id) === id);
    setContext(c => ({ ...c, anio: String(s?.anio || ''), grado: String(s?.grado || ''), seccion: s?.seccion || '' }));
    setReview(null);
  };
  return <div className="siagie-panel">
    <header><p className="siagie-eyebrow">I.E. N.º 32857 Huacalle</p><h2>Detección de Deserción — SIAGIE</h2><p>Detección temprana con registros académicos y seguimiento por periodos.</p></header>
    <V3Panel />
    <details><summary>Importación académica por áreas · seguimiento pedagógico sin RF</summary>
    <aside className="siagie-notice">Importación tradicional por áreas: indicadores pedagógicos, sin probabilidades de abandono. El modelo anual sigue deshabilitado; para el experimento bimestral use el panel Random Forest V3 superior.</aside>
    {error && <p role="alert" className="siagie-error">{error}</p>}{message && <p role="status" className="siagie-success">{message}</p>}
    <section><h3>1. Importación de registros</h3><p>CSV, Excel o PDF tabular verificable · hasta 10 MB. Revise las notas antes de guardarlas.</p>
      <div className="siagie-fields"><label>Sección institucional autorizada<select onChange={e => chooseSection(e.target.value)} defaultValue=""><option value="">Reconocer del archivo</option>{options.map(s => <option key={s.id} value={s.id}>{s.anio} · {s.nivel_educativo} · {s.grado}° {s.seccion} · {s.turno}</option>)}</select></label>
        <label>Año<input type="number" min="2000" max="2100" value={context.anio} onChange={e => changeContext('anio', e.target.value)}/></label>
        <label>Grado<select value={context.grado} onChange={e => changeContext('grado', e.target.value)}><option value="">Del archivo</option>{[1,2,3,4,5,6].map(g => <option key={g}>{g}</option>)}</select></label>
        <label>Sección<input value={context.seccion} maxLength={8} onChange={e => changeContext('seccion', e.target.value.toUpperCase())}/></label>
        <label>Periodo<select aria-label="Periodo de importación" value={context.periodo} onChange={e => changeContext('periodo', e.target.value)}><option value="">Reconocer del archivo</option>{periods.map(([v,l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label>Archivo SIAGIE<input type="file" accept=".csv,.xlsx,.xls,.pdf" onChange={e => { setFile(e.target.files[0]); setReview(null); }}/></label>
      </div><button disabled={!file || busy} onClick={preview}>Revisar archivo</button>
      {!options.length && <p>Sin secciones autorizadas. El administrador debe configurar el año y la sección antes de importar.</p>}
      {review && <div className="siagie-review"><h3>2. Revisión previa</h3><p>{review.total} registros · {review.validos} válidos · {review.con_errores} con errores · {review.notas_faltantes} notas faltantes · {review.sin_identificador} sin identificador. Periodos: {review.periodos.join(', ')}.</p>
        <p>Las correcciones deben contrastarse con el archivo original y justificarse. No se permite asociar estudiantes solo por su nombre.</p>
        <div className="siagie-table"><table><thead><tr><th>Fila</th><th>Identificación y nombre</th><th>Matemática</th><th>Comunicación</th><th>Validación</th></tr></thead><tbody>{review.registros.map((r,i) => <tr key={i}><td>{r.fila}</td><td>{['codigo','dni','nombre'].map(field => <input key={field} aria-label={`${field} fila ${r.fila}`} value={corrections[i]?.[field] ?? r[field]} onChange={e => setCorrections(c => ({...c, [i]: {...c[i], [field]: e.target.value}}))}/>)}</td>{['matematica','comunicacion'].map(area => <td key={area}><input aria-label={`${area} fila ${r.fila}`} value={corrections[i]?.[area] ?? r.notas[area]?.valor ?? ''} onChange={e => setCorrections(c => ({...c, [i]: {...c[i], [area]: e.target.value}}))}/></td>)}<td>{r.errores.concat(r.advertencias).join(' ') || 'Válido'}<small>{r.anio} · {r.grado}° {r.seccion} · {r.periodo}</small></td></tr>)}</tbody></table></div>
        <label>Justificación de correcciones o actualización<textarea value={reason} maxLength={1000} onChange={e => setReason(e.target.value)}/></label>
        <button disabled={busy || (!reason && Object.keys(corrections).length > 0)} onClick={confirm}>Confirmar, guardar y evaluar</button>
      </div>}
    </section>
    <section><h3>Seguimiento académico</h3><div className="siagie-fields">{['anio','grado','seccion'].map(field => <label key={field}>{({anio:'Año',grado:'Grado',seccion:'Sección'})[field]}<select value={filters[field]} onChange={e => setFilters(f => ({...f,[field]:e.target.value}))}><option value="">Todos</option>{[...new Set(options.map(s => String(s[field])))].sort().map(v => <option key={v}>{v}</option>)}</select></label>)}
      <label>Periodo<select value={filters.periodo} onChange={e => setFilters(f => ({...f,periodo:e.target.value}))}><option value="">Último disponible</option>{periods.map(([v,l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label>Atención<select value={filters.nivel_atencion} onChange={e => setFilters(f => ({...f,nivel_atencion:e.target.value}))}><option value="">Todos los niveles</option>{Object.entries(levels).map(([v,l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label>Estado<select value={filters.estado_evaluacion} onChange={e => setFilters(f => ({...f,estado_evaluacion:e.target.value}))}><option value="">Todos</option><option value="evaluable">Evaluable</option><option value="incompleto">Incompleto</option></select></label></div>
      <div className="siagie-stats"><article><strong>{data.total}</strong>Estudiantes / año evaluados</article>{Object.entries(levels).map(([v,l]) => <article key={v}><strong>{data.resumen[v] || 0}</strong>{l}</article>)}</div><p>Registros con notas incompletas: {data.resumen.registros_incompletos || 0}. Pueden requerir atención por otros indicadores observados.</p>
      <div className="siagie-actions"><button disabled={busy} onClick={() => report('xlsx')}>Exportar Excel</button><button disabled={busy} onClick={() => report('pdf')}>Exportar PDF</button></div>
      <div className="siagie-table"><table><thead><tr>{['Estudiante','Grado / año','Periodo','Matemática','Comunicación','Nivel de atención','Indicadores'].map(h => <th key={h}>{h}</th>)}</tr></thead><tbody>{data.registros.map(r => <tr key={r.id}><td><button className="siagie-link" onClick={() => run(async () => setDetail(await authFetchJson(`${API_BASE}/api/siagie/estudiantes/${r.student_id}`)))}>{r.nombre}</button></td><td>{r.grado}° {r.seccion} · {r.year}</td><td>{r.period === 'FINAL' ? 'Final' : `Bimestre ${r.period}`}</td><td>{mark(r,'matematica')}</td><td>{mark(r,'comunicacion')}</td><td><span className={`siagie-badge ${r.nivel_atencion}`}>{levels[r.nivel_atencion]}</span></td><td>{r.indicadores.join(' ') || 'Sin indicadores de alerta observados.'}</td></tr>)}</tbody></table>{!data.registros.length && <p className="siagie-empty">No hay registros para estos filtros. Importe un archivo institucional para comenzar.</p>}</div>
    </section>
    {detail && <section aria-label="Detalle individual"><button onClick={() => setDetail(null)}>Cerrar detalle</button><h3>{detail.historial[0].nombre}</h3><Evolution history={detail.historial}/><div className="siagie-table"><table><thead><tr><th>Año</th><th>Periodo</th><th>Matemática</th><th>Comunicación</th><th>Otras áreas</th><th>Situación original</th><th>Seguimiento</th></tr></thead><tbody>{detail.historial.map(r => <tr key={r.id}><td>{r.year}</td><td>{r.period}</td><td>{mark(r,'matematica')}</td><td>{mark(r,'comunicacion')}</td><td>{Object.entries(r.notas).filter(([a,n]) => n && !['matematica','comunicacion'].includes(a)).map(([a,n]) => `${a}: ${n.valor}`).join('; ')}</td><td>{r.situacion || 'Sin dato'}</td><td>{r.indicadores.join(' ')} {r.recomendaciones.join(' ')}</td></tr>)}</tbody></table></div><h4>Intervenciones registradas</h4>{detail.intervenciones.length ? detail.intervenciones.map(i => <p key={i.id}>{i.created_at} · {i.titulo} · {i.estado}</p>) : <p>Sin intervenciones registradas. Puede registrarlas en la sección Intervenciones de la aplicación.</p>}<details><summary>Auditoría y versiones</summary>{detail.revisiones.map((v,i) => <p key={i}>Versión {v.version} · {v.created_at} · {v.reason} · origen {v.import_id}</p>)}</details><p>ML: sin modelo operativo validado para este horizonte. No se genera una probabilidad.</p></section>}
    </details>
  </div>;
}
