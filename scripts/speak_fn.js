function speak(text){
  const af=(typeof AUDIO_MAP!=="undefined")&&AUDIO_MAP[text];
  if(af&&window.EsNative&&EsNative.playAudio){try{if(EsNative.playAudio(af))return}catch(e){}}
  if(window.EsNative&&EsNative.speak){try{EsNative.speak(text);return}catch(e){}}
  if(!("speechSynthesis" in window))return;
  try{speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.lang="es-ES";u.rate=.82;u.pitch=1;speechSynthesis.speak(u)}catch(e){}
}
