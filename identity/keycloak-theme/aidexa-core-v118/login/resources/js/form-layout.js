(function(){
  'use strict';
  function layout(){
    const form=document.getElementById('kc-form-login');
    if(!form)return;
    const password=form.querySelector('#password');
    const toggle=form.querySelector('button[data-password-toggle][aria-controls="password"]');
    if(password && toggle){
      // Keep the original Keycloak input and button nodes and event listeners.
      let group=password.parentElement;
      while(group && group!==form && !group.contains(toggle))group=group.parentElement;
      if(group && group!==form)group.classList.add('aidexa-password-field');
    }
    const label=form.querySelector('label[for="password"]');
    const link=Array.from(form.querySelectorAll('a[href]')).find(a=>{
      try{const u=new URL(a.getAttribute('href'),location.href);return u.origin===location.origin && u.pathname.endsWith('/login-actions/reset-credentials');}catch(_){return false;}
    }) || form.querySelector('#aidexa-reset-help');
    if(label && link){
      const row=document.createElement('div');row.className='aidexa-label-row';
      label.before(row);row.append(label,link);link.classList.add('aidexa-reset-link');
    }
    const user=form.querySelector('#username');
    function directGroup(node){
      if(!node)return null;
      while(node.parentElement && node.parentElement!==form)node=node.parentElement;
      return node.parentElement===form ? node : null;
    }
    const ug=directGroup(user), pg=directGroup(password);
    if(ug && pg && ug!==pg && ug!==user && pg!==password){
      ug.classList.add('aidexa-user-group');pg.classList.add('aidexa-pass-group');form.classList.add('aidexa-compact-form');
      const userLabel=ug.querySelector('label[for="username"]');
      if(userLabel) user.placeholder=userLabel.textContent.trim();
    }
    const options=form.querySelector('#kc-form-options');
    const empty=directGroup(options);
    if(empty && empty!==ug && empty!==pg && !empty.querySelector('input:not([type=hidden]),button,a,select,textarea') && !empty.textContent.trim())empty.classList.add('aidexa-empty-options');
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',layout,{once:true});else layout();
})();
