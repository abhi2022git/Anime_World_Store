// IntersectionObserver: reveal .fade-up nicely
(function(){
  const els = document.querySelectorAll('.fade-up');
  if (!('IntersectionObserver' in window)) {
    els.forEach(el => el.classList.add('in-view'));
    return;
  }
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('in-view'); });
  }, {threshold: 0.08});
  els.forEach(el => io.observe(el));
})();

// Django messages -> Toasts
(function(){
  const wrap = document.getElementById('django-messages');
  if (!wrap) return;
  const nodes = wrap.querySelectorAll('div[data-text]');
  if (!nodes.length) return;
  const tc = document.getElementById('toast-container');
  nodes.forEach(n => {
    const level = (n.getAttribute('data-level') || 'info').split(' ')[0];
    const text = n.getAttribute('data-text');
    const t = document.createElement('div');
    t.className = `toast ${level}`;
    t.textContent = text;
    tc.appendChild(t);
    setTimeout(()=>{ t.style.opacity='0'; t.style.transform='translateY(-6px)'; }, 3500);
    setTimeout(()=>{ t.remove(); }, 4200);
  });
})();

(function(){
  const key='animestore.theme';
  const el=document.getElementById('theme-toggle');
  if(!el) return;
  const saved=localStorage.getItem(key)||'dark';
  document.documentElement.dataset.theme=saved;
  el.checked = saved === 'dark' ? true : false;
  el.addEventListener('change', ()=>{
    const val = el.checked ? 'dark' : 'light';
    document.documentElement.dataset.theme = val;
    localStorage.setItem(key, val);
  });
})();

// Auto-submit cart updates when qty is changed (nice UX)
(function(){
  const cartForm = document.querySelector('form[action*="cart/update"]');
  if (!cartForm) return;
  let timer = null;
  cartForm.querySelectorAll('input[type="number"]').forEach(inp => {
    inp.addEventListener('input', () => {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => cartForm.submit(), 600);
    });
  });
})();

// --- Simple testimonial slider ---
(function(){
  const slider = document.querySelector('.t-slider');
  if(!slider) return;
  const track = slider.querySelector('.t-track');
  const cards = Array.from(slider.querySelectorAll('.t-card'));
  const prev = slider.querySelector('.t-prev');
  const next = slider.querySelector('.t-next');
  const dotsWrap = slider.querySelector('.t-dots');

  let idx = 0;
  function go(i){
    idx = (i + cards.length) % cards.length;
    const card = cards[idx];
    track.scrollTo({left: card.offsetLeft - track.offsetLeft, behavior: 'smooth'});
    dotsWrap.querySelectorAll('button').forEach((d, di)=> d.classList.toggle('active', di===idx));
  }

  // dots
  cards.forEach((_, i)=>{
    const b = document.createElement('button');
    b.addEventListener('click', ()=>go(i));
    dotsWrap.appendChild(b);
  });
  dotsWrap.firstChild?.classList.add('active');

  prev.addEventListener('click', ()=>go(idx-1));
  next.addEventListener('click', ()=>go(idx+1));

  // autoplay
  if (slider.dataset.autoplay === 'true'){
    setInterval(()=>go(idx+1), 4000);
  }
})();

// --- Public toast hook so newsletter can trigger it ---
window.addEventListener('toast', (e)=>{
  const tc = document.getElementById('toast-container');
  const t = document.createElement('div');
  const level = e.detail.level || 'info';
  t.className = `toast ${level}`;
  t.textContent = e.detail.text || 'Done';
  tc.appendChild(t);
  setTimeout(()=>{ t.style.opacity='0'; t.style.transform='translateY(-6px)'; }, 2500);
  setTimeout(()=>{ t.remove(); }, 3200);
});
// --- Qty + / - controls with clamping ---
document.addEventListener('click', (e) => {
  const dec = e.target.closest('.qty-dec');
  const inc = e.target.closest('.qty-inc');
  if (!dec && !inc) return;

  const qty = e.target.closest('.qty');
  const inp = qty?.querySelector('input[type="number"]');
  if (!inp) return;

  const min = parseInt(inp.min || '1', 10);
  const max = parseInt(inp.getAttribute('data-max') || inp.max || '9999', 10);
  let val = parseInt(inp.value || '1', 10);

  if (inc) val = Math.min(max, val + 1);
  if (dec) val = Math.max(min, val - 1);

  inp.value = isNaN(val) ? min : val;
  // toggle disabled state at bounds
  qty.querySelector('.qty-dec')?.toggleAttribute('disabled', inp.value <= min);
  qty.querySelector('.qty-inc')?.toggleAttribute('disabled', inp.value >= max);
});

