/* Technical SVG flow schematics for all 8 mineral processing units (polished Round 2) */

const Schematics = (() => {
  const S = 'stroke="var(--svg-stroke)" stroke-width="1.8" fill="none"';
  const F = 'fill="var(--svg-fill)" stroke="var(--svg-stroke)" stroke-width="1.6"';
  const A = 'stroke="var(--svg-accent)" stroke-width="2" fill="none"';
  const SEC = 'stroke="var(--svg-secondary)" stroke-width="2" fill="none"';
  const T1 = 'fill="var(--text-primary)" font-size="11.5" font-weight="600" font-family="Inter, Segoe UI, sans-serif"';
  const T2 = 'fill="var(--text-muted)" font-size="10.2" font-family="JetBrains Mono, Consolas, monospace"';

  function arrowHeadDefs() {
    return `
      <defs>
        <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--svg-stroke)"/>
        </marker>
        <marker id="arr-acc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--svg-accent)"/>
        </marker>
        <marker id="arr-sec" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--svg-secondary)"/>
        </marker>
      </defs>`;
  }

  function render(machineId, p, res) {
    const m = (res && res.metrics) || {};
    switch (machineId) {
      case "jaw_crusher":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Jaw crusher flow schematic">
            ${arrowHeadDefs()}
            <line x1="24" y1="56" x2="215" y2="56" ${A} marker-end="url(#arr-acc)"/>
            <text x="24" y="42" ${T1}>Primary Feed</text>
            <text x="24" y="74" ${T2}>${p.throughput_tph} t/h | F80=${p.feed_f80_mm} mm</text>

            <polygon points="240,22 262,22 278,120 254,120" ${F}/>
            <polygon points="348,22 378,22 340,120 316,120" ${F}/>
            <circle cx="360" cy="36" r="8" ${S}/>
            <line x1="262" y1="26" x2="348" y2="26" stroke="var(--svg-accent)" stroke-dasharray="3 3" stroke-width="1.3"/>
            <text x="272" y="15" ${T2}>Gape ${p.gape_mm} mm</text>
            <text x="309" y="140" text-anchor="middle" ${T2}>CSS ${p.css_mm} | OSS ${p.oss_mm} mm (Throw ${m.throw_mm ?? "-"} mm)</text>

            <line x1="382" y1="92" x2="520" y2="92" ${A} marker-end="url(#arr-acc)"/>
            <text x="532" y="78" ${T1}>Crushed Product</text>
            <text x="532" y="96" ${T2}>P80 = ${m.p80_mm ?? "-"} mm</text>
            <text x="532" y="114" ${T2}>Ratio = ${m.reduction_ratio ?? "-"}:1 | ${p.throughput_tph} t/h</text>
          </svg>`;

      case "ball_mill":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Ball mill schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="74" x2="174" y2="74" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="58" ${T1}>Mill Feed + Water</text>
            <text x="20" y="94" ${T2}>phi_v=${(p.slurry_solids_vol_frac * 100).toFixed(0)}% | rho_s=${p.ore_density_kg_m3}</text>

            <polygon points="182,60 218,26 420,26 456,60 456,88 420,122 218,122 182,88" ${F}/>
            <rect x="218" y="80" width="202" height="40" fill="var(--accent-soft)" opacity="0.75"/>
            <text x="319" y="50" text-anchor="middle" ${T1}>Dm=${p.diameter_m} m, L=${p.belly_length_m} m</text>
            <text x="319" y="70" text-anchor="middle" ${T2}>Jt=${(p.total_charge_filling * 100).toFixed(0)}% | ${m.operating_speed_rpm ?? "-"} rpm (${(p.fraction_critical_speed * 100).toFixed(0)}% Nc)</text>
            <text x="319" y="104" text-anchor="middle" ${T2}>rho_c=${m.charge_density_kg_m3 ?? "-"} kg/m3</text>

            <line x1="462" y1="74" x2="545" y2="74" ${A} marker-end="url(#arr-acc)"/>
            <text x="556" y="54" ${T1}>Power Draw (${p.discharge_type})</text>
            <text x="556" y="74" ${T2}>Gross: ${m.gross_power_kw ?? "-"} kW</text>
            <text x="556" y="92" ${T2}>Net: ${m.net_power_kw ?? "-"} kW</text>
            <text x="556" y="110" ${T2}>No-load: ${m.no_load_power_kw ?? "-"} kW</text>
          </svg>`;

      case "hydrocyclone":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Hydrocyclone schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="54" x2="225" y2="54" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="38" ${T1}>Slurry Feed (${p.n_cyclones}x Dc=${(p.cyclone_diameter_m * 1000).toFixed(0)} mm)</text>
            <text x="20" y="72" ${T2}>${p.solids_feed_tph} t/h | ${p.feed_solids_wt_pct}% sol | H=${p.feed_head_m} m</text>
            <text x="20" y="108" ${T2}>d50c = ${m.d50c_um ?? "-"} um | Du = ${(p.spigot_diameter_m * 1000).toFixed(0)} mm</text>

            <rect x="235" y="36" width="90" height="34" ${F}/>
            <polygon points="235,70 325,70 295,120 265,120" ${F}/>
            <rect x="270" y="20" width="20" height="32" fill="var(--bg-surface)" stroke="var(--svg-stroke)" stroke-width="1.5"/>

            <polyline points="280,20 280,14 505,14" ${A} marker-end="url(#arr-acc)"/>
            <text x="516" y="24" ${T1}>Overflow (Fines)</text>
            <text x="516" y="42" ${T2}>${m.of_solids_tph ?? "-"} t/h | ${m.of_solids_pct ?? "-"}% sol | P80=${m.of_p80_um ?? "-"} um</text>

            <polyline points="280,120 280,132 505,132" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="516" y="114" ${T1}>Underflow (Coarse)</text>
            <text x="516" y="132" ${T2}>${m.uf_solids_tph ?? "-"} t/h | ${m.uf_solids_pct ?? "-"}% sol | Rs=${m.solids_recovery_rs_pct ?? "-"}%</text>
          </svg>`;

      case "jig":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Continuous jig schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="70" x2="174" y2="70" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="54" ${T1}>Feed Bed</text>
            <text x="20" y="88" ${T2}>${p.feed_tph} t/h | alpha=${p.alpha_stage1}</text>

            <rect x="182" y="22" width="240" height="96" ${F}/>
            <rect x="184" y="24" width="236" height="44" fill="var(--accent-soft)" opacity="0.85"/>
            <line x1="184" y1="68" x2="418" y2="68" stroke="var(--svg-secondary)" stroke-width="2" stroke-dasharray="5 3"/>
            <text x="302" y="48" text-anchor="middle" ${T1}>Clean Zone (h &gt; hs=${p.cut_height_stage1})</text>
            <text x="302" y="98" text-anchor="middle" ${T2}>Refuse Bed (cut=${m.cut_bed_density_kg_m3 ?? "-"} kg/m3)</text>
            <text x="302" y="138" text-anchor="middle" ${T2}>Stages: ${p.num_stages} | Mixing Band 2*delta=${(2 * p.delta_stage1).toFixed(2)}</text>

            <line x1="428" y1="48" x2="516" y2="48" ${A} marker-end="url(#arr-acc)"/>
            <text x="526" y="44" ${T1}>Clean Product</text>
            <text x="526" y="61" ${T2}>${m.clean_tph ?? "-"} t/h (${m.clean_yield_pct ?? "-"}%) | Ash ${m.clean_ash_pct ?? "-"}%</text>

            <line x1="428" y1="98" x2="516" y2="98" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="526" y="94" ${T1}>Refuse${p.num_stages === 2 ? " + Middlings" : ""}</text>
            <text x="526" y="111" ${T2}>${m.refuse_tph ?? "-"} t/h (${m.refuse_yield_pct ?? "-"}%)</text>
          </svg>`;

      case "shaking_table":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Shaking table schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="54" x2="180" y2="54" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="40" ${T1}>Fine Coal Feed</text>
            <text x="20" y="72" ${T2}>${p.feed_tph} t/h | Feed Ash ${m.feed_ash_pct ?? "-"}%</text>

            <polygon points="190,34 420,26 420,108 190,116" ${F}/>
            <line x1="210" y1="52" x2="400" y2="46" ${S}/>
            <line x1="210" y1="70" x2="400" y2="64" ${S}/>
            <line x1="210" y1="88" x2="400" y2="82" ${S}/>
            <text x="305" y="135" text-anchor="middle" ${T2}>Target SG=${p.target_sg} | Comp rho50=${m.composite_rho50 ?? "-"} | EPM=${m.composite_epm ?? "-"}</text>

            <line x1="426" y1="45" x2="520" y2="45" ${A} marker-end="url(#arr-acc)"/>
            <text x="530" y="40" ${T1}>Clean Coal (Floats)</text>
            <text x="530" y="57" ${T2}>${m.clean_tph ?? "-"} t/h (${m.clean_yield_pct ?? "-"}%) | Ash ${m.clean_ash_pct ?? "-"}%</text>

            <line x1="426" y1="96" x2="520" y2="96" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="530" y="92" ${T1}>Refuse / Shale (Sinks)</text>
            <text x="530" y="109" ${T2}>${m.refuse_tph ?? "-"} t/h (${m.refuse_yield_pct ?? "-"}%) | Ash ${m.refuse_ash_pct ?? "-"}%</text>
          </svg>`;

      case "drum_magnetic":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Dry drum magnetic separator schematic">
            ${arrowHeadDefs()}
            <polyline points="110,16 250,16 250,28" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="22" ${T1}>Dry Ore Feed</text>
            <text x="20" y="40" ${T2}>Cap: ${m.capacity_tph ?? "-"} t/h | Head: ${m.head_grade_pct ?? "-"}%</text>

            <circle cx="280" cy="76" r="44" ${F}/>
            <path d="M 280 32 A 44 44 0 0 1 324 76 L 280 76 Z" fill="var(--accent-soft)" stroke="var(--svg-accent)" stroke-width="1.5"/>
            <path d="M 280 76 L 324 76 A 44 44 0 0 1 280 120 Z" fill="var(--accent-soft)" stroke="var(--svg-accent)" stroke-width="1.5"/>
            <text x="262" y="80" text-anchor="middle" ${T2}>${p.drum_rpm} rpm</text>
            <text x="280" y="140" text-anchor="middle" ${T2}>H0=${p.field_h0_ka_m} kA/m | phiT=${p.tailing_splitter_deg} deg | phiC=${p.middling_splitter_deg} deg</text>

            <line x1="332" y1="54" x2="515" y2="34" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="526" y="36" ${T1}>Tailings: ${m.tailings_yield_pct ?? "-"}%</text>

            <line x1="328" y1="86" x2="515" y2="76" stroke="var(--text-muted)" stroke-width="1.8" marker-end="url(#arr)"/>
            <text x="526" y="80" ${T1}>Middlings: ${m.middlings_yield_pct ?? "-"}%</text>

            <line x1="300" y1="118" x2="515" y2="118" ${A} marker-end="url(#arr-acc)"/>
            <text x="526" y="114" ${T1}>Magnetics: ${m.magnetics_yield_pct ?? "-"}% (${m.magnetics_tph ?? "-"} t/h)</text>
            <text x="526" y="131" ${T2}>Grade ${m.concentrate_grade_pct ?? "-"}% | Rec ${m.mag_mineral_recovery_pct ?? "-"}%</text>
          </svg>`;

      case "whims":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="WHIMS schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="74" x2="188" y2="74" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="58" ${T1}>Slurry Feed</text>
            <text x="20" y="92" ${T2}>${p.feed_tph} t/h | u=${p.slurry_velocity_m_s} m/s</text>

            <rect x="200" y="34" width="200" height="80" ${F}/>
            <rect x="215" y="18" width="170" height="16" fill="var(--accent-soft)" stroke="var(--svg-accent)" stroke-width="1.4"/>
            <rect x="215" y="114" width="170" height="16" fill="var(--accent-soft)" stroke="var(--svg-accent)" stroke-width="1.4"/>
            <text x="300" y="68" text-anchor="middle" ${T1}>Ferromagnetic Matrix</text>
            <text x="300" y="88" text-anchor="middle" ${T2}>H=${p.field_h_t} T | G=${m.effective_gradient_g_t ?? "-"} T | Lm=${p.matrix_loading}</text>

            <line x1="406" y1="54" x2="520" y2="54" ${A} marker-end="url(#arr-acc)"/>
            <text x="530" y="48" ${T1}>Magnetics Concentrate</text>
            <text x="530" y="65" ${T2}>${m.magnetics_tph ?? "-"} t/h | Rec ${m.paramag_recovery_pct ?? "-"}% | Grade ${m.concentrate_grade_pct ?? "-"}%</text>

            <line x1="406" y1="98" x2="520" y2="98" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="530" y="95" ${T1}>Non-Magnetics Tailing</text>
            <text x="530" y="112" ${T2}>${m.nonmag_tph ?? "-"} t/h (${m.nonmag_yield_pct ?? "-"}%)</text>
          </svg>`;

      case "flotation":
        return `
          <svg viewBox="0 0 760 150" role="img" aria-label="Froth flotation cell schematic">
            ${arrowHeadDefs()}
            <line x1="20" y1="84" x2="188" y2="84" ${A} marker-end="url(#arr-acc)"/>
            <text x="20" y="70" ${T1}>Conditioned Feed</text>
            <text x="20" y="102" ${T2}>${p.feed_solids_tph} t/h | ${p.feed_solids_pct}% sol</text>

            <rect x="195" y="34" width="196" height="88" ${F}/>
            <rect x="197" y="36" width="192" height="22" fill="var(--accent-soft)" opacity="0.9"/>
            <line x1="242" y1="14" x2="242" y2="104" ${S}/>
            <line x1="224" y1="104" x2="260" y2="104" ${S}/>
            <text x="318" y="51" text-anchor="middle" ${T2}>Froth (gamma=${p.froth_transmission})</text>
            <text x="318" y="82" text-anchor="middle" ${T2}>Vc=${p.cell_volume_m3} m3 | Air=${p.air_flow_m3_min}</text>
            <text x="293" y="138" text-anchor="middle" ${T2}>theta_T=${m.residence_time_min ?? "-"} min | Sav=${m.bubble_surface_s_av_m1 ?? "-"} m-1</text>

            <polyline points="392,46 520,46" ${A} marker-end="url(#arr-acc)"/>
            <text x="530" y="40" ${T1}>Concentrate (Froth)</text>
            <text x="530" y="58" ${T2}>${m.conc_solids_tph ?? "-"} t/h | Grade ${m.conc_grade_pct ?? "-"}% | Rec ${m.valuable_recovery_pct ?? "-"}%</text>

            <line x1="392" y1="98" x2="520" y2="98" ${SEC} marker-end="url(#arr-sec)"/>
            <text x="530" y="94" ${T1}>Tailings (Pulp)</text>
            <text x="530" y="112" ${T2}>${m.tail_solids_tph ?? "-"} t/h | Grade ${m.tail_grade_pct ?? "-"}%</text>
          </svg>`;

      default:
        return "";
    }
  }

  return { render };
})();
