"use strict";
(() => {
  const events = window.PLATON_EVENTS;
  const $ = id => document.getElementById(id);
  const screen = $("screen"), bubble = $("bubble");
  const pauseAtNote = $("pause-at-note"), speed = $("speed"), notes = $("notes");
  const L=document.documentElement.lang==="en"?{play:"Play",pause:"Pause",note:"Commentary: "}:{play:"再生",pause:"一時停止",note:"解説： "};
  let index=0, chars=0, timer=null, playing=false, noteShown=false;
  let fastOn=false;
  // 画像は、文を読み終えてから出す。先に出すと、文を画面の外へ押し出す。
  // 0: 文を読んでいる（画像は隠す） 1: 画像を見せている 2: 見せ終えた、または画像が無い
  let picture=2;
  const resetPicture=shown=>{const images=events[index].images;picture=shown||!(images&&images.length)?2:0;};
  const english=document.documentElement.lang==="en";
  // ほかのページの iframe に埋め込むとき（index.html?embed）は、再生に要るものだけを見せる
  const embed=/[?&]embed\b/.test((window.location&&window.location.search)||"");
  if(embed){
    document.documentElement.classList.add("embed");
    // 埋め込んだページが暗い配色に対応していなければ、こちらも明るい配色にする。白いページに黒い四角が浮かないように
    try{if(!/dark/.test(window.getComputedStyle(window.parent.document.documentElement).colorScheme||""))document.documentElement.classList.add("light");}catch(_){}
    if(window.ResizeObserver)new window.ResizeObserver(()=>fitFrame()).observe(document.querySelector("main"));
  }
  // 同じサイトに埋め込まれたら、枠の高さを中身に合わせる。読んでいる途中で動かないよう、縮めない。
  // 大きさの変化の通知（ResizeObserver）だけでは、解説が出たときに間に合わないことがあるので、表示のたびにも呼ぶ
  function fitFrame(){
    if(!embed)return;
    try{
      const frame=window.frameElement,h=Math.ceil(document.querySelector("main").getBoundingClientRect().height);
      if(frame&&h>(parseFloat(frame.style.height)||0))frame.style.height=h+"px";
    }catch(_){}
  }
  // 埋め込みでは、再生画面や解説が見る人の画面の外にあることがある。出たときに、必要な分だけまわりのページごと動かす
  function reveal(id){
    if(!embed)return;
    setTimeout(()=>{try{$(id).scrollIntoView({block:"nearest",behavior:"smooth"});}catch(_){}},80);
  }
  // 同じサイトの別の記録が鳴り始めたら、こちらは止める。声が重ならないようにする
  let channel=null;
  try{if(window.BroadcastChannel){channel=new window.BroadcastChannel("platon");channel.onmessage=()=>{if(playing&&audioOn())stop();};}}catch(_){}
  const S=english?{title:"Speech",body:"Read dialogue",note:"Read commentary",unavailable:"No local speech voice available.",failed:"Speech unavailable; continuing silently.",local:"Local voices only. Paused speech resumes at the start of its current chunk.",commentary:"Commentary voice",listen:"▶\ufe0e Listen",recorded:"Plays the recorded audio included with this page. Resumes where it was paused."}:{title:"読み上げ",body:"対話",note:"解説",unavailable:"ローカル音声がありません。",failed:"音声を再生できないため、文字再生を続けます。",local:"端末内の音声のみ使用。一時停止後は読み上げ中の区切りの先頭から再開します。",commentary:"解説の音声",listen:"▶\ufe0e 声で聞く",recorded:"同梱の収録音声を再生します。一時停止した位置から再開します。"};
  let synth=null;
  try{if(window.speechSynthesis&&typeof window.SpeechSynthesisUtterance==="function")synth=window.speechSynthesis;}catch(_){}
  let speech=null,readNote=null,speechStatus=null,localVoices=[],voiceControls=new Map(),noteVoice=null;
  let bodySpoken=false,noteSpoken=false,audioFinished=false,job=null,activeSpeech=null,speechWatch=null;
  const resetSpeechProgress=()=>{bodySpoken=false;noteSpoken=false;audioFinished=false;job=null;};
  // Recorded audio files replace device voices when the record has any.
  const recorded=events.some(e=>e.audio)&&typeof window.Audio==="function"?new window.Audio():null;
  const controlFor=phase=>phase==="note"?noteVoice:voiceControls.get(events[index].speaker);
  // 収録音声は 1 つ（文字列）か、声ごとの一覧（[{voice,src}]。先頭が既定）
  function clip(phase){
    const audio=(events[index].audio||{})[phase==="note"?"commentary":"text"];
    if(!Array.isArray(audio))return audio;
    const control=controlFor(phase);
    return (audio.find(a=>control&&a.voice===control.value)||audio[0]).src;
  }
  const voiced=phase=>!recorded||!!clip(phase); // 収録音声の無い発言は、文字だけで進める
  const noteOn=()=>audioOn()&&!!readNote&&readNote.checked&&voiced("note");
  const audioOn=()=>!!((recorded||synth)&&speech&&speech.checked&&!speech.disabled&&!fastOn); // 早送り中は読まない
  function cancelSpeech(){
    clearTimeout(speechWatch);speechWatch=null;
    if(activeSpeech){activeSpeech=null;try{if(recorded)recorded.pause();else synth.cancel();}catch(_){}}
  }
  function voiceFor(phase){
    const control=controlFor(phase);
    return control&&localVoices.find(v=>v.voiceURI===control.value&&v.localService===true);
  }
  function chunks(text){
    // Short utterances avoid browser limits on long speech requests.
    const out=[];let part="";
    for(const c of Array.from(text)){
      part+=c;
      if(part.length>=160||(/[。！？.!?\n]/u.test(c)&&part.length>=35)){if(part.trim())out.push(part);part="";}
    }
    if(part.trim())out.push(part);return out;
  }
  function speechFailure(){
    cancelSpeech();speech.checked=false;speechStatus.textContent=S.failed;job=null;
    if(playing)tick();
  }
  function playClip(phase,done){
    if(channel)channel.postMessage("playing");
    if(!job||job.phase!==phase){job={phase};recorded.src=clip(phase);}
    const current=activeSpeech={};
    recorded.defaultPlaybackRate=recorded.playbackRate=Number(speed.value);
    recorded.onended=()=>{
      if(activeSpeech!==current)return;
      clearTimeout(speechWatch);speechWatch=null;activeSpeech=null;job=null;
      if(phase==="body"){chars=Array.from(events[index].text).length;render();}
      done();
    };
    if(phase==="body"){ // 声の進み具合に合わせて、1 文字ずつ伸ばす
      const length=Array.from(events[index].text).length;
      const follow=()=>{
        if(activeSpeech!==current)return;
        const next=recorded.duration>0?Math.min(length,Math.ceil(length*recorded.currentTime/recorded.duration)):0;
        if(next>chars){chars=next;render();}
        speechWatch=setTimeout(follow,40);
      };
      follow();
    }
    const failed=()=>{if(activeSpeech===current)speechFailure();};
    recorded.onerror=failed;
    try{Promise.resolve(recorded.play()).catch(failed);}catch(_){failed();}
  }
  function speakStage(phase,text,done){
    if(activeSpeech)return;
    if(recorded){playClip(phase,done);return;}
    if(!job||job.phase!==phase)job={phase,parts:chunks(text),next:0};
    if(job.next===job.parts.length){job=null;done();return;}
    const voice=voiceFor(phase);
    if(!voice){speechFailure();return;}
    let utterance;
    try{
      utterance=new window.SpeechSynthesisUtterance(job.parts[job.next]);
      utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=Number(speed.value);
      const current=job;
      activeSpeech=utterance;
      utterance.onend=()=>{
        if(activeSpeech!==utterance||!playing||job!==current)return;
        clearTimeout(speechWatch);speechWatch=null;activeSpeech=null;current.next++;speakStage(phase,text,done);
      };
      utterance.onerror=()=>{if(activeSpeech===utterance)speechFailure();};
      speechWatch=setTimeout(()=>{if(activeSpeech===utterance)speechFailure();},Math.max(30000,utterance.text.length*700/utterance.rate));
      synth.speak(utterance);
    }catch(_){speechFailure();}
  }
  function audioSettingChanged(){
    if(!playing)return;
    clearTimeout(timer);timer=null;cancelSpeech();tick();
  }
  function installSpeech(){
    const parent=speed.parentElement&&speed.parentElement.parentElement;
    if(!parent)return;
    const field=document.createElement("fieldset");field.className="box speech-box";
    const legend=document.createElement("legend");legend.textContent=S.title;field.append(legend);
    function checkbox(id,label){
      const wrapper=document.createElement("label"),input=document.createElement("input"),text=document.createElement("span");
      input.type="checkbox";input.id=id;input.checked=false;text.textContent=label;wrapper.append(input,text);field.append(wrapper);return input;
    }
    const hasNotes=events.some(e=>e.commentary);
    speech=checkbox("speech",S.body);if(hasNotes)readNote=checkbox("speech-note",S.note);
    const speakers=new Set(events.map(e=>e.speaker));
    const voices=document.createElement("div");voices.className="speech-voices";
    function voiceControl(label,id){
      const wrapper=document.createElement("label"),text=document.createElement("span"),select=document.createElement("select");
      text.textContent=label;select.id=id;select.setAttribute("aria-label",label);
      wrapper.className="speech-voice";wrapper.append(text,select);voices.append(wrapper);
      select.onchange=audioSettingChanged;return select;
    }
    if(recorded){
      const choose=(names,label,id)=>{ // 声が 2 つ以上ある役だけ、選ぶ欄を出す
        if(names.length<2)return null;
        const select=voiceControl(label,id);
        for(const name of names){const o=document.createElement("option");o.value=o.textContent=name;select.append(o);}
        select.value=names[0];
        select.onchange=()=>{job=null;audioSettingChanged();}; // 今の台詞を、新しい声で最初から
        return select;
      };
      const names=(list,key)=>[...new Set(list.flatMap(e=>e.audio&&Array.isArray(e.audio[key])?e.audio[key].map(a=>a.voice):[]))];
      [...speakers].forEach((speaker,i)=>{const c=choose(names(events.filter(e=>e.speaker===speaker),"text"),speaker,"speech-voice-"+i);if(c)voiceControls.set(speaker,c);});
      noteVoice=choose(names(events,"commentary"),S.commentary,"speech-note-voice");
      if(voiceControls.size||noteVoice)field.append(voices);
      speechStatus=document.createElement("small");speechStatus.id="speech-status";speechStatus.setAttribute("role","status");speechStatus.textContent=S.recorded;field.append(speechStatus);
      parent.append(field);
      // 設定を選ばなくても、1 回押せば最初から最後まで声で流れる
      const listen=document.createElement("button");listen.id="listen";listen.textContent=S.listen;parent.append(listen);
      listen.onclick=()=>{
        speech.checked=true;speechStatus.textContent=S.recorded;notes.checked=true;pauseAtNote.checked=false;if(readNote)readNote.checked=true;
        jump(0,false);start();tick();
      };
      speech.onchange=()=>{if(speech.checked)speechStatus.textContent=S.recorded;audioSettingChanged();};
      if(readNote)readNote.onchange=audioSettingChanged;
      speed.addEventListener("change",()=>{if(audioOn())audioSettingChanged();});
      window.addEventListener("pagehide",stop);
      return;
    }
    field.append(voices);
    for(const speaker of speakers)voiceControls.set(speaker,voiceControl(speaker,"speech-voice-"+voiceControls.size));
    if(hasNotes)noteVoice=voiceControl(S.commentary,"speech-note-voice");
    speechStatus=document.createElement("small");speechStatus.id="speech-status";speechStatus.setAttribute("role","status");field.append(speechStatus);
    parent.append(field);
    function refresh(){
      try{localVoices=synth?Array.from(synth.getVoices()).filter(v=>v.localService===true):[];}catch(_){localVoices=[];}
      const lang=(document.documentElement.lang||"ja").toLowerCase();
      const base=tag=>tag.toLowerCase().split(/[-_]/)[0]; // Android は ja_JP の形で返す
      const preferred=localVoices.filter(v=>base(v.lang)===base(lang));
      localVoices=[...preferred,...localVoices.filter(v=>!preferred.includes(v))]; // ページの言語の声を先に並べる
      const defaults=preferred.length?preferred:localVoices;
      [...voiceControls.values(),...(noteVoice?[noteVoice]:[])].forEach((select,i)=>{
        const old=select.value;select.replaceChildren();
        for(const voice of localVoices){const o=document.createElement("option");o.value=voice.voiceURI;o.textContent=voice.name+" ("+voice.lang+")";select.append(o);}
        select.value=localVoices.some(v=>v.voiceURI===old)?old:(defaults.length?defaults[i%defaults.length].voiceURI:"");
        select.disabled=!localVoices.length;
      });
      speech.disabled=!localVoices.length;if(readNote)readNote.disabled=speech.disabled;
      speechStatus.textContent=localVoices.length?S.local:S.unavailable;
      if(!localVoices.length&&speech.checked){speech.checked=false;audioSettingChanged();}
    }
    speech.onchange=()=>{if(speech.checked)speechStatus.textContent=S.local;audioSettingChanged();};
    if(readNote)readNote.onchange=audioSettingChanged;
    speed.addEventListener("change",()=>{if(audioOn())audioSettingChanged();});
    if(synth&&typeof synth.addEventListener==="function")synth.addEventListener("voiceschanged",refresh);
    if(synth)window.addEventListener("pagehide",stop); // ページを離れたら読むのをやめる
    refresh();
  }
  $("seek").max=events.length-1;
  const showPlay=on=>{const b=$("play"),label=on?L.pause:L.play;b.textContent=on?"⏸\ufe0e":"▶\ufe0e";b.title=label;b.setAttribute("aria-label",label);};
  const setFast=on=>{fastOn=on;$("fast").setAttribute("aria-pressed",String(on));};
  const stop=()=>{clearTimeout(timer);timer=null;playing=false;setFast(false);cancelSpeech();showPlay(false);};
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
  // A URL in speaker text becomes a link once its line is complete; the same rule is in scripts/build.py (linkify).
  function fillLine(el,text){
    if(el.linked===text)return;
    const re=/https?:\/\/[^\s<>"'\u3000-\uffff]+/g,parts=[];let m,last=0;
    while((m=re.exec(text))){
      const url=m[0].replace(/[.,;:!?)\]}]+$/,"");
      if(url.length<=8)continue;
      if(m.index>last){const t=document.createElement("span");t.textContent=text.slice(last,m.index);parts.push(t);}
      const a=document.createElement("a");a.href=url;a.target="_blank";a.rel="noopener";a.textContent=url;parts.push(a);
      last=m.index+url.length;
    }
    if(!parts.length)el.textContent=text;
    else{if(last<text.length){const t=document.createElement("span");t.textContent=text.slice(last);parts.push(t);}el.replaceChildren(...parts);}
    el.linked=text;
  }
  function render(smooth=true){
    const top=screen.scrollTop;
    // Keep already loaded image elements mounted while the current text streams.
    if(renderedIndex!==index){
      const children=[];
      for(let i=0;i<=index;i++){
        const e=events[i],r=rowFor(i),past=i<index;
        r.head.classList.toggle("past",past);r.line.classList.toggle("past",past);
        if(past)fillLine(r.line,e.text);
        children.push(r.head,r.line);
        if(r.images){r.images.hidden=!past;children.push(r.images);}
      }
      screen.replaceChildren(...children);renderedIndex=index;
    }
    const e=events[index],r=rowFor(index),letters=Array.from(e.text);
    if(chars>=letters.length)fillLine(r.line,e.text);else{r.line.linked=null;r.line.textContent=letters.slice(0,chars).join("");}
    if(r.images)r.images.hidden=picture===0;
    const wasHidden=bubble.hidden;
    bubble.hidden=!(notes.checked&&noteShown&&e.commentary);
    if(wasHidden&&!bubble.hidden&&playing)reveal("bubble");
    bubble.textContent=bubble.hidden?"":L.note+e.commentary;
    $("seek").value=index;$("count").textContent=(index+1)+" / "+events.length;
    $("prev").disabled=index===0;$("next").disabled=index===events.length-1;
    screen.scrollTop=top;
    fitFrame();
    followScroll(smooth);
  }
  function jump(i,complete=true,smooth=false){
    stop();resetSpeechProgress();index=Math.max(0,Math.min(events.length-1,i));
    chars=complete?Array.from(events[index].text).length:0;noteShown=complete;resetPicture(complete);render(smooth);
  }
  function later(fn,ms){timer=setTimeout(fn,fastOn?0:ms/Number(speed.value));}
  function advance(){
    if(index===events.length-1){audioFinished=true;picture=2;stop();return;}
    resetSpeechProgress();index++;chars=0;noteShown=false;resetPicture(false);render();tick();
  }
  function tick(){
    if(!playing)return;
    const e=events[index], length=Array.from(e.text).length, hold=bodySpoken?0:e.hold_ms||0; // 読み上げた発言は、聞く時間が待ち時間の代わりになる
    if(audioOn()&&!bodySpoken&&voiced("body")){
      if(!recorded)chars=length;else if(!job)chars=0; // 収録音声は、声に合わせて文字を伸ばす。再開のときは途中から
      resetPicture(false);render();
      speakStage("body",e.text,()=>{bodySpoken=true;tick();});return;
    }
    if(chars<length){chars=fastOn?length:Math.min(length,chars+2);render();later(tick,22);return;}
    if(picture===0){
      const show=()=>{picture=1;render();tick();};
      if(bodySpoken||fastOn)show();else later(show,Math.max(500,length*80)); // 声が無いときは、読む時間を待つ
      return;
    }
    if(!noteShown&&notes.checked&&e.commentary){
      if(picture===1&&!fastOn){later(()=>{picture=2;tick();},1800);return;} // 解説が押し出す前に、画像を見る時間を取る
      noteShown=true;render();
      if(pauseAtNote.checked){stop();return;}
      if(!noteOn()){later(advance,Math.max(1800,e.commentary.length*80,hold));return;}
    }
    if(noteOn()&&notes.checked&&noteShown&&e.commentary&&!noteSpoken){
      speakStage("note",e.commentary,()=>{noteSpoken=true;tick();});return;
    }
    later(advance,Math.max(e.images&&e.images.length?1800:500,hold));
  }
  function start(){
    if(index===events.length-1&&(audioOn()?audioFinished:chars===Array.from(events[index].text).length&&picture===2))jump(0,false);
    if(embed){document.documentElement.classList.add("started");reveal("screen");}
    playing=true;showPlay(true);
  }
  $("play").onclick=()=>{
    if(playing){stop();return;}
    start();tick();
  };
  $("fast").onclick=()=>{
    if(!playing)start();
    setFast(!fastOn);
    clearTimeout(timer);cancelSpeech();tick(); // 待っている途中でも、すぐ新しい速さで進める
  };
  $("reset").onclick=()=>jump(0,false);
  $("prev").onclick=()=>jump(index-1,true,true);
  $("next").onclick=()=>jump(index+1,true,true);
  $("seek").oninput=e=>jump(Number(e.target.value));
  notes.onchange=()=>{render();if(audioOn())audioSettingChanged();};
  installSpeech();
  jump(0,false);
})();
