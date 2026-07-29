import { useState, useEffect, useMemo, useRef } from "react";
import RAW_DATA from "./dashboard_data.json";
import {
  ComposedChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
  BarChart, Bar, Cell, Scatter,
} from "recharts";

/* ================================================================
   DONNÉES RÉELLES — exportées depuis le pipeline Python (Isolation
   Forest, 5 variables). Format colonnaire compact.
   ================================================================ */
const DATA = RAW_DATA;

/* ----------------------------------------------------------------
   Reconstruction des séries (format colonnaire -> objets)
   ---------------------------------------------------------------- */
const T0 = new Date(DATA.stats.t0);
const S = DATA.series;
const N = S.h.length;

const POINTS = Array.from({ length: N }, (_, i) => ({
  i,
  time: new Date(T0.getTime() + S.h[i] * 3600 * 1000),
  dt: S.dt[i], tr: S.tr[i], sc: S.sc[i], an: S.an[i],
  d1: S.d1[i], d2: S.d2[i], ti: S.ti[i], to: S.to[i], te: S.te[i],
  nv: S.nv[i], sa: S.sa[i], ar: S.ar[i],
  // Capteur en cause (code court) + son écart en écarts-types, déjà calculés
  // par le pipeline Python (04_enrichissement_amdec.py) -- null hors anomalie.
  vd: S.vd[i], vz: S.vz[i],
}));

/* Index du dernier point dont l'horodatage (en heures depuis t0) ne dépasse
   pas `hour` — sert à faire avancer la lecture par pas de temps réel (1 min /
   30 min / 1 h) plutôt que par simple incrément d'index (les points ne sont
   pas forcément équirépartis). */
function idxAtHour(hour) {
  let lo = 0, hi = N - 1, res = 0;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (S.h[mid] <= hour) { res = mid; lo = mid + 1; } else hi = mid - 1;
  }
  return res;
}

/* Libellés d'affichage des capteurs (présentation uniquement -- la
   correspondance AMDEC réelle vient de DATA.var_amdec, calculée côté Python). */
const CAPTEUR_LABEL = {
  dt: "Efficacité thermique (ΔT)",
  d1: "Débit acide n°1 (FI3412)",
  d2: "Débit acide n°2 (FI1300)",
  te: "Eau de refroidissement (TI5303-4X)",
  nv: "Niveau / pression réservoir (023)",
};

/* Diagnostic capteur précis pour un point donné : capteur en cause, son
   écart, son libellé et la fiche AMDEC réelle (sous-équipement, mode de
   défaillance, action corrective, criticité, urgence). */
function diagnostic(p) {
  if (!p || !p.vd) return null;
  const info = DATA.var_amdec[p.vd];
  if (!info) return null;
  return { key: p.vd, z: p.vz, label: CAPTEUR_LABEL[p.vd], ...info };
}

/* ----------------------------------------------------------------
   Design tokens
   ---------------------------------------------------------------- */
const C = {
  ocp: "#149A5B", ocpDeep: "#0B7A46", ocpLight: "#6BCB8E", gold: "#D9A02A",
  cold: "#0EA5E9", warm: "#F59E0B", hot: "#E4483A",
  ink: "#F4F8F5", panel: "#FFFFFF", panel2: "#F0F5F2",
  line: "rgba(16,40,30,0.09)", text: "#122A20",
  muted: "#5C7468", faint: "#8AA096",
};

const fmtDate = (d) =>
  `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}/${d.getFullYear()}`;
