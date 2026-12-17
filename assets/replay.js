"use strict";
(() => {
  const events = window.PLATON_EVENTS;
  const $ = id => document.getElementById(id);
  const screen = $("screen"), bubble = $("bubble");
  const pauseAtNote = $("pause-at-note"), speed = $("speed"), notes = $("notes");
  const L=document.documentElement.lang==="en"?{play:"Play",pause:"Pause",note:"Commentary: "}:{play:"再生",pause:"一時停止",note:"解説： "};
  let index=0, chars=0, timer=null, playing=false, noteShown=false;
  $("seek").max=events.length-1;
  const showPlay=on=>{const b=$("play"),label=on?L.pause:L.play;b.textContent=on?"⏸\ufe0e":"▶\ufe0e";b.title=label;b.setAttribute("aria-label",label);};
  let fastOn=false;
  const setFast=on=>{fastOn=on;$("fast").setAttribute("aria-pressed",String(on));};
  const stop=()=>{clearTimeout(timer);timer=null;playing=false;setFast(false);showPlay(false);};
  let scrollFrame=null, scrollStart=null, scrollFrom=0, scrollTarget=0;
  function followScroll(smooth){
    scrollTarget=Math.max(0,screen.scrollHeight-screen.clientHeight);
    if(!smooth){
      if(scrollFrame!==null)cancelAnimationFrame(scrollFrame);
      scrollFrame=null;scrollStart=null;screen.scrollTop=scrollTarget;return;
    }
    if(scrollFrame!==null)return;
    if(Math.abs(screen.scrollTop-scrollTarget)<1){screen.scrollTop=scrollTarget;return;}
    scrollFrom=screen.scrollTop;scrollStart=null;
    const step=now=>{
      if(scrollStart===null)scrollStart=now;
      const t=Math.min(1,(now-scrollStart)/300);
      screen.scrollTop=scrollFrom+(scrollTarget-scrollFrom)*(1-Math.pow(1-t,3));
      if(t<1){scrollFrame=requestAnimationFrame(step);}
      else{scrollFrame=null;scrollStart=null;}
    };
    scrollFrame=requestAnimationFrame(step);
  }
  const rows=[];
  let renderedIndex=-1;
  function rowFor(i){
    if(rows[i])return rows[i];
    const e=events[i],head=document.createElement("div"),line=document.createElement("div");
    head.className="speaker";head.textContent=e.speaker;line.className=e.strong?"line strong":"line";
    let images=null;
    if(e.images&&e.images.length){
      images=document.createElement("div");images.className="event-images";
      for(const image of e.images){
        const img=document.createElement("img");
        img.alt=image.alt;
        img.addEventListener("load",()=>{if(screen.contains(img)&&!images.hidden)followScroll(false);});
        img.src=image.src;images.append(img);
      }
    }
    return rows[i]={head,line,images};
  }
  function render(smooth=true){
    const top=screen.scrollTop;
    // Keep already loaded image elements mounted while the current text streams.
    if(renderedIndex!==index){
      const children=[];
      for(let i=0;i<=index;i++){
        const e=events[i],r=rowFor(i),past=i<index;
        r.head.classList.toggle("past",past);r.line.classList.toggle("past",past);
        if(past)r.line.textContent=e.text;
        children.push(r.head,r.line);
        if(r.images){r.images.hidden=!past;children.push(r.images);}
      }
      screen.replaceChildren(...children);renderedIndex=index;
    }
    const e=events[index],r=rowFor(index),letters=Array.from(e.text);
    r.line.textContent=letters.slice(0,chars).join("");
    if(r.images)r.images.hidden=chars<letters.length;
    bubble.hidden=!(notes.checked&&noteShown&&e.commentary);
    bubble.textContent=bubble.hidden?"":L.note+e.commentary;
    $("seek").value=index;$("count").textContent=(index+1)+" / "+events.length;
    $("prev").disabled=index===0;$("next").disabled=index===events.length-1;
    screen.scrollTop=top;
    followScroll(smooth);
  }
  function jump(i,complete=true,smooth=false){
    stop();index=Math.max(0,Math.min(events.length-1,i));
    chars=complete?Array.from(events[index].text).length:0;noteShown=complete;render(smooth);
  }
  function later(fn,ms){timer=setTimeout(fn,fastOn?0:ms/Number(speed.value));}
  function advance(){
    if(index===events.length-1){stop();return;}
    index++;chars=0;noteShown=false;render();tick();
  }
  function tick(){
    if(!playing)return;
    const e=events[index], length=Array.from(e.text).length, hold=e.hold_ms||0;
    if(chars<length){chars=fastOn?length:Math.min(length,chars+2);render();later(tick,22);return;}
    if(!noteShown&&notes.checked&&e.commentary){
      noteShown=true;render();
      if(pauseAtNote.checked){stop();return;}
      later(advance,Math.max(1800,e.commentary.length*80,hold));return;
    }
    later(advance,Math.max(e.images&&e.images.length?1800:500,hold));
  }
  function start(){
    if(index===events.length-1&&chars===Array.from(events[index].text).length)jump(0,false);
    playing=true;showPlay(true);
  }
  $("play").onclick=()=>{
    if(playing){stop();return;}
    start();tick();
  };
  $("fast").onclick=()=>{
    if(!playing)start();
    setFast(!fastOn);
    clearTimeout(timer);tick(); // 待っている途中でも、すぐ新しい速さで進める
  };
  $("reset").onclick=()=>jump(0,false);
  $("prev").onclick=()=>jump(index-1,true,true);
  $("next").onclick=()=>jump(index+1,true,true);
  $("seek").oninput=e=>jump(Number(e.target.value));
  notes.onchange=()=>render();
  jump(0,false);
})();
