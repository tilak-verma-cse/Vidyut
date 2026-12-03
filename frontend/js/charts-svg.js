// Interactive SVG Celestial & Astrology Renderers for Vidyut
window.VidyutSVG = (function () {
  const SIGN_SHORT = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"];
  const SIGN_GLYPH = ["♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓"];
  const SIGN_ELEM_BG = [
    "#FCE8E6", "#E6F4EA", "#E8F0FE", "#F3E8FD",
    "#FCE8E6", "#E6F4EA", "#E8F0FE", "#F3E8FD",
    "#FCE8E6", "#E6F4EA", "#E8F0FE", "#F3E8FD"
  ];
  const P_SHORT = {
    Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me",
    Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke"
  };
  const P_GLYPH = {
    Sun: "☉", Moon: "☽", Mercury: "☿", Venus: "♀", Mars: "♂",
    Jupiter: "♃", Saturn: "♄", Uranus: "♅", Neptune: "♆", Pluto: "♇"
  };

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function brandDoodleHeroSvg() {
    return `<svg class="floaty" width="176" height="82" viewBox="0 0 176 82" aria-hidden="true">
      <path d="M12 58 Q56 12 96 42 T164 20" fill="none" stroke="#4285F4" stroke-width="2.4" stroke-dasharray="5 5" stroke-linecap="round"/>
      <circle cx="34" cy="40" r="16" fill="#FBBC04" stroke="var(--border)" stroke-width="2.4"/>
      <path d="M34 15v6M34 59v6M9 40h6M53 40h6M16 22l4 4M48 54l4 4M16 58l4-4M48 26l4-4" stroke="#EA4335" stroke-width="2.2" stroke-linecap="round"/>
      <circle cx="29" cy="37" r="1.7" fill="#1d2026"/><circle cx="39" cy="37" r="1.7" fill="#1d2026"/>
      <path d="M29 44 Q34 48 39 44" fill="none" stroke="#1d2026" stroke-width="2" stroke-linecap="round"/>
      <circle cx="96" cy="40" r="13" fill="#4285F4" stroke="var(--border)" stroke-width="2.4"/>
      <ellipse cx="96" cy="40" rx="23" ry="6.5" transform="rotate(-20 96 40)" fill="none" stroke="#34A853" stroke-width="2.8"/>
      <path d="M145 20 A14 14 0 1 0 156 44 A11 11 0 1 1 145 20 Z" fill="#8B5CF6" stroke="var(--border)" stroke-width="2.2"/>
      <path d="M157 12 l2 4.5 4.5 2 -4.5 2 -2 4.5 -2-4.5 -4.5-2 4.5-2 z" fill="#FBBC04" stroke="var(--border)" stroke-width="1.3"/>
      <circle cx="66" cy="18" r="3" fill="#EA4335" stroke="var(--border)" stroke-width="1.4"/>
      <circle cx="128" cy="64" r="3.5" fill="#34A853" stroke="var(--border)" stroke-width="1.4"/>
    </svg>`;
  }

  function moonPhaseSvg(illumPct, phaseName) {
    const lit = Math.max(0, Math.min(100, illumPct || 0));
    const isWaxing = /Waxing|First|New/i.test(phaseName || "");
    const rx = Math.abs((lit - 50) / 50) * 26;
    const sweepTerm = lit >= 50 ? (isWaxing ? 0 : 1) : (isWaxing ? 1 : 0);
    const sweepOuter = isWaxing ? 1 : 0;
    const pathD = lit >= 98
      ? "M36 10 A26 26 0 1 1 35.9 10 Z"
      : lit <= 2
      ? ""
      : `M36 10 A26 26 0 0 ${sweepOuter} 36 62 A${rx.toFixed(1)} 26 0 0 ${sweepTerm} 36 10 Z`;
    return `<svg width="72" height="72" viewBox="0 0 72 72" aria-label="${esc(phaseName)}">
      <circle cx="36" cy="36" r="26" fill="#232B3D" stroke="var(--border)" stroke-width="2.5"/>
      ${pathD ? `<path d="${pathD}" fill="#FBBC04"/>` : ""}
      <circle cx="36" cy="36" r="26" fill="none" stroke="var(--border)" stroke-width="2.5"/>
    </svg>`;
  }

  function cosmicGaugeSvg(score) {
    const pct = Math.max(0, Math.min(100, score || 0));
    const color = pct >= 74 ? "#34A853" : (pct >= 54 ? "#FBBC04" : "#EA4335");
    const arcLen = 175.9;
    const dash = Math.round((pct / 100) * arcLen);
    return `<svg width="160" height="96" viewBox="0 0 160 96">
      <path d="M24 80 A56 56 0 0 1 136 80" fill="none" stroke="var(--dot)" stroke-width="13" stroke-linecap="round"/>
      <path d="M24 80 A56 56 0 0 1 136 80" fill="none" stroke="${color}" stroke-width="13" stroke-linecap="round" stroke-dasharray="${dash} 300"/>
      <text x="80" y="70" text-anchor="middle" font-family="Fredoka,sans-serif" font-size="27" font-weight="700" fill="var(--ink)">${score}</text>
      <text x="80" y="88" text-anchor="middle" font-size="10" font-weight="800" fill="var(--muted)">VIDYUT CHARGE</text>
    </svg>`;
  }

  function planetChipColor(dignity) {
    if (dignity === "Exalted") return "#34A853";
    if (dignity === "Own Sign") return "#4285F4";
    if (dignity === "Debilitated") return "#EA4335";
    return "var(--ink)";
  }

  function formatPlanetChip(name, g) {
    let tag = P_SHORT[name] || name.slice(0, 2);
    if (g.retro && name !== "Rahu" && name !== "Ketu") tag += "R";
    if (g.dignity === "Exalted") tag += "↑";
    else if (g.dignity === "Debilitated") tag += "↓";
    return tag;
  }

  function renderNorthIndianKundali(parashari, varga, selectedHouse) {
    const isD9 = varga === "D9";
    const isD10 = varga === "D10";
    const lagnaLon = parashari.lagna.lon;
    const d9LagnaSign = parashari.d9_lagna_sign ?? (() => {
      const s = parashari.lagna.sign;
      const d = lagnaLon % 30;
      const pada = Math.floor(d / (30 / 9));
      const start = { 0: 0, 1: 9, 2: 6, 3: 3 }[s % 4];
      return (start + pada) % 12;
    })();
    const baseSign = isD10 ? (parashari.d10_lagna_sign ?? parashari.lagna.sign) : (isD9 ? d9LagnaSign : parashari.lagna.sign);

    const byHouse = {};
    for (let h = 1; h <= 12; h++) byHouse[h] = [];
    Object.entries(parashari.grahas).forEach(([p, g]) => {
      const hh = isD10 ? (g.d10_house || g.house) : (isD9 ? g.d9_house : g.house);
      const dig = isD10 ? (g.d10_dignity || g.dignity) : (isD9 ? (g.d9_dignity || g.dignity) : g.dignity);
      byHouse[hh].push({ name: p, label: formatPlanetChip(p, { ...g, dignity: dig }), color: planetChipColor(dig) });
    });

    // Polygon definitions on 400x340 diamond chart
    const polyMap = {
      1:  "200,10 110,90 200,170 290,90",
      2:  "20,10 110,90 200,10",
      3:  "20,10 20,170 110,90",
      4:  "20,170 110,90 200,170 110,250",
      5:  "20,170 20,330 110,250",
      6:  "20,330 110,250 200,330",
      7:  "200,170 110,250 200,330 290,250",
      8:  "200,330 290,250 380,330",
      9:  "290,250 380,330 380,170",
      10: "200,170 290,90 380,170 290,250",
      11: "290,90 380,170 380,10",
      12: "200,10 290,90 380,10"
    };
    const centers = {
      1: [200, 88], 2: [110, 42], 3: [54, 90], 4: [110, 170],
      5: [54, 250], 6: [110, 298], 7: [200, 252], 8: [290, 298],
      9: [346, 250], 10: [290, 170], 11: [346, 90], 12: [290, 42]
    };

    let housesSvg = "";
    for (let h = 1; h <= 12; h++) {
      const signIdx = (baseSign + h - 1) % 12;
      const [cx, cy] = centers[h];
      const cls = selectedHouse === h ? "k-house selected" : "k-house";
      const pls = byHouse[h];
      const plText = pls.map((p, idx) => {
        const yOff = 14 + Math.floor(idx / 2) * 13;
        const xOff = pls.length > 1 ? ((idx % 2 === 0 ? -18 : 18)) : 0;
        const finalX = pls.length % 2 === 1 && idx === pls.length - 1 ? 0 : xOff;
        return `<text pointer-events="none" x="${cx + finalX}" y="${cy + yOff}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="700" fill="${p.color}">${esc(p.label)}</text>`;
      }).join("");
      housesSvg += `
        <polygon class="${cls}" data-house="${h}" points="${polyMap[h]}" fill="transparent" stroke="var(--border)" stroke-width="1.8"/>
        <text pointer-events="none" x="${cx}" y="${cy - 4}" text-anchor="middle" font-size="10" font-weight="800" fill="var(--muted)">S${h} · ${SIGN_SHORT[signIdx]}</text>
        ${plText}
      `;
    }

    return `<svg viewBox="0 0 400 340" aria-label="Diamond ${varga} Sky Map">
      <rect x="20" y="10" width="360" height="320" rx="8" fill="var(--surface)" stroke="var(--border)" stroke-width="2.6"/>
      ${housesSvg}
    </svg>`;
  }

  function renderSouthIndianKundali(parashari, varga, selectedHouse) {
    const isD9 = varga === "D9";
    const isD10 = varga === "D10";
    const lagnaLon = parashari.lagna.lon;
    const d9LagnaSign = parashari.d9_lagna_sign ?? (() => {
      const s = parashari.lagna.sign;
      const pada = Math.floor((lagnaLon % 30) / (30 / 9));
      return ({ 0: 0, 1: 9, 2: 6, 3: 3 }[s % 4] + pada) % 12;
    })();
    const lagnaSign = isD10 ? (parashari.d10_lagna_sign ?? parashari.lagna.sign) : (isD9 ? d9LagnaSign : parashari.lagna.sign);

    // 4x4 grid positions (col, row) for Pisces(11) -> Aquarius(10)
    const signCoords = {
      11: [0, 0], 0: [1, 0], 1: [2, 0], 2: [3, 0],
      3: [3, 1], 4: [3, 2], 5: [3, 3], 6: [2, 3],
      7: [1, 3], 8: [0, 3], 9: [0, 2], 10: [0, 1]
    };
    const bySign = {};
    for (let s = 0; s < 12; s++) bySign[s] = [];
    Object.entries(parashari.grahas).forEach(([p, g]) => {
      const sg = isD10 ? (g.d10_sign ?? g.sign) : (isD9 ? g.d9_sign : g.sign);
      const dig = isD10 ? (g.d10_dignity || g.dignity) : (isD9 ? (g.d9_dignity || g.dignity) : g.dignity);
      bySign[sg].push({ label: formatPlanetChip(p, { ...g, dignity: dig }), color: planetChipColor(dig) });
    });

    const w = 92, h = 78, ox = 16, oy = 14;
    let boxes = "";
    for (let s = 0; s < 12; s++) {
      const [col, row] = signCoords[s];
      const x = ox + col * w, y = oy + row * h;
      const houseNum = ((s - lagnaSign + 12) % 12) + 1;
      const cls = selectedHouse === houseNum ? "k-house selected" : "k-house";
      const pls = bySign[s].map((p, i) => {
        const px = x + 20 + (i % 3) * 26;
        const py = y + 36 + Math.floor(i / 3) * 16;
        return `<text pointer-events="none" x="${px}" y="${py}" text-anchor="middle" font-family="JetBrains Mono,monospace" font-size="11.5" font-weight="700" fill="${p.color}">${esc(p.label)}</text>`;
      }).join("");
      boxes += `
        <rect class="${cls}" data-house="${houseNum}" x="${x}" y="${y}" width="${w}" height="${h}" fill="${SIGN_ELEM_BG[s]}" fill-opacity="0.45" stroke="var(--border)" stroke-width="2"/>
        <text pointer-events="none" x="${x + 6}" y="${y + 14}" font-size="10" font-weight="800" fill="var(--muted)">${SIGN_SHORT[s]} · S${houseNum}</text>
        ${s === lagnaSign ? `<line pointer-events="none" x1="${x}" y1="${y + 18}" x2="${x + 18}" y2="${y}" stroke="var(--red)" stroke-width="2.2"/><text pointer-events="none" x="${x + w - 8}" y="${y + 14}" text-anchor="end" font-size="10" font-weight="800" fill="var(--red)">RISE</text>` : ""}
        ${pls}
      `;
    }

    return `<svg viewBox="0 0 400 340" aria-label="Square ${varga} Sky Map">
      <rect x="16" y="14" width="368" height="312" rx="8" fill="var(--surface)" stroke="var(--border)" stroke-width="2.6"/>
      ${boxes}
      <text x="200" y="162" text-anchor="middle" font-family="Fredoka,sans-serif" font-size="18" font-weight="700" fill="var(--ink)">Square ${varga === "D9" ? "Inner Layer" : "Core Sky"}</text>
      <text x="200" y="182" text-anchor="middle" font-size="11.5" font-weight="700" fill="var(--muted)">Anchor: ${esc(SIGN_SHORT[lagnaSign])} · Star Sky</text>
    </svg>`;
  }

  function renderHellenisticWheel(chart) {
    const hell = chart.hellenistic;
    const ascBase = hell.asc_sign * 30.0;
    const cx = 210, cy = 210, rOut = 188, rMid = 148, rIn = 104;

    // 0 deg at 9 o'clock (PI rad) going counterclockwise
    const angFor = (lon) => Math.PI - ((lon - ascBase) * Math.PI / 180.0);
    const pt = (r, a) => [cx + r * Math.cos(a), cy + r * Math.sin(a)];

    let wedges = "";
    for (let i = 0; i < 12; i++) {
      const s = (hell.asc_sign + i) % 12;
      const a1 = angFor(s * 30.0);
      const a2 = angFor((s + 1) * 30.0);
      const [x1o, y1o] = pt(rOut, a1);
      const [x2o, y2o] = pt(rOut, a2);
      const [x2m, y2m] = pt(rMid, a2);
      const [x1m, y1m] = pt(rMid, a1);
      const [lx, ly] = pt((rOut + rMid) / 2, angFor(s * 30.0 + 15.0));
      const [hx, hy] = pt(rMid - 12, angFor(s * 30.0 + 15.0));
      const [xi, yi] = pt(rIn, a1);

      wedges += `
        <path d="M${x1o.toFixed(1)} ${y1o.toFixed(1)} A${rOut} ${rOut} 0 0 0 ${x2o.toFixed(1)} ${y2o.toFixed(1)} L${x2m.toFixed(1)} ${y2m.toFixed(1)} A${rMid} ${rMid} 0 0 1 ${x1m.toFixed(1)} ${y1m.toFixed(1)} Z"
              fill="${SIGN_ELEM_BG[s]}" stroke="var(--border)" stroke-width="1.6"/>
        <line x1="${x1m.toFixed(1)}" y1="${y1m.toFixed(1)}" x2="${xi.toFixed(1)}" y2="${yi.toFixed(1)}" stroke="var(--dot)" stroke-width="1.2"/>
        <text x="${lx.toFixed(1)}" y="${(ly + 5).toFixed(1)}" text-anchor="middle" font-size="14" font-weight="700" fill="#1d2026">${SIGN_GLYPH[s]}</text>
        <text x="${hx.toFixed(1)}" y="${(hy + 4).toFixed(1)}" text-anchor="middle" font-size="9" font-weight="800" fill="var(--muted)">S${i + 1}</text>
      `;
    }

    // Aspect lines inside inner circle
    const aspColors = { Conjunction: "#FBBC04", Trine: "#34A853", Sextile: "#4285F4", Square: "#EA4335", Opposition: "#EA4335" };
    let aspectLines = "";
    (chart.western_aspects || []).slice(0, 18).forEach((asp) => {
      const pa = hell.ws_planets[asp.a], pb = hell.ws_planets[asp.b];
      if (!pa || !pb) return;
      const [x1, y1] = pt(rIn - 4, angFor(pa.lon));
      const [x2, y2] = pt(rIn - 4, angFor(pb.lon));
      aspectLines += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"
        stroke="${aspColors[asp.aspect] || '#888'}" stroke-width="1.5" stroke-opacity="0.65"
        ${asp.aspect === "Sextile" || asp.aspect === "Square" ? 'stroke-dasharray="4 3"' : ''}/>`;
    });

    // Plot planets + Fortune/Spirit with simple angular separation spreading
    const ptsList = Object.entries(hell.ws_planets).map(([name, info]) => ({
      name, glyph: P_GLYPH[name] || name[0], lon: info.lon, label: `${name} ${info.dms}`
    }));
    ptsList.push({ name: "Flow Point", glyph: "⊕", lon: hell.lot_of_fortune.lon, label: `Flow Point ${hell.lot_of_fortune.dms}` });
    ptsList.push({ name: "Drive Point", glyph: "❖", lon: hell.lot_of_spirit.lon, label: `Drive Point ${hell.lot_of_spirit.dms}` });
    ptsList.sort((a, b) => a.lon - b.lon);

    let lastA = -999;
    let planetsSvg = "";
    ptsList.forEach((p, idx) => {
      const a = angFor(p.lon);
      const radialShift = Math.abs(p.lon - lastA) < 9.0 ? ((idx % 2 === 0) ? -14 : 11) : 0;
      lastA = p.lon;
      const [px, py] = pt(rMid - 28 + radialShift, a);
      const [tx, ty] = pt(rIn, a);
      planetsSvg += `
        <line x1="${tx.toFixed(1)}" y1="${ty.toFixed(1)}" x2="${px.toFixed(1)}" y2="${py.toFixed(1)}" stroke="var(--muted)" stroke-width="0.9" stroke-opacity="0.5"/>
        <circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="11" fill="var(--surface)" stroke="var(--border)" stroke-width="1.6"/>
        <text x="${px.toFixed(1)}" y="${(py + 4).toFixed(1)}" text-anchor="middle" font-size="12.5" font-weight="800" fill="var(--ink)">${p.glyph}<title>${esc(p.label)}</title></text>
      `;
    });

    return `<svg viewBox="0 0 420 420" aria-label="Orbit Mandala & Aspect Wheel">
      <circle cx="${cx}" cy="${cy}" r="${rOut + 4}" fill="var(--surface)" stroke="var(--border)" stroke-width="2.5"/>
      ${wedges}
      <circle cx="${cx}" cy="${cy}" r="${rIn}" fill="var(--surface)" stroke="var(--border)" stroke-width="1.8"/>
      ${aspectLines}
      ${planetsSvg}
      <line x1="${cx - rOut - 6}" y1="${cy}" x2="${cx - rMid + 4}" y2="${cy}" stroke="#EA4335" stroke-width="2.6"/>
      <text x="${cx - rOut - 2}" y="${cy - 6}" font-size="10" font-weight="800" fill="#EA4335">RISE</text>
    </svg>`;
  }

  function renderHumanDesignBodyGraph(hd) {
    const defSet = new Set(hd.defined_centers || []);
    const activeChannels = new Set((hd.defined_channels || []).map((c) => c.channel));

    const centers = {
      Head: { x: 170, y: 38, color: "#FBBC04" },
      Ajna: { x: 170, y: 98, color: "#34A853" },
      Throat: { x: 170, y: 165, color: "#EA4335" },
      G: { x: 170, y: 235, color: "#FBBC04" },
      Heart: { x: 238, y: 266, color: "#EA4335" },
      Spleen: { x: 74, y: 318, color: "#8B5CF6" },
      Sacral: { x: 170, y: 326, color: "#EA4335" },
      "Solar Plexus": { x: 266, y: 318, color: "#4285F4" },
      Root: { x: 170, y: 404, color: "#8B5CF6" }
    };

    const links = [
      ["Head", "Ajna", ["64-47", "61-24", "63-4"]],
      ["Ajna", "Throat", ["17-62", "43-23", "11-56"]],
      ["Throat", "G", ["31-7", "8-1", "33-13", "20-10"]],
      ["Throat", "Spleen", ["20-57", "16-48"]],
      ["Throat", "Sacral", ["20-34"]],
      ["Throat", "Solar Plexus", ["35-36", "12-22"]],
      ["Throat", "Heart", ["45-21"]],
      ["G", "Spleen", ["10-57"]],
      ["G", "Sacral", ["10-34", "15-5", "2-14", "46-29"]],
      ["G", "Heart", ["25-51"]],
      ["Heart", "Spleen", ["26-44"]],
      ["Heart", "Solar Plexus", ["40-37"]],
      ["Spleen", "Sacral", ["57-34", "50-27"]],
      ["Spleen", "Root", ["32-54", "28-38", "18-58"]],
      ["Sacral", "Solar Plexus", ["59-6"]],
      ["Sacral", "Root", ["42-53", "3-60", "9-52"]],
      ["Solar Plexus", "Root", ["55-39", "30-41", "49-19"]]
    ];

    let wires = "";
    links.forEach(([a, b, chs]) => {
      const ca = centers[a], cb = centers[b];
      const active = chs.find((c) => activeChannels.has(c));
      wires += `<line x1="${ca.x}" y1="${ca.y}" x2="${cb.x}" y2="${cb.y}"
        stroke="${active ? '#1d2026' : 'var(--dot)'}" stroke-width="${active ? 5 : 2}"
        ${active ? "" : 'stroke-dasharray="4 3"'} stroke-linecap="round"/>`;
      if (active) {
        wires += `<line x1="${ca.x}" y1="${ca.y}" x2="${cb.x}" y2="${cb.y}" stroke="#FBBC04" stroke-width="2" stroke-linecap="round"/>`;
      }
    });

    function centerShape(name, cfg) {
      const isDef = defSet.has(name);
      const fill = isDef ? cfg.color : "var(--surface)";
      const textFill = isDef ? "#1d2026" : "var(--muted)";
      const { x, y } = cfg;
      let shape = "";
      if (name === "Head") shape = `<polygon points="${x},${y - 22} ${x - 24},${y + 18} ${x + 24},${y + 18}" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;
      else if (name === "Ajna") shape = `<polygon points="${x - 24},${y - 18} ${x + 24},${y - 18} ${x},${y + 22}" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;
      else if (name === "G") shape = `<polygon points="${x},${y - 25} ${x + 25},${y} ${x},${y + 25} ${x - 25},${y}" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;
      else if (name === "Heart") shape = `<polygon points="${x - 16},${y + 10} ${x + 18},${y + 16} ${x + 8},${y - 14}" fill="${fill}" stroke="var(--border)" stroke-width="2.2"/>`;
      else if (name === "Spleen") shape = `<polygon points="${x - 22},${y - 20} ${x - 22},${y + 20} ${x + 20},${y}" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;
      else if (name === "Solar Plexus") shape = `<polygon points="${x + 22},${y - 20} ${x + 22},${y + 20} ${x - 20},${y}" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;
      else shape = `<rect x="${x - 22}" y="${y - 20}" width="44" height="40" rx="7" fill="${fill}" stroke="var(--border)" stroke-width="2.4"/>`;

      const lblMap = {
        Head: "Head", Ajna: "Mind", Throat: "Voice", G: "Core",
        Heart: "Will", Spleen: "Sense", Sacral: "Fuel", "Solar Plexus": "Mood", Root: "Root"
      };
      const shortLbl = lblMap[name] || name;
      return `${shape}<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="9.5" font-weight="800" fill="${textFill}">${esc(shortLbl)}</text>`;
    }

    const shapesSvg = Object.entries(centers).map(([nm, cfg]) => centerShape(nm, cfg)).join("");

    return `<svg viewBox="0 0 340 440" aria-label="Vidyut Circuit Map">
      <rect x="8" y="8" width="324" height="424" rx="20" fill="var(--bg)" stroke="var(--border)" stroke-width="2"/>
      ${wires}
      ${shapesSvg}
    </svg>`;
  }

  function renderEnergyWaveSvg(curve, highlightMonthNum) {
    if (!curve || !curve.length) return "";
    const pts = curve.map((pt, i) => {
      const x = 40 + i * 62;
      const yPos = 135 - ((pt.score - 20) / 80) * 105;
      return { x, yPos, ...pt };
    });
    const poly = pts.map((p) => `${p.x},${p.yPos.toFixed(1)}`).join(" ");
    const area = `40,145 ${poly} ${pts[pts.length - 1].x},145`;
    return `<svg viewBox="0 0 760 175" aria-label="12-Month Cosmic Score Wave">
      <defs>
        <linearGradient id="vidyutWaveFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4285F4" stop-opacity="0.30"/>
          <stop offset="100%" stop-color="#4285F4" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      <line x1="28" y1="30" x2="735" y2="30" stroke="var(--dot)" stroke-dasharray="4 4"/>
      <line x1="28" y1="82" x2="735" y2="82" stroke="var(--dot)" stroke-dasharray="4 4"/>
      <polygon points="${area}" fill="url(#vidyutWaveFill)"/>
      <polyline fill="none" stroke="#4285F4" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" points="${poly}"/>
      ${pts.map((p) => {
        const hi = highlightMonthNum === p.month_num;
        const fill = hi ? "#EA4335" : (p.score >= 74 ? "#34A853" : "#FBBC04");
        return `
          <circle cx="${p.x}" cy="${p.yPos.toFixed(1)}" r="${hi ? 7 : 5.5}" fill="${fill}" stroke="var(--border)" stroke-width="2.2"/>
          <text pointer-events="none" x="${p.x}" y="${(p.yPos - 11).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="800" fill="var(--ink)">${p.score}</text>
          <text pointer-events="none" x="${p.x}" y="163" text-anchor="middle" font-size="11.5" font-weight="700" fill="${hi ? 'var(--blue)' : 'var(--muted)'}">${esc(p.month)}</text>
        `;
      }).join("")}
    </svg>`;
  }

  function renderWeeklyWaveSvg(days, selectedIdx) {
    if (!days || !days.length) return "";
    const pts = days.map((d, i) => {
      const x = 68 + i * 104;
      const yPos = 132 - ((d.score - 20) / 80) * 98;
      return { x, yPos, idx: i, ...d };
    });
    const poly = pts.map((p) => `${p.x},${p.yPos.toFixed(1)}`).join(" ");
    const area = `68,144 ${poly} ${pts[pts.length - 1].x},144`;
    return `<svg viewBox="0 0 760 182" aria-label="7-Day Cosmic Energy Wave">
      <defs>
        <linearGradient id="vidyutWeekFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#34A853" stop-opacity="0.30"/>
          <stop offset="100%" stop-color="#34A853" stop-opacity="0.03"/>
        </linearGradient>
      </defs>
      <line x1="36" y1="34" x2="724" y2="34" stroke="var(--dot)" stroke-dasharray="4 4"/>
      <line x1="36" y1="86" x2="724" y2="86" stroke="var(--dot)" stroke-dasharray="4 4"/>
      <polygon points="${area}" fill="url(#vidyutWeekFill)"/>
      <polyline fill="none" stroke="#34A853" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" points="${poly}"/>
      ${pts.map((p) => {
        const hi = selectedIdx === p.idx;
        const fill = hi ? "#EA4335" : (p.score >= 74 ? "#34A853" : (p.score >= 58 ? "#FBBC04" : "#8E5FF5"));
        return `
          <g style="cursor:pointer;" onclick="VidyutApp.inspectDay(${p.idx})">
            <rect x="${p.x - 42}" y="12" width="84" height="162" rx="12" fill="${hi ? 'rgba(251,188,4,0.16)' : 'transparent'}" stroke="${hi ? 'var(--yellow)' : 'none'}" stroke-width="1.8"/>
            ${hi ? `<circle cx="${p.x}" cy="${p.yPos.toFixed(1)}" r="12" fill="none" stroke="#FBBC04" stroke-width="2.4"/>` : ""}
            <circle cx="${p.x}" cy="${p.yPos.toFixed(1)}" r="${hi ? 7.5 : 6}" fill="${fill}" stroke="var(--border)" stroke-width="2.2"/>
            <text pointer-events="none" x="${p.x}" y="${(p.yPos - 13).toFixed(1)}" text-anchor="middle" font-size="12" font-weight="800" fill="var(--ink)">${p.score}</text>
            <text pointer-events="none" x="${p.x}" y="159" text-anchor="middle" font-size="11.5" font-weight="800" fill="${hi ? 'var(--blue)' : 'var(--ink)'}">${esc(p.weekday.slice(0, 3))}</text>
            <text pointer-events="none" x="${p.x}" y="172" text-anchor="middle" font-size="10" font-weight="600" fill="var(--muted)">${esc(p.date.slice(5))}</text>
          </g>
        `;
      }).join("")}
    </svg>`;
  }

  return {
    brandDoodleHeroSvg,
    moonPhaseSvg,
    cosmicGaugeSvg,
    renderNorthIndianKundali,
    renderSouthIndianKundali,
    renderHellenisticWheel,
    renderHumanDesignBodyGraph,
    renderEnergyWaveSvg,
    renderWeeklyWaveSvg,
  };
})();