const fmtDT = (d) => `${fmtDate(d)} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;

/* ================================================================
   LOGO OCP (recréation SVG : emblème étoilé + couronne + wordmark)
   ================================================================ */
function lerpCol(a, b, t) {
  const pa = [parseInt(a.slice(1, 3), 16), parseInt(a.slice(3, 5), 16), parseInt(a.slice(5, 7), 16)];
  const pb = [parseInt(b.slice(1, 3), 16), parseInt(b.slice(3, 5), 16), parseInt(b.slice(5, 7), 16)];
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * t));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

/* Interpolation douce (ease-out) d'une valeur numérique vers sa cible via requestAnimationFrame.
   Évite les sauts brusques de la jauge quand le score change (lecture/scrub de la timeline). */
function useSmoothValue(target, duration = 650) {
  const [value, setValue] = useState(target);
  const raf = useRef(null);
  const valueRef = useRef(target);
  useEffect(() => { valueRef.current = value; });

  useEffect(() => {
    const startVal = valueRef.current;
    const diff = target - startVal;
    let startTs = null;
    cancelAnimationFrame(raf.current);
    if (Math.abs(diff) < 0.01) { setValue(target); return; }
    const step = (ts) => {
      if (startTs == null) startTs = ts;
      const t = Math.min(1, (ts - startTs) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setValue(startVal + diff * eased);
      if (t < 1) raf.current = requestAnimationFrame(step);
    };
    raf.current = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf.current);
  }, [target, duration]);

  return value;
}

/* Couleur continue le long de l'échelle 0→100 (dégradé rouge → ambre → vert OCP) */
function healthColor(v, low, high) {
  if (v <= low) return lerpCol(C.hot, C.warm, Math.max(0, v) / Math.max(1, low));
  if (v <= high) return lerpCol(C.warm, C.ocp, (v - low) / Math.max(1, high - low));
  return C.ocp;
}

/* ================================================================
   JAUGE DE SANTÉ (SVG, animée en continu)
   ================================================================ */
function HealthGauge({ value, low, high }) {
  const smooth = useSmoothValue(value);
  const r = 74, cx = 90, cy = 92;
  const a0 = -220, a1 = 40;
  const frac = Math.max(0, Math.min(100, smooth)) / 100;
  const ang = a0 + (a1 - a0) * frac;
  const pt = (a, rad) => [cx + Math.cos((a * Math.PI) / 180) * rad, cy + Math.sin((a * Math.PI) / 180) * rad];
  const arc = (from, to, rad) => {
    const [x0, y0] = pt(from, rad), [x1, y1] = pt(to, rad);
    const large = Math.abs(to - from) > 180 ? 1 : 0;
    return `M${x0} ${y0} A${rad} ${rad} 0 ${large} 1 ${x1} ${y1}`;
  };
  const col = healthColor(smooth, low, high);
  const tip = pt(ang, r);
  const label = smooth >= high ? "Fonctionnement normal" : smooth >= low ? "À surveiller" : "Attention requise";
  return (
    <div style={{ textAlign: "center" }}>
      <svg viewBox="0 0 180 150" style={{ width: "100%", maxWidth: 220 }}>
        <defs>
          <linearGradient id="gaugeTrack" x1="0" y1="1" x2="1" y2="0">
            <stop offset="0" stopColor={C.hot} />
            <stop offset={`${low}%`} stopColor={C.warm} />
            <stop offset={`${high}%`} stopColor={C.ocp} />
            <stop offset="1" stopColor={C.ocp} />
          </linearGradient>
        </defs>
        <path d={arc(a0, a1, r)} fill="none" stroke={C.line} strokeWidth="13" strokeLinecap="round" />
        <path d={arc(a0, ang, r)} fill="none" stroke="url(#gaugeTrack)" strokeWidth="13" strokeLinecap="round" opacity="0.92" />
        <circle cx={tip[0]} cy={tip[1]} r="7.5" fill={C.panel} stroke={col} strokeWidth="3.5" />
        <text x="90" y="86" textAnchor="middle" fill={C.text} fontSize="40"
          fontFamily="'IBM Plex Mono',monospace" fontWeight="700">{Math.round(smooth)}</text>
        <text x="90" y="106" textAnchor="middle" fill={C.muted} fontSize="12"
          fontFamily="'IBM Plex Mono',monospace">/ 100</text>
      </svg>
      <div style={{ color: col, fontWeight: 600, fontSize: 13, marginTop: 2, transition: "color .4s ease" }}>{label}</div>
    </div>
  );
}

/* ================================================================
   ICÔNES (traits simples, dessinées à la main — cohérence visuelle)
   ================================================================ */
const iconProps = { fill: "none", stroke: "currentColor", strokeWidth: 1.8, strokeLinecap: "round", strokeLinejoin: "round" };
const IconGrid = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <rect x="3" y="3" width="7.5" height="7.5" rx="1.6" /><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.6" />
    <rect x="3" y="13.5" width="7.5" height="7.5" rx="1.6" /><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.6" />
  </svg>
);
const IconAlert = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z" />
    <line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
  </svg>
);
const IconClipboard = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <path d="M9 4h6a1 1 0 0 1 1 1v1H8V5a1 1 0 0 1 1-1Z" /><rect x="5" y="5" width="14" height="16" rx="2" />
    <line x1="8" y1="11" x2="16" y2="11" /><line x1="8" y1="15" x2="16" y2="15" /><line x1="8" y1="19" x2="13" y2="19" />
  </svg>
);
const IconBars = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <line x1="6" y1="20" x2="6" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="18" y1="20" x2="18" y2="14" />
  </svg>
);
const IconTrendDown = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <polyline points="22 17 13.5 8.5 8.5 13.5 2 7" /><polyline points="16 17 22 17 22 11" />
  </svg>
);
const IconDatabase = ({ size = 16 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" {...iconProps}>
    <ellipse cx="12" cy="5" rx="8" ry="3" /><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5" /><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3" />
  </svg>
);
const IconPlay = ({ size = 13 }) => (<svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z" /></svg>);
const IconPause = ({ size = 13 }) => (<svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="5" width="4" height="14" rx="1" /><rect x="14" y="5" width="4" height="14" rx="1" /></svg>);
const IconSkipEnd = ({ size = 13 }) => (<svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor"><path d="M6 5l10 7-10 7V5z" /><rect x="17" y="5" width="2.2" height="14" rx="1" /></svg>);
const PAGE_ICONS = {
  "Vue d'ensemble": IconGrid,
  "Anomalies & alertes": IconAlert,
  "AMDEC & criticité": IconClipboard,
  "Comparaison de modèles": IconBars,
  "Dégradation & RUL": IconTrendDown,
  "Données": IconDatabase,
};

/* ================================================================
   PETITS COMPOSANTS
   ================================================================ */
function Stat({ label, value, unit, accent = C.ocp, sub, delay = 0, decimals = 0 }) {
  const isNum = typeof value === "number";
  const smooth = useSmoothValue(isNum ? value : 0);
  const shown = isNum ? smooth.toFixed(decimals) : value;
  return (
    <div className="ocp-card ocp-stat ocp-rise" style={{ animationDelay: `${delay}ms`, padding: "16px 18px" }}>
      <div style={{ position: "absolute", left: 0, top: 14, bottom: 14, width: 3, borderRadius: 3, background: accent }} />
      <div style={{ color: C.muted, fontSize: 11, letterSpacing: 1.2, textTransform: "uppercase", fontWeight: 600 }}>{label}</div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 6, marginTop: 8 }}>
        <span style={{ fontFamily: "'IBM Plex Mono',monospace", fontSize: 30, fontWeight: 700, color: C.text }}>{shown}</span>
        <span style={{ color: C.muted, fontSize: 13, fontWeight: 600 }}>{unit}</span>
      </div>
      {sub && <div style={{ color: C.faint, fontSize: 11, marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

function Panel({ title, note, children, className = "", style = {} }) {
  return (
    <div className={`ocp-card ${className}`} style={{ padding: 18, ...style }}>
      {title && (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12 }}>
          <div style={{ fontFamily: "'Space Grotesk',sans-serif", fontWeight: 600, fontSize: 14, color: C.text, letterSpacing: 0.3 }}>{title}</div>
          {note && <div style={{ color: C.faint, fontSize: 11 }}>{note}</div>}
        </div>
      )}
      {children}
    </div>
  );
}

function Badge({ urg }) {
  const m = { Haute: C.hot, Moyenne: C.warm, Basse: C.ocp }[urg] || C.muted;
  return (
    <span style={{ background: `${m}22`, color: m, border: `1px solid ${m}44`, borderRadius: 6, padding: "2px 9px", fontSize: 11, fontWeight: 600, whiteSpace: "nowrap" }}>
      {urg}
    </span>
  );
}

/* ================================================================
   JOURNAL DES CHANGEMENTS D'ÉTAT — notifie précisément, à chaque
   changement (Normal / Surveillance / Anomalie), le capteur en cause,
   la panne probable et la procédure à suivre.
   ================================================================ */
const ETAT_LABEL = { ok: "Normal", watch: "Surveillance", alert: "Anomalie" };
const ETAT_COLOR = { ok: C.ocp, watch: C.warm, alert: C.hot };

function EventBody({ event }) {
  if (event.to === "alert" && event.diag) {
    const d = event.diag;
    return (
      <div style={{ fontSize: 12, color: C.muted, lineHeight: 1.6 }}>
        Capteur en cause : <b style={{ color: C.text }}>{d.label}</b> (écart {d.z?.toFixed(1)}σ par rapport à la normale)<br />
        Panne probable : {d.se} · {d.mode}<br />
        Procédure : {d.action} <span style={{ color: ETAT_COLOR.alert, fontWeight: 600 }}>· urgence {d.urg}</span>
      </div>
    );
  }
  if (event.to === "watch") {
    return <div style={{ fontSize: 12, color: C.muted }}>Score de santé entre {LOW} et {HIGH} — passage en surveillance.</div>;
  }
  return <div style={{ fontSize: 12, color: C.muted }}>Retour à un fonctionnement normal.</div>;
}

function EventCard({ event, onDismiss }) {
  return (
    <div className="ocp-alert-row" style={{ borderLeftColor: ETAT_COLOR[event.to] }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
        <b style={{ color: C.text, fontSize: 12.5 }}>
          État : {ETAT_LABEL[event.from]} → <span style={{ color: ETAT_COLOR[event.to] }}>{ETAT_LABEL[event.to]}</span>
        </b>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ color: C.faint, fontSize: 11, fontFamily: "'IBM Plex Mono',monospace", whiteSpace: "nowrap" }}>{fmtDT(event.time)}</span>
          {onDismiss && <button onClick={onDismiss} aria-label="Fermer" style={{ background: "none", border: 0, cursor: "pointer", color: C.faint, fontSize: 15, lineHeight: 1, padding: 0 }}>×</button>}
        </div>
      </div>
      <div style={{ marginTop: 4 }}><EventBody event={event} /></div>
    </div>
  );
}

function EventToasts({ events, onDismiss }) {
  const recent = events.slice(0, 3);
  if (recent.length === 0) return null;
  return (
    <div style={{ position: "fixed", top: 16, right: 16, zIndex: 60, display: "flex", flexDirection: "column", gap: 10, width: 340 }}>
      {recent.map((e) => <Toast key={e.id} event={e} onDismiss={() => onDismiss(e.id)} />)}
    </div>
  );
}

function Toast({ event, onDismiss }) {
  useEffect(() => {
    const t = setTimeout(onDismiss, 10000);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (
    <div className="ocp-toast ocp-rise">
      <EventCard event={event} onDismiss={onDismiss} />
    </div>
  );
}

const ChartTip = ({ active, payload, label, unit = "" }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: "#FFFFFFf5", border: `1px solid ${C.line}`, borderRadius: 8, padding: "8px 11px", fontSize: 12, boxShadow: "0 8px 24px rgba(16,40,30,0.12)" }}>
      <div style={{ color: C.muted, marginBottom: 4, fontFamily: "'IBM Plex Mono',monospace" }}>{label}</div>
      {payload.map((e, i) => (
        <div key={i} style={{ color: e.color, fontFamily: "'IBM Plex Mono',monospace" }}>
          {e.name}: <b>{typeof e.value === "number" ? e.value.toFixed(1) : e.value}{unit}</b>
        </div>
      ))}
    </div>
  );
};

/* ================================================================
   APPLICATION
   ================================================================ */
const PAGES = ["Vue d'ensemble", "Anomalies & alertes", "AMDEC & criticité", "Comparaison de modèles", "Dégradation & RUL", "Données"];
const LOW = 40, HIGH = 70;

// Pas de temps réel de la simulation / du tableau "Données", en heures.
const STEP_OPTIONS = [[1 / 60, "1 min"], [0.25, "15 min"], [0.5, "30 min"], [1, "1 h"]];
const STEP_LABEL = Object.fromEntries(STEP_OPTIONS.map(([v, lbl]) => [v, lbl]));

export default function App() {
  const [page, setPage] = useState("Vue d'ensemble");
  const [idx, setIdx] = useState(N - 1);
  const [playing, setPlaying] = useState(false);
  const [step, setStep] = useState(1 / 60); // pas de temps réel par tick, en heures (1/60 = 1 min, 0.5 = 30 min, 1 = 1 h)
  const [clock, setClock] = useState(new Date());
  const [events, setEvents] = useState([]); // journal des changements d'état (le plus récent en premier)
  const timer = useRef(null);
  const prevState = useRef(null);

  useEffect(() => {
    const t = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => {
    if (!playing) return;
    let hour = S.h[idx];
    timer.current = setInterval(() => {
      hour += step;
      const next = idxAtHour(hour);
      if (next >= N - 1) { setIdx(N - 1); setPlaying(false); }
      else setIdx(next);
    }, 260);
    return () => clearInterval(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, step]);

  const p = POINTS[idx];
  const view = useMemo(() => POINTS.slice(0, idx + 1), [idx]);

  // Détection des changements d'état (Normal / Surveiller / Attention) au fil
  // de la lecture ou du déplacement manuel dans le temps -- déclenche une
  // notification avec le capteur précis en cause et la procédure à suivre.
  useEffect(() => {
    const cur = p.an === 1 ? "alert" : p.sc < HIGH ? "watch" : "ok";
    const prev = prevState.current;
    if (prev !== null && prev !== cur) {
      // `prev` est capturé ici, avant la mutation de la ref juste en dessous --
      // le lire depuis `prevState.current` à l'intérieur du callback de
      // setEvents renverrait déjà la nouvelle valeur (le callback s'exécute
      // après que cette fonction ait fini, donc après la mutation).
      setEvents((evs) => [{
        id: `${idx}-${evs.length}`,
        time: p.time, from: prev, to: cur, diag: diagnostic(p),
      }, ...evs].slice(0, 20));
    }
    prevState.current = cur;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx]);

  // downsample pour l'affichage des graphes (fluidité)
  const chartData = useMemo(() => {
    const stride = Math.max(1, Math.floor(view.length / 420));
    const arr = view.filter((_, i) => i % stride === 0);
    if (arr[arr.length - 1] !== view[view.length - 1]) arr.push(view[view.length - 1]);
    return arr.map((q) => ({ ...q, t: fmtDate(q.time), anDt: q.an === 1 ? q.dt : null }));
  }, [view]);

  const anomalies = useMemo(() => view.filter((q) => q.an === 1), [view]);
  const nNormal = view.filter((q) => q.sc >= HIGH).length;
  const nWatch = view.filter((q) => q.sc >= LOW && q.sc < HIGH).length;
  const nAlert = view.filter((q) => q.sc < LOW).length;

  // Page "Données" : grille temporelle strictement au pas choisi (1 min / 15
  // min / 30 min / 1 h), ancrée sur l'instant courant -- pas juste les 120
  // dernières lignes brutes (qui ignoraient le pas sélectionné). Le capteur
  // n'étant relevé qu'une fois par heure, une lecture peut se répéter sur
  // plusieurs lignes consécutives quand le pas est plus fin que l'heure :
  // c'est la dernière valeur réelle connue à cet instant simulé, pas un bug.
  const tableRows = useMemo(() => {
    const rows = [];
    const endHour = S.h[idx];
    for (let k = 0; k < 120; k++) {
      const hour = endHour - k * step;
      if (hour < 0) break;
      const real = POINTS[idxAtHour(hour)];
      rows.push({ ...real, time: new Date(T0.getTime() + hour * 3600 * 1000) });
    }
    return rows;
  }, [idx, step]);

  const link = diagnostic(p);
  const st = DATA.stats;

  return (
    <div className="ocp-root">
      <style>{CSS}</style>
      <EventToasts events={events} onDismiss={(id) => setEvents((evs) => evs.filter((e) => e.id !== id))} />

      {/* ===== RAIL GAUCHE ===== */}
      <aside className="ocp-rail">
        <div className="ocp-brand">
          <img src="/ocp-logo.jpg" alt="OCP" width={42} height={42} style={{ objectFit: "contain", flexShrink: 0 }} />
          <div>
            <div className="ocp-brand-title">OCP Safi</div>
            <div className="ocp-brand-sub">Maintenance prédictive</div>
          </div>
        </div>

        <div className="ocp-nav-label">Navigation</div>
        <nav className="ocp-nav-list">
          {PAGES.map((pg, i) => {
            const Ic = PAGE_ICONS[pg];
            return (
              <button key={pg} onClick={() => setPage(pg)}
                className={`ocp-nav ${page === pg ? "active" : ""}`}
                style={{ animationDelay: `${i * 35}ms` }}>
                <span className="ocp-nav-bar" />
                <span className="ocp-nav-icon"><Ic /></span>
                <span>{pg}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      {/* ===== ZONE PRINCIPALE ===== */}
      <main className="ocp-main">
        {/* barre supérieure */}
        <header className="ocp-topbar">
          <div>
            <div style={{ fontFamily: "'Space Grotesk',sans-serif", fontWeight: 600, fontSize: 19, color: C.text }}>
              Refroidisseur d'acide sulfurique
            </div>
            <div style={{ color: C.muted, fontSize: 12, marginTop: 2 }}>
              Refroidisseur E7301 · ligne production PSIII · supervision {fmtDT(p.time)}
            </div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
            <div style={{ textAlign: "right" }}>
              <div style={{ color: C.faint, fontSize: 10, letterSpacing: 1, textTransform: "uppercase" }}>Heure système</div>
              <div style={{ fontFamily: "'IBM Plex Mono',monospace", color: C.text, fontSize: 14 }}>
                {clock.toLocaleTimeString("fr-FR")}
              </div>
            </div>
            <div className={`ocp-status ${p.an === 1 ? "alert" : p.sc < HIGH ? "watch" : "ok"}`}>
              <span className="dot" />{p.an === 1 ? "Anomalie" : p.sc < HIGH ? "Surveillance" : "Normal"}
            </div>
          </div>
        </header>

        {/* contrôles simulation */}
        <div className="ocp-simbar">
          <button className="ocp-btn primary" onClick={() => { if (idx >= N - 1) setIdx(0); setPlaying((v) => !v); }}>
            {playing ? <IconPause /> : <IconPlay />}<span>{playing ? "Pause" : "Rejouer la période"}</span>
          </button>
          <button className="ocp-btn" onClick={() => { setPlaying(false); setIdx(N - 1); }}><IconSkipEnd /><span>Fin</span></button>
          <input type="range" min="0" max={N - 1} value={idx}
            onChange={(e) => { setPlaying(false); setIdx(+e.target.value); }} className="ocp-range" />
          <div className="ocp-steptoggle">
            {STEP_OPTIONS.map(([v, lbl]) => (
              <button key={v} className={`ocp-step ${step === v ? "on" : ""}`} onClick={() => setStep(v)}>{lbl}</button>
            ))}
          </div>
          <div style={{ fontFamily: "'IBM Plex Mono',monospace", color: C.muted, fontSize: 12, minWidth: 130, textAlign: "right" }}>
            {fmtDT(p.time)}
          </div>
        </div>

        {/* bandeau alerte */}
        {p.an === 1 && link && (
          <div className="ocp-alertbanner ocp-rise" style={{ borderColor: `${{ Haute: C.hot, Moyenne: C.warm, Basse: C.ocp }[link.urg]}55` }}>
            <div>
              <b style={{ color: C.text }}>Anomalie détectée</b> — capteur en cause : <b>{link.label}</b> (écart de {link.z?.toFixed(1)}σ par rapport à la normale).
              Sous-équipement probable : {link.se} · {link.mode}. Procédure : {link.action}.
            </div>
            <Badge urg={link.urg} />
          </div>
        )}

        {/* ===== PAGES ===== */}
        <div key={page} className="ocp-page">
        {page === "Vue d'ensemble" && (
          <div className="ocp-grid-main">
            <Panel title="Efficacité thermique dans le temps" note="ΔT + tendance 7 j" style={{ gridColumn: "1 / -1" }}>
              <ResponsiveContainer width="100%" height={300}>
                <ComposedChart data={chartData}>
                  <CartesianGrid stroke={C.line} vertical={false} />
                  <XAxis dataKey="t" tick={{ fill: C.faint, fontSize: 10 }} minTickGap={60} tickLine={false} axisLine={{ stroke: C.line }} />
                  <YAxis tick={{ fill: C.faint, fontSize: 10 }} tickLine={false} axisLine={false} domain={[20, "auto"]} width={34} />
                  <Tooltip content={<ChartTip unit=" °C" />} />
                  <Line dataKey="dt" name="ΔT" stroke={C.ocp} strokeWidth={1.3} dot={false} isAnimationActive={false} />
                  <Line dataKey="tr" name="Tendance" stroke={C.gold} strokeWidth={2.4} dot={false} isAnimationActive={false} />
                  <Scatter dataKey="anDt" name="Anomalie" fill={C.hot} isAnimationActive={false} />
                  <ReferenceLine y={30} stroke={C.hot} strokeDasharray="4 4" strokeOpacity={0.5} />
                </ComposedChart>
              </ResponsiveContainer>
            </Panel>

            <div className="ocp-kpis">
              <Stat label="Température entrée" value={p.ti} decimals={1} unit="°C" accent={C.hot} delay={0} />
              <Stat label="Température sortie" value={p.to} decimals={1} unit="°C" accent={C.cold} delay={60} />
              <Stat label="Efficacité ΔT" value={p.dt} decimals={1} unit="°C" accent={C.ocp} sub={`référence ${st.dt_mean}°C`} delay={120} />
              <Stat label="Débit acide" value={p.d1} unit="m³/h" accent={C.gold} delay={180} />
              <Stat label="Indice d'anomalie" value={Math.max(0, Math.min(100, -(p.sa ?? 0) * 200))} unit="%" accent={C.warm} sub="dérivé du score d'isolement" delay={240} />
            </div>

            <Panel title="Score de santé" style={{ gridColumn: "1 / -1" }}>
              <HealthGauge value={p.sc} low={LOW} high={HIGH} />
              <div className="ocp-splitrow">
                <div><span className="dotv" style={{ background: C.ocp }} />Normal <b>{nNormal}</b></div>
                <div><span className="dotv" style={{ background: C.warm }} />Surveiller <b>{nWatch}</b></div>
                <div><span className="dotv" style={{ background: C.hot }} />Attention <b>{nAlert}</b></div>
              </div>
            </Panel>

            <Panel title="Journal des changements d'état" note={`${events.length} événement(s) depuis le début de la lecture`} style={{ gridColumn: "1 / -1" }}>
              {events.length === 0 ? (
                <div style={{ color: C.muted, fontSize: 13, padding: 8 }}>
                  Aucun changement d'état pour l'instant — jouez ou déplacez la période pour en détecter.
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 300, overflowY: "auto" }}>
                  {events.map((e) => <EventCard key={e.id} event={e} />)}
                </div>
              )}
            </Panel>
          </div>
        )}

        {page === "Anomalies & alertes" && (
          <div className="ocp-grid2">
            <Panel title="Anomalies détectées sur l'efficacité thermique" note={`${anomalies.length} points`} style={{ gridColumn: "1 / -1" }}>
              <ResponsiveContainer width="100%" height={300}>
                <ComposedChart data={chartData}>
                  <CartesianGrid stroke={C.line} vertical={false} />
                  <XAxis dataKey="t" tick={{ fill: C.faint, fontSize: 10 }} minTickGap={60} tickLine={false} axisLine={{ stroke: C.line }} />
                  <YAxis tick={{ fill: C.faint, fontSize: 10 }} tickLine={false} axisLine={false} width={34} />
                  <Tooltip content={<ChartTip unit=" °C" />} />
                  <Line dataKey="dt" name="ΔT" stroke={C.ocp} strokeWidth={1.1} dot={false} isAnimationActive={false} />
                  <Scatter dataKey="anDt" name="Anomalie" fill={C.hot} isAnimationActive={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </Panel>

            <Panel title="Contribution des variables" note="écart-type moyen lors des anomalies">
              <ResponsiveContainer width="100%" height={240}>
                <BarChart layout="vertical" data={Object.entries(st.contrib).map(([k, v]) => ({
                  name: { delta_t_propre: "ΔT", debit_1: "Débit 1", temp_eau_refroidissement: "Eau refr.", debit_2: "Débit 2", niveau_reservoir_ou_pression: "Niveau" }[k] || k, v,
                })).sort((a, b) => a.v - b.v)}>
                  <XAxis type="number" tick={{ fill: C.faint, fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis type="category" dataKey="name" tick={{ fill: C.muted, fontSize: 11 }} width={70} axisLine={false} tickLine={false} />
                  <Tooltip content={<ChartTip unit=" σ" />} cursor={{ fill: "rgba(16,40,30,0.04)" }} />
                  <Bar dataKey="v" name="Écart" radius={[0, 5, 5, 0]}>
                    {Object.keys(st.contrib).map((_, i) => <Cell key={i} fill={C.ocp} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </Panel>

            <Panel title="Dernières alertes" note="reliées à l'AMDEC">
              <div style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 240, overflowY: "auto" }}>
                {anomalies.length === 0 && <div style={{ color: C.muted, fontSize: 13, padding: 12 }}>Aucune anomalie sur la période sélectionnée.</div>}
                {anomalies.slice(-8).reverse().map((q, i) => {
                  const l = diagnostic(q);
                  return (
                    <div key={i} className="ocp-alert-row" style={{ borderLeftColor: { Haute: C.hot, Moyenne: C.warm, Basse: C.ocp }[l?.urg] || C.muted }}>
                      <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                        <b style={{ color: C.text, fontSize: 12.5 }}>{l ? l.se : "Vérification manuelle"}</b>
                        <span style={{ color: C.faint, fontSize: 11, fontFamily: "'IBM Plex Mono',monospace" }}>{fmtDT(q.time)}</span>
                      </div>
                      <div style={{ color: C.muted, fontSize: 11.5, marginTop: 3 }}>
                        {l
                          ? `Capteur : ${l.label} (écart ${l.z?.toFixed(1)}σ) · ${l.action} · criticité ${l.C}`
                          : "Aucune correspondance AMDEC directe"}
                      </div>
                    </div>
                  );
                })}
              </div>
            </Panel>
          </div>
        )}

        {page === "AMDEC & criticité" && (
          <div>
            <Panel title="Base AMDEC — Refroidisseur de séchage (E7301)" note="source : document encadrant de stage">
              <div style={{ overflowX: "auto" }}>
                <table className="ocp-table">
                  <thead><tr>
                    {["Sous-équipement", "Mode de défaillance", "Cause", "F", "G", "N", "Criticité", "Action corrective", "Urgence"].map((h) => <th key={h}>{h}</th>)}
                  </tr></thead>
                  <tbody>
                    {[...DATA.amdec_table].sort((a, b) => b.C - a.C).map((e, i) => (
                      <tr key={i}>
                        <td style={{ color: C.text, fontWeight: 600 }}>{e.se}</td>
                        <td>{e.mode}</td><td style={{ color: C.muted }}>{e.cause}</td>
                        <td className="num">{e.F}</td><td className="num">{e.G}</td><td className="num">{e.N}</td>
                        <td className="num"><span style={{ color: e.C >= 100 ? C.hot : e.C >= 50 ? C.warm : C.ocp, fontWeight: 700 }}>{e.C}</span></td>
                        <td style={{ color: C.muted }}>{e.action}</td>
                        <td><Badge urg={e.urg} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>

            <div className="ocp-grid2" style={{ marginTop: 16 }}>
              <Panel title="Anomalies reliées à leur mode de défaillance probable">
                <table className="ocp-table">
                  <thead><tr><th>Sous-équipement</th><th>Mode</th><th>Criticité</th><th>Occurrences</th></tr></thead>
                  <tbody>
                    {DATA.amdec_resume.map((r, i) => (
                      <tr key={i}><td style={{ color: C.text }}>{r.se}</td><td>{r.mode}</td>
                        <td className="num"><span style={{ color: r.crit >= 100 ? C.hot : r.crit >= 50 ? C.warm : C.ocp, fontWeight: 700 }}>{r.crit}</span></td>
                        <td className="num">{r.n}</td></tr>
                    ))}
                  </tbody>
                </table>
              </Panel>
              <Panel title="Limite assumée" note="non détectable par capteurs">
                <div style={{ color: C.muted, fontSize: 13, lineHeight: 1.6 }}>
                  La détection habituelle de ces modes est <b style={{ color: C.text }}>visuelle et périodique</b>. Ce système apporte une détection <b style={{ color: C.ocp }}>continue et automatique</b> — mais certains modes (plaque sacrificielle, porte de visite) n'ont <b style={{ color: C.text }}>aucun capteur associé</b> et restent dépendants de l'inspection.
                </div>
              </Panel>
            </div>
          </div>
        )}

        {page === "Comparaison de modèles" && (
          <div>
            <div className="ocp-kpis" style={{ marginBottom: 16 }}>
              <Stat label="Isolation Forest" value={st.comp_if} unit="anomalies" accent={C.ocp} />
              <Stat label="Seuils simples ±3σ" value={st.comp_seuils} unit="anomalies" accent={C.gold} />
              <Stat label="Détectées par les deux" value={st.comp_both} unit="communes" accent={C.cold} />
              <Stat label="Taux d'accord" value={(100 * st.comp_both) / st.comp_if} unit="%" accent={C.ocp} sub="validation croisée" />
            </div>
            <Panel title="Isolation Forest vs seuils statistiques">
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={[
                  { name: "IF uniquement", v: st.comp_if - st.comp_both, c: C.ocp },
                  { name: "Les deux", v: st.comp_both, c: C.cold },
                  { name: "Seuils uniquement", v: st.comp_seuils - st.comp_both, c: C.gold },
                ]}>
                  <CartesianGrid stroke={C.line} vertical={false} />
                  <XAxis dataKey="name" tick={{ fill: C.muted, fontSize: 11 }} axisLine={{ stroke: C.line }} tickLine={false} />
                  <YAxis tick={{ fill: C.faint, fontSize: 10 }} axisLine={false} tickLine={false} width={30} />
                  <Tooltip content={<ChartTip />} cursor={{ fill: "rgba(16,40,30,0.04)" }} />
                  <Bar dataKey="v" name="Anomalies" radius={[5, 5, 0, 0]}>
                    {[C.ocp, C.cold, C.gold].map((c, i) => <Cell key={i} fill={c} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div style={{ color: C.faint, fontSize: 12, marginTop: 10, lineHeight: 1.6 }}>
                Sans historique de pannes labellisé, aucune matrice de confusion ni AUC ne peut être calculée honnêtement. La concordance entre deux méthodes indépendantes sert de validation croisée.
              </div>
            </Panel>
          </div>
        )}

        {page === "Dégradation & RUL" && (
          <div>
            <div className="ocp-kpis" style={{ marginBottom: 16 }}>
              <Stat label="Tendance" value={(st.rul_taux_mensuel > 0 ? "+" : "") + st.rul_taux_mensuel} unit="°C/mois" accent={st.rul_taux_mensuel < 0 ? C.hot : C.ocp} sub={st.rul_taux_mensuel < 0 ? "dégradation" : "stable / amélioration"} />
              <Stat label="Fiabilité (R²)" value={st.rul_r2} decimals={2} unit="" accent={C.gold} sub="proche de 1 = fiable" />
              <Stat label="ΔT actuel" value={st.dt_actuel} decimals={1} unit="°C" accent={C.cold} />
              <Stat label="RUL estimé"
                value={st.rul_jours != null ? st.rul_jours : "∞"}
                unit={st.rul_jours != null ? "jours" : ""}
                accent={st.rul_jours != null && st.rul_jours < 90 ? C.hot : C.ocp}
                sub={st.rul_jours != null ? `avant le ${fmtDate(new Date(st.rul_date_critique))}` : "pas de dégradation"} />
            </div>
            <Panel title="Dégradation du ΔT — régression linéaire" note="moyenne quotidienne, hors arrêts">
              <ResponsiveContainer width="100%" height={320}>
                <ComposedChart data={DATA.daily.d.map((d, i) => ({ d, dt: DATA.daily.dt[i], tr: DATA.daily.tr[i] }))}>
                  <CartesianGrid stroke={C.line} vertical={false} />
                  <XAxis dataKey="d" tick={{ fill: C.faint, fontSize: 10 }} minTickGap={50} axisLine={{ stroke: C.line }} tickLine={false} />
                  <YAxis tick={{ fill: C.faint, fontSize: 10 }} axisLine={false} tickLine={false} width={34} domain={[20, "auto"]} />
                  <Tooltip content={<ChartTip unit=" °C" />} />
                  <Scatter dataKey="dt" name="ΔT quotidien" fill={C.cold} fillOpacity={0.5} isAnimationActive={false} />
                  <Line dataKey="tr" name="Tendance" stroke={C.hot} strokeWidth={2.4} dot={false} isAnimationActive={false} />
                  <ReferenceLine y={30} stroke={C.gold} strokeDasharray="5 5" label={{ value: "Seuil critique 30°C", fill: C.gold, fontSize: 11, position: "insideBottomRight" }} />
                </ComposedChart>
              </ResponsiveContainer>
              <div style={{ color: C.faint, fontSize: 12, marginTop: 10, lineHeight: 1.6 }}>
                Sur la période observée, la tendance du ΔT n'est pas décroissante (R² faible) : aucune dégradation progressive nette n'est détectée. Cet indicateur reste une aide à la décision — un nettoyage ou une maintenance restaure l'efficacité.
              </div>
            </Panel>
          </div>
        )}

        {page === "Données" && (
          <Panel title="Données nettoyées" note={`pas ${STEP_LABEL[step]} · ${tableRows.length} lignes jusqu'à ${fmtDT(p.time)}`}>
            <div style={{ color: C.faint, fontSize: 11.5, marginBottom: 10, lineHeight: 1.5 }}>
              Le capteur n'est relevé qu'une fois par heure : à un pas plus fin (1 min / 15 min / 30 min), la valeur affichée se répète jusqu'à la prochaine mesure réelle — ce n'est pas une erreur.
            </div>
            <div style={{ overflowX: "auto", maxHeight: 520 }}>
              <table className="ocp-table">
                <thead><tr>
                  {["Horodatage", "ΔT", "Débit", "T. entrée", "T. sortie", "Eau", "Score", "État"].map((h) => <th key={h}>{h}</th>)}
                </tr></thead>
                <tbody>
                  {tableRows.map((q, i) => (
                    <tr key={i}>
                      <td style={{ fontFamily: "'IBM Plex Mono',monospace", color: C.muted }}>{fmtDT(q.time)}</td>
                      <td className="num">{q.dt?.toFixed(1)}</td>
                      <td className="num">{Math.round(q.d1)}</td>
                      <td className="num">{q.ti?.toFixed(1)}</td>
                      <td className="num">{q.to?.toFixed(1)}</td>
                      <td className="num">{q.te?.toFixed(1)}</td>
                      <td className="num">{Math.round(q.sc)}</td>
                      <td>{q.an === 1 ? <span style={{ color: C.hot }}>Anomalie</span> : q.ar === 1 ? <span style={{ color: C.muted }}>Arrêt</span> : <span style={{ color: C.ocp }}>Normal</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        )}
        </div>

        <footer className="ocp-footer">
          Stage OCP Safi · Direction des Systèmes d'Information — Maintenance prédictive du refroidisseur sulfurique ·
           · {st.date_debut} → {st.date_fin}
        </footer>
      </main>
    </div>
  );
}