// Initialize disabled states on load
window.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.qty').forEach(qty => {
    const inp = qty.querySelector('input[type="number"]');
    const min = parseInt(inp.min || '1', 10);
    const max = parseInt(inp.getAttribute('data-max') || inp.max || '9999', 10);
    qty.querySelector('.qty-dec')?.toggleAttribute('disabled', inp.value <= min);
    qty.querySelector('.qty-inc')?.toggleAttribute('disabled', inp.value >= max);
  });
});

// Optional: quick feedback on submit (disable button briefly)
document.addEventListener('submit', (e) => {
  const form = e.target.closest('.card-actions');
  if (!form) return;
  const btn = form.querySelector('.add-btn');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Adding...';
    setTimeout(() => { btn.disabled = false; btn.textContent = 'Add to Cart'; }, 1500);
  }
});

// ---------- Wishlist (localStorage) ----------
(function(){
  const KEY = 'animestore.wishlist';
  const get = () => new Set(JSON.parse(localStorage.getItem(KEY) || '[]'));
  const save = (set) => localStorage.setItem(KEY, JSON.stringify(Array.from(set)));

  // init states
  const current = get();
  document.querySelectorAll('.wishlist-btn').forEach(btn => {
    const id = btn.dataset.pid;
    if (current.has(id)) btn.classList.add('wish-active');
    btn.addEventListener('click', () => {
      const s = get();
      if (s.has(id)) { s.delete(id); btn.classList.remove('wish-active'); }
      else { s.add(id); btn.classList.add('wish-active'); }
      save(s);
      window.dispatchEvent(new CustomEvent('toast',{detail:{level:'info',text: btn.classList.contains('wish-active') ? 'Added to wishlist ❤️' : 'Removed from wishlist'}}));
    });
  });
})();

// ---------- Quick View ----------
(function(){
  const modal = document.getElementById('qv-modal');
  const back  = document.getElementById('qv-backdrop');
  if(!modal || !back) return;

  const img   = document.getElementById('qv-image');
  const title = document.getElementById('qv-title');
  const price = document.getElementById('qv-price');
  const stock = document.getElementById('qv-stock');
  const desc  = document.getElementById('qv-desc');
  const form  = document.getElementById('qv-form');
  const qty   = document.getElementById('qv-qty');
  const detail= document.getElementById('qv-detail');

  function clamp(){
    const min = parseInt(qty.min || '1',10);
    const max = parseInt(qty.max || '9999',10);
    const v   = Math.max(min, Math.min(max, parseInt(qty.value||'1',10)));
    qty.value = isNaN(v) ? min : v;
  }

  // open modal
  document.addEventListener('click', (e)=>{
    const btn = e.target.closest('.quick-btn');
    if(!btn) return;

    title.textContent = btn.dataset.name || '';
    price.textContent = `₹${btn.dataset.price}`;
    desc.textContent  = btn.dataset.desc || '';
    stock.textContent = (parseInt(btn.dataset.stock||'0',10) > 0)
      ? `In stock: ${btn.dataset.stock}`
      : 'Out of stock';

    img.src = btn.dataset.image || '';
    img.alt = btn.dataset.name || '';

    // set form action + qty range
    form.action = btn.dataset.addurl || '#';
    const s = parseInt(btn.dataset.stock||'0',10);
    qty.min = 1;
    qty.value = 1;
    qty.max = Math.max(1, s);
    qty.toggleAttribute('disabled', s <= 0);
    form.querySelector('.add-btn')?.toggleAttribute('disabled', s <= 0);

    // detail link
    detail.href = btn.dataset.detailurl || '#';

    modal.hidden = false;
    back.hidden = false;
    document.body.style.overflow = 'hidden';
    clamp();
  });

  // close modal functions
  const close = ()=>{
    modal.hidden = true; back.hidden = true; document.body.style.overflow = '';
  };
  modal.querySelector('.qv-close')?.addEventListener('click', close);
  back.addEventListener('click', close);
  document.addEventListener('keydown', (e)=>{ if(e.key === 'Escape' && !modal.hidden) close(); });

  // qty +/- inside modal
  modal.addEventListener('click', (e)=>{
    const dec = e.target.closest('.qty-dec');
    const inc = e.target.closest('.qty-inc');
    if(!dec && !inc) return;
    let v = parseInt(qty.value||'1',10);
    const min = parseInt(qty.min||'1',10);
    const max = parseInt(qty.max||'9999',10);
    if(inc) v = Math.min(max, v+1);
    if(dec) v = Math.max(min, v-1);
    qty.value = v; clamp();
  });
})();

