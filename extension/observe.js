(async()=>{
  if(globalThis.hushObserver)clearTimeout(globalThis.hushObserver);
  const selectors=location.hostname==="meet.google.com"?
    ["[data-participant-id] [data-self-name]","[data-participant-id] [data-participant-name]","[data-participant-id] .zWGUib","[data-requested-participant-id] .zWGUib","[data-participant-id][data-self-name]"]:
    [".participants-item__display-name",".participants-item__name-section .display-name",".participants-li .participants-item__name",".video-avatar__avatar-name",".video-avatar__avatar-name-text"];
  async function scan(){
    const nodes=document.querySelectorAll(selectors.join(","));
    const names=[...new Set([...nodes].filter(n=>n.getClientRects().length).map(n=>(n.dataset.selfName||n.dataset.participantName||n.textContent).trim()).filter(Boolean))].slice(0,500);
    try{
      const result=await chrome.runtime.sendMessage({kind:"names",names});
      if(result?.active)globalThis.hushObserver=setTimeout(scan,3500);
    }catch{}
  }
  await scan();
})();