/* ================================================================
   STYLES
   ================================================================ */
const CSS = `
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

.ocp-root{
  --ink:${C.ink};
  display:grid; grid-template-columns:236px 1fr; min-height:100vh;
  background:
    radial-gradient(1000px 560px at 82% -8%, rgba(20,154,91,0.10), transparent 60%),
    radial-gradient(760px 520px at -8% 108%, rgba(217,160,42,0.08), transparent 55%),
    ${C.ink};
  color:${C.text};
  font-family:'Inter',system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;
}
.ocp-root *{box-sizing:border-box;}

.ocp-card{
  position:relative;
  background:linear-gradient(180deg, #FFFFFF, ${C.panel2});
  border:1px solid ${C.line};
  border-radius:14px;
  box-shadow:0 6px 24px rgba(16,40,30,0.06);
}

/* RAIL */
.ocp-rail{
  display:flex; flex-direction:column; padding:22px 14px;
  border-right:1px solid ${C.line};
  background:linear-gradient(180deg, #FFFFFF, ${C.panel2});
  position:sticky; top:0; height:100vh;
}

.ocp-brand{ display:flex; align-items:center; gap:11px; padding:4px 8px 17px; margin-bottom:12px; border-bottom:1px solid ${C.line}; }
.ocp-brand-title{ font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:15px; color:${C.text}; line-height:1; }
.ocp-brand-sub{ color:${C.muted}; font-size:10.5px; letter-spacing:.5px; margin-top:3px; }

.ocp-nav-label{ color:${C.faint}; font-size:10px; letter-spacing:1.5px; text-transform:uppercase; padding:0 10px 10px; font-weight:700; }
.ocp-nav-list{ display:flex; flex-direction:column; gap:3px; }

.ocp-nav{
  position:relative; display:flex; align-items:center; gap:11px;
  width:100%; text-align:left; background:transparent; border:0;
  color:${C.muted}; font-size:13px; font-weight:500; font-family:inherit;
  padding:8px 14px 8px 8px; border-radius:12px; cursor:pointer;
  transition:color .2s cubic-bezier(.4,0,.2,1), background .25s cubic-bezier(.4,0,.2,1), transform .15s ease, box-shadow .25s ease;
  animation:navIn .45s cubic-bezier(.2,.8,.2,1) both;
}
.ocp-nav:hover{ color:${C.text}; background:rgba(16,40,30,0.05); transform:translateX(2px); }
.ocp-nav:active{ transform:scale(.97) translateX(2px); }

.ocp-nav-icon{
  display:flex; align-items:center; justify-content:center; flex-shrink:0;
  width:30px; height:30px; border-radius:9px; color:${C.faint};
  transition:background .25s cubic-bezier(.4,0,.2,1), color .2s ease, transform .3s cubic-bezier(.34,1.56,.64,1), box-shadow .25s ease;
}
.ocp-nav:hover .ocp-nav-icon{ background:rgba(16,40,30,0.06); color:${C.muted}; transform:scale(1.08) rotate(-2deg); }

.ocp-nav .ocp-nav-bar{ position:absolute; left:2px; top:50%; transform:translateY(-50%) scaleY(0); width:3px; height:20px; border-radius:3px; background:${C.ocp}; transition:transform .35s cubic-bezier(.34,1.56,.64,1); }
.ocp-nav.active{ color:${C.ocpDeep}; background:linear-gradient(90deg, rgba(20,154,91,0.14), rgba(20,154,91,0.02)); font-weight:700; box-shadow:0 2px 12px rgba(20,154,91,0.12); }
.ocp-nav.active .ocp-nav-icon{ background:${C.ocp}; color:#fff; transform:scale(1.06); box-shadow:0 4px 10px rgba(20,154,91,0.35); }
.ocp-nav.active .ocp-nav-bar{ transform:translateY(-50%) scaleY(1); }
.ocp-nav.active:hover{ transform:none; }

@keyframes navIn{ from{ opacity:0; transform:translateX(-10px); } to{ opacity:1; transform:translateX(0); } }

/* MAIN */
.ocp-main{ padding:22px 26px 30px; max-width:1400px; width:100%; }
.ocp-topbar{ display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:16px; }
.ocp-status{ display:flex; align-items:center; gap:7px; font-size:12px; font-weight:600; padding:7px 13px; border-radius:9px; border:1px solid ${C.line}; background:#fff; }
.ocp-status .dot{ width:8px; height:8px; border-radius:50%; }
.ocp-status.ok{ color:${C.ocpDeep}; } .ocp-status.ok .dot{ background:${C.ocp}; box-shadow:0 0 10px rgba(20,154,91,0.5); }
.ocp-status.watch{ color:#B27615; } .ocp-status.watch .dot{ background:${C.warm}; box-shadow:0 0 10px rgba(245,158,11,0.5); }
.ocp-status.alert{ color:${C.hot}; } .ocp-status.alert .dot{ background:${C.hot}; box-shadow:0 0 10px rgba(228,72,58,0.5); animation:pulse 1.1s infinite; }

/* SIM BAR */
.ocp-simbar{ display:flex; align-items:center; gap:12px; padding:12px 16px; margin-bottom:16px;
  background:#FFFFFF; border:1px solid ${C.line}; border-radius:12px; box-shadow:0 4px 16px rgba(16,40,30,0.05); }
.ocp-btn{ display:inline-flex; align-items:center; gap:7px; background:${C.panel2}; border:1px solid ${C.line}; color:${C.text};
  font-family:inherit; font-size:12.5px; font-weight:600; padding:8px 15px; border-radius:9px; cursor:pointer; transition:all .16s ease; white-space:nowrap; }
.ocp-btn:hover{ background:#E6EFE9; }
.ocp-btn:active{ transform:scale(.96); }
.ocp-btn.primary{ background:linear-gradient(135deg, ${C.ocp}, ${C.ocpDeep}); color:#fff; border-color:transparent; box-shadow:0 6px 18px rgba(20,154,91,0.28); }
.ocp-btn.primary:hover{ filter:brightness(1.06); }
.ocp-range{ flex:1; accent-color:${C.ocp}; height:4px; }
.ocp-steptoggle{ display:flex; gap:4px; background:${C.panel2}; border:1px solid ${C.line}; border-radius:9px; padding:3px; }
.ocp-step{ background:transparent; border:0; color:${C.muted}; font-family:inherit; font-size:11.5px; font-weight:600; padding:6px 11px; border-radius:7px; cursor:pointer; transition:all .16s ease; }
.ocp-step:active{ transform:scale(.95); }
.ocp-step.on{ background:#fff; color:${C.ocpDeep}; box-shadow:0 2px 6px rgba(16,40,30,0.1); }

.ocp-alertbanner{ display:flex; align-items:center; justify-content:space-between; gap:14px;
  padding:12px 16px; margin-bottom:16px; font-size:13px; color:${C.muted};
  background:linear-gradient(90deg, rgba(228,72,58,0.07), #fff);
  border:1px solid; border-radius:12px; }

/* GRIDS */
.ocp-grid-main{ display:grid; grid-template-columns:2fr 1fr; gap:16px; }
.ocp-kpis{ grid-column:1 / -1; display:grid; grid-template-columns:repeat(5,1fr); gap:12px; }
.ocp-grid2{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }

.ocp-splitrow{ display:flex; justify-content:space-around; margin-top:10px; padding-top:12px; border-top:1px solid ${C.line}; font-size:12px; color:${C.muted}; }
.ocp-splitrow b{ color:${C.text}; margin-left:4px; }
.dotv{ display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; vertical-align:middle; }

.ocp-alert-row{ background:${C.panel2}; border-left:3px solid; border-radius:8px; padding:9px 12px; }

.ocp-toast{ background:#fff; border-radius:12px; padding:2px; box-shadow:0 14px 36px rgba(16,40,30,0.18); }
.ocp-toast .ocp-alert-row{ border-radius:11px; }

/* TABLE */
.ocp-table{ width:100%; border-collapse:collapse; font-size:12.5px; }
.ocp-table th{ text-align:left; color:${C.faint}; font-weight:600; font-size:10.5px; letter-spacing:0.6px; text-transform:uppercase; padding:8px 10px; border-bottom:1px solid ${C.line}; position:sticky; top:0; background:${C.panel}; }
.ocp-table td{ padding:9px 10px; border-bottom:1px solid rgba(16,40,30,0.06); color:${C.muted}; }
.ocp-table td.num{ font-family:'IBM Plex Mono',monospace; text-align:center; color:${C.text}; }
.ocp-table tbody tr:hover, .ocp-table tr:hover{ background:rgba(16,40,30,0.03); }

.ocp-footer{ margin-top:26px; padding-top:16px; border-top:1px solid ${C.line}; color:${C.faint}; font-size:11.5px; line-height:1.6; }

.ocp-stat{ transition:transform .18s cubic-bezier(.2,.8,.2,1), box-shadow .18s ease; }
.ocp-stat:hover{ transform:translateY(-3px); box-shadow:0 12px 28px rgba(16,40,30,0.11); }

@keyframes pulse{ 0%,100%{opacity:1;} 50%{opacity:0.3;} }
@keyframes rise{ from{opacity:0; transform:translateY(12px);} to{opacity:1; transform:translateY(0);} }
.ocp-rise{ animation:rise .5s cubic-bezier(.2,.8,.2,1) both; }

@keyframes pagefade{ from{opacity:0; transform:translateY(6px);} to{opacity:1; transform:translateY(0);} }
.ocp-page{ animation:pagefade .3s cubic-bezier(.2,.8,.2,1) both; }

@media (max-width:1080px){
  .ocp-grid-main{ grid-template-columns:1fr; } .ocp-grid2{ grid-template-columns:1fr; }
  .ocp-kpis{ grid-template-columns:repeat(2,1fr); }
}
@media (max-width:760px){
  .ocp-root{ grid-template-columns:1fr; } .ocp-rail{ position:relative; height:auto; flex-direction:row; flex-wrap:wrap; }
}
@media (prefers-reduced-motion:reduce){ *{ animation:none !important; transition:none !important; } }
`;
