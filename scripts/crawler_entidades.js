(async () => {
  // ─── configuración ──────────────────────────────────────────────────────
  const GRID    = '#MasterGC_ContentBlockHolder_gvEntidades';
  const TARGET  = 'MasterGC$ContentBlockHolder$gvEntidades';
  const DELAY   = 300;   // ms extra tras el endRequest de MS AJAX
  const TIMEOUT = 20000; // ms máximo de espera por página (fallback)
  const MAX_PAG = 999;   // límite de seguridad

  window.guatecomprasData = window.guatecomprasData || [];

  // ─── extrae filas visibles incluyendo nombre de entidad (tituloAcordeon) ─
  function extractPage() {
    const rows = [];
    const allRows = [...document.querySelectorAll(`${GRID} tr`)];
    let currentEntityName = '';

    for (const tr of allRows) {
      // Fila de encabezado de entidad: <b class="tituloAcordeon"><a>Nombre</a></b>
      const entityAnchor = tr.querySelector('b.tituloAcordeon a');
      if (entityAnchor) {
        currentEntityName = entityAnchor.textContent.trim();
        continue;
      }

      if (!tr.classList.contains('FilaTablaDetalle')) continue;

      const td = tr.querySelectorAll('td');
      const a  = td[2]?.querySelector('a');
      rows.push({
        entidad_nombre : currentEntityName,
        entidad_id     : td[0]?.textContent.trim() ?? '',
        unidad_id      : td[1]?.textContent.trim() ?? '',
        nombre         : a?.textContent.trim() ?? td[2]?.textContent.trim() ?? '',
        url            : a?.href ?? '',
      });
    }
    return rows;
  }

  // ─── espera fin de postback via Sys.WebForms.PageRequestManager ─────────
  // PageRequestManager dispara endRequest exactamente cuando MS AJAX termina
  // de parsear la respuesta y actualizar el DOM — más confiable que MutationObserver.
  function waitForUpdate() {
    return new Promise((resolve, reject) => {
      let settled = false;

      const finish = (err) => {
        if (settled) return;
        settled = true;
        try { prm.remove_endRequest(onEnd); } catch (_) {}
        if (err) reject(err);
        else setTimeout(resolve, DELAY);
      };

      // Fallback: si PageRequestManager no existe o no dispara, usamos XHR intercept
      let prm;
      try {
        prm = Sys.WebForms.PageRequestManager.getInstance();
      } catch (_) {
        prm = null;
      }

      if (prm) {
        const onEnd = (sender, args) => {
          if (args.get_error()) {
            args.set_errorHandled(true);
            finish(new Error(args.get_error().message));
          } else {
            finish();
          }
        };
        prm.add_endRequest(onEnd);
        setTimeout(() => finish(), TIMEOUT);
      } else {
        // Fallback: interceptar XMLHttpRequest si MS AJAX no está disponible
        const origOpen  = XMLHttpRequest.prototype.open;
        const origSend  = XMLHttpRequest.prototype.send;
        let patched = false;

        const patch = () => {
          if (patched) return;
          patched = true;
          XMLHttpRequest.prototype.open = origOpen;
          XMLHttpRequest.prototype.send = origSend;
        };

        XMLHttpRequest.prototype.send = function (...args) {
          this.addEventListener('loadend', () => { patch(); setTimeout(resolve, DELAY + 500); });
          origSend.apply(this, args);
        };

        setTimeout(() => { patch(); resolve(); }, TIMEOUT);
      }
    });
  }

  // ─── número de página más alto visible en el paginador ──────────────────
  function maxVisiblePage() {
    const nums = [];
    document.querySelectorAll(`${GRID} a`).forEach(a => {
      const m = (a.getAttribute('href') || '').match(/Page\$(\d+)/i);
      if (m) nums.push(+m[1]);
    });
    const pagerRow = document.querySelector(`${GRID} tr:last-child`);
    pagerRow?.querySelectorAll('span, b').forEach(el => {
      const n = +el.textContent.trim();
      if (Number.isFinite(n) && n > 0 && n < 10000) nums.push(n);
    });
    return nums.length ? Math.max(...nums) : 1;
  }

  // ─── main ────────────────────────────────────────────────────────────────
  let page      = 1;
  let prevFirst = null;
  let rows      = extractPage();

  if (!rows.length) {
    console.error('❌ No se encontraron filas. ¿Estás en la página correcta?');
    return;
  }

  window.guatecomprasData.push(...rows);
  prevFirst = rows[0].entidad_id + '|' + rows[0].unidad_id;
  console.log(`📄 Pág 1 (max visible: ${maxVisiblePage()}) → ${rows.length} filas | Total: ${window.guatecomprasData.length}`);

  while (page < MAX_PAG) {
    page++;

    const wait = waitForUpdate();
    __doPostBack(TARGET, `Page$${page}`);
    await wait;

    rows = extractPage();
    const fingerprint = rows[0]?.entidad_id + '|' + rows[0]?.unidad_id;

    // Fin: sin filas o el grid no cambió (última página repetida)
    if (!rows.length || fingerprint === prevFirst) {
      console.log(`✅ Fin de paginación en pág ${page - 1}. Total: ${window.guatecomprasData.length}`);
      break;
    }

    prevFirst = fingerprint;
    window.guatecomprasData.push(...rows);
    console.log(`📄 Pág ${page} (max visible: ${maxVisiblePage()}) → ${rows.length} filas | Total: ${window.guatecomprasData.length}`);
  }

  console.log(`\n🎉 Extracción completa: ${window.guatecomprasData.length} unidades compradoras.`);
  console.log('📋 Para exportar → copy(JSON.stringify(window.guatecomprasData))');
})();
