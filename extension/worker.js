importScripts("words.js");
chrome.runtime.onMessage.addListener((message,sender,reply)=>{
  if(message.kind!=="names"||!sender.tab)return;
  (async()=>{
    const key="tab"+sender.tab.id,entry=(await chrome.storage.session.get(key))[key];
    if(!entry?.code)return {active:false};
    const [port,token]=entry.code.split(".");
    const u=new URL(sender.url);
    let active=false,status;
    try{
      const result=await fetch("http://127.0.0.1:"+port+"/participants",{method:"POST",headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},body:JSON.stringify({url:u.origin+u.pathname,names:message.names})});
      active=result.ok;
      if(active) status=message.names.length?message.names.length+" "+t("seen"):t("openPanel");
      else if(result.status===409)status=t("otherRoom");
      else status=t("refused");
    }catch{status=t("unreachable");}
    const latest=(await chrome.storage.session.get(key))[key];
    if(latest?.code!==entry.code)return {active:false};
    await chrome.storage.session.set({[key]:{status,code:active?entry.code:null}});
    return {active};
  })().then(reply).catch(()=>reply({active:false}));
  return true;
});
chrome.tabs.onRemoved.addListener(id=>chrome.storage.session.remove("tab"+id));
