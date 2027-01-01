/* KAR-060: Tasarım Kuralları Kitabı; arama, seçili bölüm, yazdırma. Ağ çağrısı yoktur. */
(function(){
'use strict';
var q=document.querySelector('.k-ara-kutu input'),yok=document.querySelector('.k-yok'),bol=[].slice.call(document.querySelectorAll('.k-bolum')),nav=[].slice.call(document.querySelectorAll('.k-nav a'));
var k=function(s){return s.toLocaleLowerCase('tr-TR')};
q.addEventListener('input',function(){var t=k(q.value.trim()),v=0;bol.forEach(function(b){var n=0,ad=t&&k(b.querySelector('h2').textContent).indexOf(t)>-1;b.querySelectorAll('[data-kural]').forEach(function(l){var g=!t||ad||k(l.textContent).indexOf(t)>-1;l.hidden=!g;if(g)n++});b.hidden=!n;v+=n;var o=b.querySelector('[data-ornek]');if(o)o.hidden=!!t&&!ad});yok.hidden=v>0;document.querySelector('.k-kapak').hidden=!!t});
var sec=function(){var y=160,a=bol[0];bol.forEach(function(b){if(!b.hidden&&b.getBoundingClientRect().top<y)a=b});if(innerHeight+scrollY>=document.documentElement.scrollHeight-4)a=bol[bol.length-1];nav.forEach(function(n){n.classList.toggle('sec',n.hash==='#'+a.id)})};addEventListener('scroll',sec,{passive:true});sec();
document.querySelectorAll('.ui-switch').forEach(function(s){s.addEventListener('click',function(){s.setAttribute('aria-checked',s.getAttribute('aria-checked')!=='true')})});
document.querySelectorAll('.ax-suz').forEach(function(s){s.addEventListener('click',function(){s.parentNode.querySelectorAll('.ax-suz').forEach(function(x){x.setAttribute('aria-pressed',x===s)})})});
document.getElementById('yazdir').addEventListener('click',function(){print()});})();
