for(const e of document.querySelectorAll("[data-t]"))e.textContent=t(e.dataset.t);
const statusLine=document.querySelector("output");
async function current(){return (await chrome.tabs.query({active:true,currentWindow:true}))[0];}
async function showStatus(){
  const tab=await current(),entry=(await chrome.storage.session.get("tab"+tab.id))["tab"+tab.id];
  statusLine.textContent=entry?.status||t("idle");
}
function room(url){
  const u=new URL(url);
  return u.protocol==="https:" && ((u.hostname==="meet.google.com" && /^\/[a-z]{3}-[a-z]{4}-[a-z]{3}\/?$/.test(u.pathname)) ||
    (/(^|\.)zoom\.(us|com)$/.test(u.hostname) && /\/wc\/(?:join\/)?\d{9,11}(?:\/|$)/.test(u.pathname)));
}
document.querySelector("#start").onclick=async()=>{
  try{
    const tab=await current(),code=document.querySelector("#code").value.trim();
    if(!room(tab.url))throw Error(t("wrongTab"));
    if(!/^\d{1,5}\.[\w-]{32}$/.test(code))throw Error(t("wrongCode"));
    await chrome.storage.session.set({["tab"+tab.id]:{code,status:t("connecting")}});
    await chrome.scripting.executeScript({target:{tabId:tab.id},files:["observe.js"]});
    document.querySelector("#code").value="";await showStatus();
  }catch(e){statusLine.textContent=e.message;}
};
document.querySelector("#stop").onclick=async()=>{const tab=await current();await chrome.storage.session.remove("tab"+tab.id);};
chrome.storage.onChanged.addListener((_,area)=>{if(area==="session")showStatus();});
showStatus();