// Register page helpers: clear username, show/hide password, strength meter
// -------- Register UX: floating helpers, meter, caps, match, gate submit --------
// -------- Register UX: floating helpers, meter, caps, match, gate submit --------
// ---- Username availability (debounced) & password live checklist ----
(function(){
  const form  = document.getElementById('register-form');
  if(!form) return;

  const uname   = document.getElementById('id_username');
  const uCount  = document.getElementById('u-count');
  const uAvail  = document.getElementById('u-avail');

  const pw1     = document.getElementById('id_password1');
  const pw2     = document.getElementById('id_password2');
  const bar     = document.getElementById('pw-bar');
  const label   = document.getElementById('pw-label');
  const matchPill = document.getElementById('match-pill');
  const agree   = document.getElementById('agree');
  const submit  = document.getElementById('submit-btn');

  // debounce helper
  const debounce = (fn, ms=350) => {
    let t; return (...a)=>{ clearTimeout(t); t=setTimeout(()=>fn(...a), ms); };
  };

  // availability check
  const checkUsername = debounce(async (v)=>{
    if(!uAvail) return;
    const txt = v.trim();
    if(!txt){ uAvail.textContent="Enter a username"; uAvail.className="chip muted"; return; }
    uAvail.textContent="Checking…"; uAvail.className="chip muted";
    try{
      const url = new URL(window.location.origin + "{% url 'username_available' %}");
      url.searchParams.set("u", txt);
      const res = await fetch(url);
      const {available} = await res.json();
      if(available){ uAvail.textContent="Available ✓"; uAvail.className="chip ok"; }
      else { uAvail.textContent="Taken"; uAvail.className="chip bad"; }
    }catch{
      uAvail.textContent="Could not check"; uAvail.className="chip muted";
    }
  }, 350);

  // strength scoring & checklist
  const pwItems = {
    len:    (v)=> v.length>=8,
    upper:  (v)=> /[A-Z]/.test(v),
    lower:  (v)=> /[a-z]/.test(v),
    digit:  (v)=> /[0-9]/.test(v),
    symbol: (v)=> /[^A-Za-z0-9]/.test(v),
  };
  const listEls = {};
  document.querySelectorAll('#pw-list [data-pw]').forEach(li => { listEls[li.dataset.pw] = li; });

  const score = (v)=> Object.values(pwItems).reduce((s,fn)=> s + (fn(v)?1:0), 0); // 0..5
  const labelFor = (s)=> ['Very weak','Weak','Okay','Good','Strong','Excellent'][s];

  function updateUI(){
    // username count & availability
    if(uCount && uname.maxLength) uCount.textContent = `${uname.value.length}/${uname.maxLength}`;
    if(uname) checkUsername(uname.value);

    // password checklist
    const v = pw1.value || '';
    Object.entries(pwItems).forEach(([key, fn])=>{
      const ok = fn(v); if(listEls[key]) listEls[key].classList.toggle('ok', ok);
    });

    // strength bar
    const s = score(v);                        // 0..5
    const pct = [0,20,40,60,80,100][s];       // width
    bar.style.width = pct + '%';
    bar.classList.remove('weak','fair','good','strong');
    bar.classList.add(s<=1 ? 'weak' : s<=2 ? 'fair' : s<=3 ? 'good' : 'strong');
    label.textContent = `Strength: ${labelFor(s)}`;

    // match pill
    if(!pw2.value){
      matchPill.textContent = 'Type to confirm';
      matchPill.className = 'chip muted';
    } else if(pw1.value === pw2.value){
      matchPill.textContent = 'Passwords match ✓';
      matchPill.className = 'chip ok';
    } else {
      matchPill.textContent = 'Passwords do not match';
      matchPill.className = 'chip bad';
    }
        // 🔧 Add this visibility control inside the same function
    if (!document.activeElement || (document.activeElement.id !== 'id_password2' && !pw2.value)) {
      matchPill.style.display = 'none';
    } else {
      matchPill.style.display = 'inline-flex';
    }
    // enable submit gate
    const ok = uname.value.trim().length>0 && v.length>=8 && pw1.value===pw2.value && agree.checked;
    submit.disabled = !ok;
  }

  ['input','change','keyup'].forEach(ev=>{
    [uname,pw1,pw2,agree].forEach(el => el && el.addEventListener(ev, updateUI));
  });

  // Run once
  updateUI();
})();



