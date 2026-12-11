/* Integration adapter; not mounted into the approved V8 reference yet. No local demo fallback. */
export function startPeopleSync({onSnapshot,onError,interval=3000,fetcher=fetch}){
  let stopped=false,timer=null,controller=null,revision=null;
  const tick=async()=>{
    if(stopped)return;
    controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),10000);
    try{
      const r=await fetcher('/panel/people-v1/me',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
      if(!r.ok){const e=Error('Personel bilgileri alınamadı ('+r.status+')');e.status=r.status;throw e}
      const s=await r.json();if(stopped)return;
      const key=JSON.stringify([s.status,s.revision,s.orgRevision,s.tenure?.values,s.family?.map(x=>[x.id,x.remainingDays]),s.celebrations,s.social,s.calendarInbox,s.calendarUnread,s.content,s.calendar,s.city,s.development,s.support,s.feedback]);
      if(key!==revision){onSnapshot(s);revision=key}
    }catch(e){if(!stopped){revision=null;onError(e);if([401,403].includes(e.status))stopped=true}}
    finally{clearTimeout(timeout);if(!stopped)timer=setTimeout(tick,Math.max(1000,interval))}
  };tick();return ()=>{stopped=true;clearTimeout(timer);controller?.abort()};
}
