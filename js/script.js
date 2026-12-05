/* ============================================================
   DualShock Pult Yoxlama — JavaScript (Gamepad API)
   ============================================================ */

(function () {
  'use strict';

  // ---------------------------------------------------------
  // Konfiqurasiya
  // ---------------------------------------------------------
  const DEADZONE = 0.15;           // Analog mərkəz boşluq zonası
  const TRIGGER_THRESHOLD = 0.15;  // Triqer basılma eşiği (0-1)
  const TEST_TIMEOUT_MS = 5000;    // Hər test addımı üçün məhdudiyyət

  // ---------------------------------------------------------
  // DOM elementləri
  // ---------------------------------------------------------
  const els = {
    // Header
    connDot: document.getElementById('conn-dot'),
    connText: document.getElementById('conn-text'),
    batteryCard: document.getElementById('battery-card'),
    batteryText: document.getElementById('battery-text'),
    batteryBar: document.getElementById('battery-bar'),

    // Panels
    btnConnect: document.getElementById('btn-connect'),
    connectPanel: document.getElementById('connect-panel'),
    controllerSection: document.getElementById('controller-section'),
    testPanel: document.getElementById('test-panel'),
    vibrationPanel: document.getElementById('vibration-panel'),
    batteryPanel: document.getElementById('battery-panel'),
    resultsPanel: document.getElementById('results-panel'),

    // Test UI
    stepCurrent: document.getElementById('step-current'),
    btnSkipTest: document.getElementById('btn-skip-test'),
    testBar: document.getElementById('test-bar'),
    testResult: document.getElementById('test-result'),

    // Vibration UI
    btnVibShort: document.getElementById('btn-vib-short'),
    btnVibLong: document.getElementById('btn-vib-long'),
    btnVibStop: document.getElementById('btn-vib-stop'),
    vibStatus: document.getElementById('vib-status'),

    // Battery manual
    batResult: document.getElementById('battery-manual-result'),

    // Analog hints
    dirLeft: document.getElementById('dir-left'),
    dirRight: document.getElementById('dir-right'),

    // Pressed list
    pressedListPanel: document.getElementById('pressed-list-panel'),
    pressedListText: document.getElementById('pressed-list-text'),

    // Raw diagnostika panel
    rawPanel: document.getElementById('raw-panel'),
    rawBtnText: document.getElementById('raw-btn-text'),
    rawAxisText: document.getElementById('raw-axis-text'),

    // SVG message elements ("basıldı" yazıları)
    msg: {
      cross: document.getElementById('msg-cross'),
      circle: document.getElementById('msg-circle'),
      square: document.getElementById('msg-square'),
      triangle: document.getElementById('msg-triangle'),
      l1: document.getElementById('msg-l1'),
      r1: document.getElementById('msg-r1'),
      l2: document.getElementById('msg-l2'),
      r2: document.getElementById('msg-r2'),
      l3: document.getElementById('msg-stick-left'),
      r3: document.getElementById('msg-stick-right'),
      share: document.getElementById('msg-share'),
      options: document.getElementById('msg-options'),
      ps: document.getElementById('msg-ps'),
      touchpad: document.getElementById('msg-touchpad'),
      dpadUp: document.getElementById('msg-dpad-up'),
      dpadDown: document.getElementById('msg-dpad-down'),
      dpadLeft: document.getElementById('msg-dpad-left'),
      dpadRight: document.getElementById('msg-dpad-right'),
    },

    // SVG button elements (pressed class üçün)
    svgBtn: {
      cross: document.getElementById('btn-cross'),
      circle: document.getElementById('btn-circle'),
      square: document.getElementById('btn-square'),
      triangle: document.getElementById('btn-triangle'),
      l1: document.getElementById('btn-l1'),
      r1: document.getElementById('btn-r1'),
      l2: document.getElementById('btn-l2'),
      r2: document.getElementById('btn-r2'),
      share: document.getElementById('btn-share'),
      options: document.getElementById('btn-options'),
      ps: document.getElementById('btn-ps'),
      touchpad: document.getElementById('btn-touchpad'),
      dpadUp: document.getElementById('btn-dpad-up'),
      dpadDown: document.getElementById('btn-dpad-down'),
      dpadLeft: document.getElementById('btn-dpad-left'),
      dpadRight: document.getElementById('btn-dpad-right'),
    },

    // Analog indicator elementləri
    stickLeftIndicator: document.getElementById('stick-left-indicator'),
    stickRightIndicator: document.getElementById('stick-right-indicator'),
    axisLeftText: document.getElementById('axis-left-text'),
    axisRightText: document.getElementById('axis-right-text'),

    // Cədvəllər
    tblWorking: document.getElementById('tbl-working'),
    tblProblems: document.getElementById('tbl-problems'),
    tblAll: document.getElementById('tbl-all'),
    emptyProblems: document.getElementById('empty-problems'),
  };

  // ---------------------------------------------------------
  // State — hər element üçün ayrı başlama holu
  // ---------------------------------------------------------
  let gamepad = null;
  let rafId = null;
  let connected = false;

  const state = {
    cross: false, circle: false, square: false, triangle: false,
    l1: false, r1: false, share: false, options: false,
    l3: false, r3: false, ps: false, touchpad: false,
    l2: false, r2: false,
    dpadUp: false, dpadDown: false, dpadLeft: false, dpadRight: false,
  };

  // Test modu
  let testMode = false;
  let testIndex = 0;
  let testStartedAt = 0;

  const TEST_SEQUENCE = [
    { id: 'cross', name: '× Cross', btn: 0 },
    { id: 'circle', name: '○ Circle', btn: 1 },
    { id: 'square', name: '□ Square', btn: 2 },
    { id: 'triangle', name: '△ Triangle', btn: 3 },
    { id: 'l1', name: 'L1', btn: 4 },
    { id: 'r1', name: 'R1', btn: 5 },
    { id: 'l2', name: 'L2 Triqer', btn: 6, isTrigger: true },
    { id: 'r2', name: 'R2 Triqer', btn: 7, isTrigger: true },
    { id: 'l3', name: 'L3 (Sol Analog Bas)', btn: 10 },
    { id: 'r3', name: 'R3 (Sağ Analog Bas)', btn: 11 },
    { id: 'share', name: 'Share', btn: 8 },
    { id: 'options', name: 'Options', btn: 9 },
    { id: 'dpadUp', name: 'D-Pad Yuxarı', btn: 14 },
    { id: 'dpadDown', name: 'D-Pad Aşağı', btn: 15 },
    { id: 'dpadLeft', name: 'D-Pad Sola', btn: 16 },
    { id: 'dpadRight', name: 'D-Pad Sağa', btn: 17 },
  ];

  // Nəticələr
  const results = {
    working: [],
    problems: [],
    all: [],
  };

  // ---------------------------------------------------------
  // Helper funksiyalar
  // ---------------------------------------------------------
  function setConnection(on, text) {
    connected = on;
    els.connDot.className = 'dot ' + (on ? 'dot-on' : 'dot-off');
    els.connText.textContent = text;
  }

  function showMsg(key, show) {
    const el = els.msg[key];
    if (!el) return;
    if (show) el.classList.add('show');
    else el.classList.remove('show');
  }

  function setBtnPressed(key, pressed) {
    const el = els.svgBtn[key];
    if (!el) return;
    if (pressed) el.classList.add('pressed');
    else el.classList.remove('pressed');
  }

  function moveStick(indicatorEl, textEl, x, y, hintEl) {
    const px = x * 26;
    const py = y * 26;
    indicatorEl.setAttribute('cx', px);
    indicatorEl.setAttribute('cy', py);

    const ax = Math.abs(x) < DEADZONE ? 0 : x;
    const ay = Math.abs(y) < DEADZONE ? 0 : y;
    textEl.textContent = `X:${ax.toFixed(2)} Y:${ay.toFixed(2)}`;

    if (hintEl) {
      if (x < -DEADZONE) hintEl.textContent = 'sola sürülür';
      else if (x > DEADZONE) hintEl.textContent = 'saga sürülür';
      else hintEl.textContent = '—';
    }
  }

  function clearAllVisuals() {
    Object.keys(state).forEach(key => {
      state[key] = false;
    });
    Object.values(els.svgBtn).forEach(el => {
      if (el) el.classList.remove('pressed');
    });
    Object.values(els.msg).forEach(el => {
      if (el) el.classList.remove('show');
    });
    els.stickLeftIndicator.setAttribute('cx', '0');
    els.stickLeftIndicator.setAttribute('cy', '0');
    els.stickRightIndicator.setAttribute('cx', '0');
    els.stickRightIndicator.setAttribute('cy', '0');
    els.axisLeftText.textContent = 'X:0 Y:0';
    els.axisRightText.textContent = 'X:0 Y:0';
    els.dirLeft.textContent = '—';
    els.dirRight.textContent = '—';
    els.pressedListPanel.style.display = 'none';
  }

  // ---------------------------------------------------------
  // Düyməyə basılıb basılmadığını yoxla
  // ---------------------------------------------------------
  function isButtonPressed(btn) {
    if (!btn) return false;
    return btn.pressed === true || btn.value > TRIGGER_THRESHOLD;
  }

  // ---------------------------------------------------------
  // BÜTÜN DÜYMƏLERİ OXU (0-17, D-pad 14-17 daxil)
  // ---------------------------------------------------------
  function processButtons(buttons) {
    const btnMap = {
      0: 'cross', 1: 'circle', 2: 'square', 3: 'triangle',
      4: 'l1', 5: 'r1',
      6: 'l2', 7: 'r2',
      8: 'share', 9: 'options',
      10: 'l3', 11: 'r3', 12: 'ps', 13: 'touchpad',
      14: 'dpadUp', 15: 'dpadDown', 16: 'dpadLeft', 17: 'dpadRight',
    };

    for (let i = 0; i < buttons.length; i++) {
      const key = btnMap[i];
      if (!key) continue;

      const pressed = isButtonPressed(buttons[i]);
      if (pressed !== state[key]) {
        setBtnPressed(key, pressed);
        showMsg(key, pressed);
        state[key] = pressed;
      }
    }
  }

  // ---------------------------------------------------------
  // AXİSLƏRİ OXU: L2/R2 axis fallback + analoglar
  // D-pad burada YOX — yalnız düymələrdən (14-17) idarə olunur.
  // Bu say yönlərin qarışmasının qarşısı alınır.
  // ---------------------------------------------------------
  function processAxes(buttons, axes) {
    // Analog mischələr
    const lx = axes[0] || 0;
    const ly = axes[1] || 0;
    const rx = axes[2] || 0;
    const ry = axes[3] || 0;

    moveStick(els.stickLeftIndicator, els.axisLeftText, lx, ly, els.dirLeft);
    moveStick(els.stickRightIndicator, els.axisRightText, rx, ry, els.dirRight);

    // ---- L2 / R2 triqerləri (button + axis fallback) ----
    const l2Btn = buttons[6] ? isButtonPressed(buttons[6]) : false;
    const l2Axis = (axes[4] || 0) > TRIGGER_THRESHOLD;
    const l2Pressed = l2Btn || l2Axis;

    const r2Btn = buttons[7] ? isButtonPressed(buttons[7]) : false;
    const r2Axis = (axes[5] || 0) > TRIGGER_THRESHOLD;
    const r2Pressed = r2Btn || r2Axis;

    if (l2Pressed !== state.l2) {
      setBtnPressed('l2', l2Pressed);
      showMsg('l2', l2Pressed);
      state.l2 = l2Pressed;
    }
    if (r2Pressed !== state.r2) {
      setBtnPressed('r2', r2Pressed);
      showMsg('r2', r2Pressed);
      state.r2 = r2Pressed;
    }
  }

  // Raw data panel yenilemə (diagnostika üçün)
  function updateRawPanel(buttons, axes) {
    if (!els.rawPanel) return;

    const btnActive = [];
    for (let i = 0; i < buttons.length; i++) {
      if (isButtonPressed(buttons[i])) btnActive.push(`${i}(${buttons[i].value.toFixed(2)})`);
    }

    const axisActive = [];
    for (let i = 0; i < axes.length; i++) {
      if (Math.abs(axes[i]) > DEADZONE) axisActive.push(`${i}(${axes[i].toFixed(2)})`);
    }

    els.rawBtnText.textContent = btnActive.length > 0 ? btnActive.join(', ') : '—';
    els.rawAxisText.textContent = axisActive.length > 0 ? axisActive.join(', ') : '—';
  }

  function updatePressedList(buttons) {
    const pressed = [];
    for (let i = 0; i < buttons.length; i++) {
      if (isButtonPressed(buttons[i])) pressed.push(i);
    }
    if (state.l2) pressed.push(6);
    if (state.r2) pressed.push(7);
    if (state.dpadUp) pressed.push(14);
    if (state.dpadDown) pressed.push(15);
    if (state.dpadLeft) pressed.push(16);
    if (state.dpadRight) pressed.push(17);

    if (pressed.length > 0) {
      els.pressedListPanel.style.display = 'block';
      els.pressedListText.textContent = pressed.join(', ');
    } else {
      els.pressedListPanel.style.display = 'none';
    }
  }

  // ---------------------------------------------------------
  // Döngü
  // ---------------------------------------------------------
  function readGamepad() {
    const gamepads = navigator.getGamepads();
    if (!gamepads || !gamepads[0]) {
      if (connected) {
        setConnection(false, 'Pult ayrıldı. Yenidən bağlayın.');
        connected = false;
        clearAllVisuals();
      }
      rafId = requestAnimationFrame(readGamepad);
      return;
    }

    const gp = gamepads[0];
    gamepad = gp;

    if (!connected) {
      setConnection(true, `Pult qoşulub: ${gp.id}`);
      els.batteryCard.style.display = 'flex';
      els.controllerSection.style.display = 'block';
      els.testPanel.style.display = 'block';
      els.vibrationPanel.style.display = 'block';
      els.batteryPanel.style.display = 'block';
      els.rawPanel.style.display = 'block';
    }

    processButtons(gp.buttons);
    processAxes(gp.buttons, gp.axes);
    updatePressedList(gp.buttons);
    updateRawPanel(gp.buttons, gp.axes);

    if (testMode) {
      checkTestStep(gp);
    }

    rafId = requestAnimationFrame(readGamepad);
  }

  function startLoop() {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = requestAnimationFrame(readGamepad);
  }

  function stopLoop() {
    if (rafId) cancelAnimationFrame(rafId);
    rafId = null;
  }

  // ---------------------------------------------------------
  // Bağlanma
  // ---------------------------------------------------------
  els.btnConnect.addEventListener('click', () => {
    const gamepads = navigator.getGamepads();
    let found = false;
    for (let i = 0; i < gamepads.length; i++) {
      if (gamepads[i]) { found = true; break; }
    }

    if (found) {
      startLoop();
    } else {
      setConnection(false, 'Pult tapılmadı. USB/Bluetooth ilə qoşduğunuzdan əmin olun.');
    }
  });

  window.addEventListener('gamepadconnected', (e) => {
    els.connectPanel.style.display = 'none';
    startLoop();
  });

  window.addEventListener('gamepaddisconnected', () => {
    setConnection(false, 'Pult ayrıldı.');
    stopLoop();
    clearAllVisuals();
    els.batteryCard.style.display = 'none';
    els.controllerSection.style.display = 'none';
    els.testPanel.style.display = 'none';
    els.vibrationPanel.style.display = 'none';
    els.batteryPanel.style.display = 'none';
    els.rawPanel.style.display = 'none';
    els.resultsPanel.style.display = 'none';
  });

  // ---------------------------------------------------------
  // Test Modu
  // ---------------------------------------------------------
  function updateTestUI() {
    if (testIndex >= TEST_SEQUENCE.length) {
      finishTest();
      return;
    }

    const step = TEST_SEQUENCE[testIndex];
    els.stepCurrent.textContent = step.name;
    const progress = ((testIndex) / TEST_SEQUENCE.length) * 100;
    els.testBar.style.width = `${progress}%`;
    els.testResult.style.display = 'none';
  }

  function checkTestStep(gp) {
    if (testIndex >= TEST_SEQUENCE.length) return;

    const step = TEST_SEQUENCE[testIndex];
    let pressed = false;

    if (step.isTrigger) {
      pressed = (gp.buttons[step.btn] ? isButtonPressed(gp.buttons[step.btn]) : false)
        || ((gp.axes[step.btn] || 0) > TRIGGER_THRESHOLD);
    } else if (step.id.startsWith('dpad')) {
      // D-pad — yalnız düymə 14-17 (axis fallback yox)
      pressed = gp.buttons[step.btn] ? isButtonPressed(gp.buttons[step.btn]) : false;
    } else {
      pressed = gp.buttons[step.btn] ? isButtonPressed(gp.buttons[step.btn]) : false;
    }

    if (pressed) {
      results.working.push({ name: step.name, status: '✅ İşləyir', note: 'basıldı' });
      results.all.push({ name: step.name, status: '✅ İşləyir', value: 'basıldı' });
      testIndex++;
      testStartedAt = Date.now();
      updateTestUI();
    } else if (Date.now() - testStartedAt > TEST_TIMEOUT_MS) {
      results.problems.push({
        name: step.name,
        type: 'Cavab vermir',
        note: `${step.name} düymesidir. ${TEST_TIMEOUT_MS / 1000} saniyə boyunca basılmayı yoxlayıb cavab verməyib.`
      });
      results.all.push({ name: step.name, status: '❌ Problem', value: 'cavab verməyib' });
      testIndex++;
      testStartedAt = Date.now();
      updateTestUI();
    }
  }

  function finishTest() {
    testMode = false;
    els.testBar.style.width = '100%';
    els.testResult.style.display = 'block';

    const problemCount = results.problems.length;
    if (problemCount === 0) {
      els.testResult.textContent = '🎉 Bütün testlər uğurla keçdi! Heç bir problem tapılmadı.';
      els.testResult.style.color = 'var(--success)';
      els.testResult.style.background = '#064e3b';
      els.testResult.style.borderColor = 'var(--success)';
    } else {
      els.testResult.textContent = `⚠️ Test bitdi. ${problemCount} elementdə problem tapıldı.`;
      els.testResult.style.color = 'var(--danger)';
      els.testResult.style.background = '#7f1d1d';
      els.testResult.style.borderColor = 'var(--danger)';
    }

    els.testPanel.style.display = 'none';
    els.resultsPanel.style.display = 'block';
    renderResults();
  }

  // ---------------------------------------------------------
  // Battery (manuel klubu üçün qeyd)
  // ---------------------------------------------------------
  document.querySelectorAll('.bat-sel').forEach(btn => {
    btn.addEventListener('click', () => {
      const val = btn.getAttribute('data-val');
      document.querySelectorAll('.bat-sel').forEach(b => b.classList.remove('btn-primary'));
      btn.classList.add('btn-primary');
      els.batteryText.textContent = val + '%';
      els.batteryBar.style.width = val + '%';
      els.batteryBar.className = 'battery-bar';
      if (val < 25) els.batteryBar.classList.add('low');
      if (val === '0') els.batteryBar.classList.add('critical');

      if (val === '0') {
        els.batResult.textContent = 'Baqrımalı critical səviyyədə — pulti sərf etmək məsləhət görülür.';
        els.batResult.style.color = 'var(--danger)';
      } else if (val < 25) {
        els.batResult.textContent = 'Baqrımalı azdur, şərdbinə salın.';
        els.batResult.style.color = 'var(--warning)';
      } else {
        els.batResult.textContent = 'Baqrımalı səviyyəsi normal.';
        els.batResult.style.color = 'var(--success)';
      }
    });
  });

  // ---------------------------------------------------------
  // Vibration Test (GamepadHapticActuator)
  // ---------------------------------------------------------
  function stopVibration() {
    if (gamepad && gamepad.vibrationActuator) {
      try { gamepad.vibrationActuator.cancel(); } catch (e) {}
    }
    els.vibStatus.textContent = 'Vibration dayandırıldı.';
    els.vibStatus.style.color = 'var(--muted)';
  }

  els.btnVibShort.addEventListener('click', () => {
    if (!gamepad || !gamepad.vibrationActuator) {
      els.vibStatus.textContent = 'Bu brauzer/pult vibrationu dəstəkmir.';
      els.vibStatus.style.color = 'var(--danger)';
      return;
    }
    stopVibration();
    gamepad.vibrationActuator.playEffect('dual-rumble', { startDelay: 0, duration: 200, weakMagnitude: 1.0, strongMagnitude: 1.0 })
      .then(() => {
        els.vibStatus.textContent = 'Qısa vibration yapıldı (200ms).';
        els.vibStatus.style.color = 'var(--success)';
      })
      .catch(() => {
        els.vibStatus.textContent = 'Vibration başa çatmadı.';
        els.vibStatus.style.color = 'var(--danger)';
      });
  });

  els.btnVibLong.addEventListener('click', () => {
    if (!gamepad || !gamepad.vibrationActuator) {
      els.vibStatus.textContent = 'Bu brauzer/pult vibrationu dəstəkmir.';
      els.vibStatus.style.color = 'var(--danger)';
      return;
    }
    stopVibration();
    gamepad.vibrationActuator.playEffect('dual-rumble', { startDelay: 0, duration: 800, weakMagnitude: 0.8, strongMagnitude: 1.0 })
      .then(() => {
        els.vibStatus.textContent = 'Uzun vibration yapıldı (800ms).';
        els.vibStatus.style.color = 'var(--success)';
      })
      .catch(() => {
        els.vibStatus.textContent = 'Vibration başa çatmadı.';
        els.vibStatus.style.color = 'var(--danger)';
      });
  });

  els.btnVibStop.addEventListener('click', stopVibration);

  // ---------------------------------------------------------
  // Nəticələri render et
  // ---------------------------------------------------------
  function renderResults() {
    els.tblWorking.innerHTML = '';
    results.working.forEach(item => {
      const tr = document.createElement('tr');
      tr.innerHTML = `<td>${item.name}</td><td class="status-ok">${item.status}</td><td>${item.note}</td>`;
      els.tblWorking.appendChild(tr);
    });

    els.tblProblems.innerHTML = '';
    if (results.problems.length === 0) {
      els.emptyProblems.style.display = 'block';
    } else {
      els.emptyProblems.style.display = 'none';
      results.problems.forEach(item => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${item.name}</td><td class="status-problem">${item.type}</td><td>${item.note}</td>`;
        els.tblProblems.appendChild(tr);
      });
    }

    els.tblAll.innerHTML = '';
    results.all.forEach(item => {
      const tr = document.createElement('tr');
      const cls = item.status.includes('✅') ? 'status-ok' : 'status-problem';
      tr.innerHTML = `<td>${item.name}</td><td class="${cls}">${item.status}</td><td>${item.value}</td>`;
      els.tblAll.appendChild(tr);
    });
  }

  // ---------------------------------------------------------
  // Tab / Export / Global
  // ---------------------------------------------------------
  function showTab(evt, tabName) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    if (evt && evt.currentTarget) evt.currentTarget.classList.add('active');

    document.querySelectorAll('.tab-content').forEach(c => c.style.display = 'none');
    const target = document.getElementById('tab-' + tabName);
    if (target) target.style.display = 'block';
  }

  function exportResults() {
    const lines = [];
    lines.push('=== DualShock Pult Yoxlama Nəticəsi ===');
    lines.push('Tarix: ' + new Date().toLocaleString('az-AZ'));
    lines.push('----------------------------------------');
    lines.push('✅ İşləyən Elementler:');
    if (results.working.length === 0) lines.push('  (yoxdur)');
    results.working.forEach(i => lines.push(`  - ${i.name}: ${i.note}`));
    lines.push('');
    lines.push('❌ Problemlər:');
    if (results.problems.length === 0) {
      lines.push('  Heç bir problem tapılmadı.');
    } else {
      results.problems.forEach(i => lines.push(`  - ${i.name}: ${i.type} — ${i.note}`));
    }
    lines.push('');
    lines.push('📋 Bütün Elementlər:');
    results.all.forEach(i => lines.push(`  - ${i.name}: ${i.status} (${i.value})`));
    lines.push('');
    lines.push('🔋 Battery (manuel): ' + els.batteryText.textContent);

    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `dualshock_yoxlama_${new Date().toISOString().slice(0,10)}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  // ---------------------------------------------------------
  // Skip test düyməsi
  // ---------------------------------------------------------
  els.btnSkipTest.addEventListener('click', () => {
    if (testIndex < TEST_SEQUENCE.length) {
      const step = TEST_SEQUENCE[testIndex];
      results.problems.push({
        name: step.name,
        type: 'Keçilib',
        note: 'Operator bu elementi yoxlamayı buraxdı.'
      });
      results.all.push({ name: step.name, status: '⚠️ Keçildi', value: '—' });
      testIndex++;
      testStartedAt = Date.now();
      updateTestUI();
    }
  });

  // Global əmsal (HTML onclick üçün)
  window.showTab = showTab;
  window.exportResults = exportResults;

  // ---------------------------------------------------------
  // Başlangıç
  // ---------------------------------------------------------
  clearAllVisuals();

})();