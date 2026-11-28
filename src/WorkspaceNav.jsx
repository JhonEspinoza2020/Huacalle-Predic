import './workspace.css';
export const followupTabs=['seguimiento','alertas_manuales','intervenciones','reforzamiento','convivencia'];
const mainTabs=[['resumen','Inicio'],['deteccion','Importar datos'],['estudiantes','Estudiantes'],['alertas','Alertas'],['seguimiento','Seguimiento']];
export default function WorkspaceNav({active,onNavigate}){
 const current=followupTabs.includes(active)?'seguimiento':active;
 return <nav className="workspace-nav" aria-label="Navegación principal">{mainTabs.map(([id,label])=><button type="button" key={id} aria-current={current===id?'page':undefined} onClick={()=>onNavigate(id)}>{label}</button>)}</nav>;
}
export function FollowupNav({active,onNavigate}){
 return <div className="followup-navigation">{active==='seguimiento'?null:<button onClick={()=>onNavigate('seguimiento')}>Volver a Seguimiento</button>}<details className="legacy-actions"><summary>Programas e historial anterior</summary><nav aria-label="Tipos de seguimiento">{[['intervenciones','Intervenciones'],['reforzamiento','Reforzamiento'],['convivencia','Convivencia'],['alertas_manuales','Contactos anteriores']].map(([id,label])=><button key={id} type="button" aria-current={active===id?'page':undefined} onClick={()=>onNavigate(id)}>{label}</button>)}</nav></details></div>;
}
