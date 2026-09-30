/* delta - tela Celular: liga o acesso pela rede de casa e mostra o QR code que pareia o celular.
 * O QR code leva o endereco do PC na rede e a chave de pareamento (no fragmento #pair=, que nao vai ao servidor).
 * Controle so pelo PC: /api/mobile/status, /enable e /rotate sao bloqueados na porta do celular. */
'use strict';
(() => {
  const A = window.App;
  const { $, $$, esc, api, icon } = A;
  const V = A.V;
  const QR_LIB = 'https://cdn.jsdelivr.net/npm/qrcode-generator@1.4.4/qrcode.min.js';

  let qrLoading;
  /** Carrega a biblioteca de QR code sob demanda (so esta tela usa). */
  function loadQr() {
    if (window.qrcode) return Promise.resolve(window.qrcode);
    qrLoading ||= new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = QR_LIB;
      s.onload = () => resolve(window.qrcode);
      s.onerror = () => { qrLoading = null; reject(new Error('sem internet para gerar o QR code')); };
      document.head.appendChild(s);
    });
    return qrLoading;
  }

  async function drawQr(el, url) {
    try {
      const qrcode = await loadQr();
      const qr = qrcode(0, 'M');
      qr.addData(url);
      qr.make();
      el.innerHTML = qr.createSvgTag({ cellSize: 6, margin: 3, scalable: true });
      const svg = el.querySelector('svg');
      svg.style.cssText = 'width:100%;height:auto;background:#fff;border-radius:12px;display:block';
    } catch (e) {
      el.innerHTML = `<div class="empty" style="padding:16px">${esc(e.message)}. Digite o endereço abaixo no navegador do celular.</div>`;
    }
  }

  const steps = [
    'Deixe o celular no <b>mesmo Wi-Fi</b> do PC (o PC pode estar no cabo, no mesmo roteador).',
    'Na primeira vez, o Windows pergunta se o Python pode usar a rede: permita em <b>redes privadas</b>. Se o Wi-Fi estiver como rede pública no Windows, mude para privada.',
    'Aponte a câmera do celular para o QR code e abra o link.',
    'Instale na tela inicial: no iPhone, Safari › Compartilhar › <b>Adicionar à Tela de Início</b>; no Android, Chrome › menu › <b>Instalar app</b>.',
    'O PC precisa estar ligado com o delta aberto. Sem conexão, o celular mostra o que já foi aberto e envia suas respostas quando voltar.',
  ];

  async function viewPhone(pick = 0) {
    A.crumbs(['Celular']);
    V.innerHTML = `<div class="page">${A.spinner('Verificando a rede...')}</div>`;
    let st;
    try { st = await api.get('/api/mobile/status'); } catch (e) {
      V.innerHTML = `<div class="page"><section class="panel"><h2>Não consegui ler o estado</h2><pre class="out err">${esc(e.message)}</pre></section></div>`;
      return;
    }
    const url = st.urls[pick] || st.urls[0];
    const on = st.enabled && st.running;
    const addresses = st.addresses.length > 1 ? `<div class="row" style="flex-wrap:wrap;margin-top:10px">${st.addresses.map((ip, i) => `<button class="btn sm ${i === pick ? 'primary' : 'ghost'}" data-ip="${i}">${esc(ip)}${ip.startsWith('100.') ? ' (Tailscale)' : ''}</button>`).join('')}</div>
      <p class="dim" style="font-size:12.5px">O PC tem mais de uma rede. Se o celular não abrir, tente outro endereço.</p>` : '';
    V.innerHTML = `<div class="page">
      <div><div class="eyebrow">Recursos</div><h1>Celular</h1>
        <p class="lead">Quiz, cartões de revisão, guias, respostas escritas com feedback, roteiro AWS e tutor de IA no celular, pela rede de casa. O progresso é o mesmo daqui. Programar (SQL, Python, Spark) continua no PC.</p></div>
      <div class="grid-2">
        <section class="panel">
          <div class="panel-head"><h2>Acesso pelo celular</h2><b style="color:${on ? 'var(--ok)' : 'var(--muted)'}">${on ? 'Ligado' : 'Desligado'}</b></div>
          ${st.error ? `<pre class="out err">${esc(st.error)}</pre>` : ''}
          ${on ? `<div id="qr" style="max-width:280px;margin:4px auto 12px">${A.spinner('Gerando QR code...')}</div>
            <p style="text-align:center;margin:0"><code style="font-size:12.5px;word-break:break-all">${esc(url ? url.split('#')[0] : 'nenhum endereço de rede encontrado')}</code></p>${addresses}
            <div class="row" style="justify-content:center;margin-top:14px"><button class="btn ghost sm" id="ph-off">Desligar</button></div>`
          : `<p class="dim">Liga um segundo endereço do delta na porta ${st.port}, visível só na sua rede local, e mostra o QR code para parear o celular.</p>
            <button class="btn primary" id="ph-on">${icon('play')} Ligar acesso pelo celular</button>`}
        </section>
        <section class="panel"><div class="panel-head"><h2>Como usar</h2></div>
          <ol style="margin:0;padding-left:20px;display:grid;gap:8px">${steps.map((s) => `<li>${s}</li>`).join('')}</ol>
          <p class="dim" style="font-size:12.5px;margin-top:12px">Fora de casa: instale o <a href="https://tailscale.com/download" target="_blank" rel="noopener">Tailscale</a> no PC e no celular; o endereço 100.x aparece aqui como opção.</p>
        </section>
      </div>
      <section class="panel"><div class="panel-head"><h2>Segurança</h2></div>
        <p class="dim" style="margin-top:0">O QR code leva uma chave só sua: sem ela, o delta recusa qualquer pedido que chegue pela rede. Pelo celular, ele não roda código nem muda configurações. Mostre o QR code só para os seus aparelhos.</p>
        <button class="btn ghost sm" id="ph-rotate">${icon('reset')} Trocar a chave (desconecta os celulares pareados)</button>
      </section>
    </div>`;
    if (on && url) drawQr($('#qr'), url);
    else if (on) $('#qr').innerHTML = '<div class="empty">Nenhum endereço de rede local encontrado. O PC está conectado a uma rede?</div>';
    const toggle = async (enabled) => {
      try {
        await api.post('/api/mobile/enable', { enabled });
        A.toast(enabled ? 'Acesso pelo celular ligado.' : 'Acesso pelo celular desligado.', 'ok');
      } catch (e) { A.toast(esc(e.message), 'err'); }
      viewPhone();
    };
    $('#ph-on')?.addEventListener('click', () => toggle(true));
    $('#ph-off')?.addEventListener('click', () => toggle(false));
    $$('[data-ip]', V).forEach((b) => b.addEventListener('click', () => viewPhone(Number(b.dataset.ip))));
    $('#ph-rotate').onclick = async () => {
      if (!confirm('Trocar a chave? Os celulares já pareados vão precisar ler o QR code de novo.')) return;
      try { await api.post('/api/mobile/rotate'); A.toast('Chave trocada. Leia o QR code de novo no celular.', 'ok'); } catch (e) { A.toast(esc(e.message), 'err'); }
      viewPhone(pick);
    };
  }

  A.registerView(/^#\/celular$/, () => viewPhone());
})();
