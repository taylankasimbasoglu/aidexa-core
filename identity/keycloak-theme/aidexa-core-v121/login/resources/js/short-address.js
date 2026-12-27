(function () {
  'use strict';
  function apply() {
    const login=document.getElementById('kc-form-login');
    const otp=document.getElementById('kc-otp-login-form');
    const form=login && login.querySelector('input[type="password"]') ? login : otp && otp.querySelector('input[name="otp"]') ? otp : null;
    if (!form) return;
    const current=new URL(location.href);
    const raw=form.getAttribute('action') || '';
    if (!/^(?:\/auth\/|https:\/\/)/.test(raw)) return;
    const action=new URL(raw,current.href);
    if (action.origin!==current.origin || !action.pathname.startsWith('/auth/realms/aidexa/login-actions/')) return;
    if (current.searchParams.get('client_id')!=='aidexa-portal' && action.searchParams.get('client_id')!=='aidexa-portal') return;
    if (!current.pathname.startsWith('/auth/realms/aidexa/')) return;
    // The actual Keycloak form action, hidden fields, OIDC and PKCE are unchanged.
    // Refreshing /auth intentionally starts a new authorization request.
    // Resolve same-origin relative references against the original document URL.
    // Do not change absolute destinations, protocol parameters or form data.
    const changes=[];
    for (const el of document.querySelectorAll('form[action],a[href],script[src],link[href],img[src]')) {
      const key=el.hasAttribute('action')?'action':el.hasAttribute('href')?'href':'src';
      const value=el.getAttribute(key);
      if (!value || /^(?:\/|https?:\/\/|#|data:|mailto:|javascript:)/i.test(value)) continue;
      const resolved=new URL(value,current.href);
      if (resolved.origin!==current.origin) return;
      changes.push([el,key,resolved.href]);
    }
    for (const [el,key,value] of changes) el.setAttribute(key,value);
    try { history.replaceState(history.state,'','/auth'); } catch (_) { /* fall back to standard address */ }
  }
  if (document.readyState==='complete') apply(); else window.addEventListener('load',apply,{once:true});
})();
