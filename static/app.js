const form=document.querySelector("#form"), submit=document.querySelector("#submit");
const statusBox=document.querySelector("#status"), statusText=document.querySelector("#statusText");
const errorBox=document.querySelector("#error"), results=document.querySelector("#results");
form.addEventListener("submit",async e=>{
 e.preventDefault(); errorBox.hidden=true;results.hidden=true;statusBox.hidden=false;submit.disabled=true;
 statusText.textContent="Downloading video, transcribing speech and selecting moments. First run may take several minutes.";
 try{
  const data=new FormData(form);
  const response=await fetch("/api/generate",{method:"POST",body:data});
  const result=await response.json();
  if(!response.ok) throw new Error(result.error||"Something went wrong.");
  document.querySelector("#videoTitle").textContent=result.title;
  document.querySelector("#clipCount").textContent=`${result.clips.length} CLIPS`;
  const grid=document.querySelector("#clipGrid");grid.innerHTML="";
  result.clips.forEach((clip,i)=>{
   const card=document.createElement("article");card.className="clip";
   const video=document.createElement("video");video.controls=true;video.playsInline=true;video.src=clip.url;
   const h=document.createElement("h3");h.textContent=`Clip ${i+1} · ${formatTime(clip.start)}–${formatTime(clip.end)}`;
   const p=document.createElement("p");p.textContent=clip.text||"Selected segment";
   const a=document.createElement("a");a.className="download";a.href=clip.url;a.textContent="Download MP4";
   card.append(video,h,p,a);grid.append(card);
  });
  results.hidden=false;results.scrollIntoView({behavior:"smooth"});
 }catch(err){errorBox.textContent=err.message;errorBox.hidden=false;}
 finally{statusBox.hidden=true;submit.disabled=false;}
});
function formatTime(s){return `${Math.floor(s/60)}:${String(s%60).padStart(2,"0")}`}
