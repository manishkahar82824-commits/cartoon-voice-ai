"""Cartoon Voice AI: mobile-first speech page plus read-only planning MCP server.
No user API keys are persisted by this service.
"""
import base64
import io
import os
import re
import wave
from urllib.parse import quote

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response

MCP = FastMCP("Cartoon Voice AI", stateless_http=True, json_response=True)
BASE_URL = os.getenv("APP_URL", "https://cartoon-voice-mobile-manish.onrender.com").rstrip("/")
MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
VOICES = ("Kore", "Puck", "Charon", "Fenrir", "Aoede", "Leda", "Orus", "Zephyr", "Fola")
STYLES = {
    "natural": "Speak naturally in Hindi with clear pronunciation.",
    "narrator": "Cinematic Hindi storyteller; evocative, deliberate and clear.",
    "hero": "Brave heroic Hindi delivery with confidence and urgency.",
    "villain": "Deep theatrical villain acting; ominous and deliberate in Hindi.",
    "childlike": "Playful youthful cartoon delivery in Hindi.",
    "comedy": "Funny animated cartoon delivery with expressive timing in Hindi.",
    "scary": "Suspenseful spooky Hindi storytelling with pauses.",
    "sad": "Emotional, melancholic Hindi speaking style.",
    "energetic": "High energy lively Hindi delivery."
}

@MCP.tool()
def list_voices() -> dict:
    """List supported Hindi narration styles, voices, and models."""
    return {"voices": list(VOICES), "styles": list(STYLES), "models": list(MODELS)}

@MCP.tool()
def prepare_hindi_voice(script: str, voice: str = "Kore", style: str = "narrator", model: str = "gemini-3.8-flash-tts") -> dict:
    """Prepare a private mobile-browser speech-generation link. Google API key is entered ONLY on the user's mobile page, never in chat. This tool does not generate audio by itself."""
    if not script.strip() or len(script) > 4000 or voice not in VOICES or style not in STYLES or model not in MODELS:
        return {"error": "Script must be 1-4000 chars and voice, style, model must be supported."}
    fragment = "script=" + quote(script.strip(), safe="") + "&voice=" + quote(voice) + "&style=" + quote(style) + "&model=" + quote(model)
    return {"mobile_voice_page": BASE_URL + "/voice#" + fragment,
            "instructions": "Open this link on your mobile; paste your Google AI Studio API key in the private page; tap Generate voice and download WAV. Never paste your API key in ChatGPT. The key is sent only to Google via this HTTPS service for this request and is not saved by this server.",
            "status": "prepared, not generated"}

HTML = r"""<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Cartoon Voice AI</title><style>
*{box-sizing:border-box}body{margin:0;background:#101423;color:#f5f7ff;font-family:system-ui,Arial,sans-serif}main{max-width:720px;margin:auto;padding:24px 18px 50px}h1{font-size:28px;margin:5px 0 7px}p{color:#b9c4da;line-height:1.5}.tag{display:inline-block;background:#263b60;color:#bde5ff;border-radius:24px;padding:7px 12px;font-size:12px}section{margin-top:22px;background:#1b2236;border:1px solid #33415f;border-radius:18px;padding:20px}label{display:block;font-weight:650;margin:13px 0 7px}textarea,input,select{width:100%;background:#101829;color:white;border:1px solid #536483;border-radius:10px;padding:12px;font-size:16px}textarea{min-height:155px;resize:vertical}button{font-size:17px;font-weight:750;background:#82e5c7;color:#0d2030;border:0;border-radius:12px;padding:15px 22px;width:100%;margin-top:18px;cursor:pointer}button:disabled{opacity:.45}audio{width:100%;margin-top:16px}a.download{display:block;text-align:center;margin-top:15px;color:#90e7c7;font-weight:700}.small{font-size:13px}.status{min-height:20px;margin-top:12px;color:#fed59d}.badge{font-size:12px;background:#2d3948;border-radius:8px;padding:4px 8px} .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media(max-width:460px){.row{grid-template-columns:1fr}}
</style></head><body><main><span class="tag">Mobile • Hindi • WAV</span><h1>🎙️ Cartoon Voice AI</h1><p>अपनी हिंदी कहानी की आवाज बनाओ और WAV फाइल डाउनलोड करो।</p>
<section><label for="script">हिंदी स्क्रिप्ट</label><textarea id="script" maxlength="4000" placeholder="अपनी कहानी यहाँ लिखो..."></textarea>
<div class="row"><div><label for="voice">आवाज</label><select id="voice"><option>Kore</option><option>Puck</option><option>Charon</option><option>Fenrir</option><option>Aoede</option><option>Leda</option><option>Orus</option><option>Zephyr</option><option>Fola</option></select></div><div><label for="style">बोलने का अंदाज</label><select id="style"><option value="narrator">कहानी सुनाने वाला</option><option value="natural">सामान्य</option><option value="hero">हीरो</option><option value="villain">विलेन</option><option value="childlike">बच्चे जैसा</option><option value="comedy">मजेदार</option><option value="scary">डरावना</option><option value="sad">उदास</option><option value="energetic">जोशीला</option></select></div></div>
<label for="model">Gemini मॉडल</label><select id="model"><option value="gemini-3.8-flash-tts">3.8 Flash TTS</option><option value="gemini-3.8-flash-lite-tts">3.8 Flash Lite TTS</option></select>
<label for="key">Google AI Studio API Key</label><input id="key" type="password" autocomplete="off" placeholder="अपनी API Key यहाँ डालो"><p class="small">API Key चैट में मत भेजना। सर्वर इसे सेव नहीं करता। इस पेज से यह केवल Google API को अनुरोध भेजने के लिए इस्तेमाल होगी। मुफ्त लिमिट आपके Google अकाउंट पर निर्भर है।</p>
<button id="run">आवाज बनाओ</button><div class="status" id="status" role="status"></div><audio id="player" controls hidden></audio><a id="download" class="download" hidden download="cartoon-voice.wav">⬇ WAV डाउनलोड करो</a></section>
<p class="small">ChatGPT से मिली लिंक में स्क्रिप्ट पहले से भरी होगी। आवाज बनने तक इस टैब को खुला रखो। इस साइट पर API Key सेव नहीं होती; टैब बंद करने पर दोबारा डालनी पड़ेगी।</p>
</main><script>
const $=id=>document.getElementById(id);
try {const p=new URLSearchParams(location.hash.slice(1)); for(const f of ['script','voice','style','model'])if(p.has(f))$(f).value=p.get(f); history.replaceState(null,'',location.pathname);}catch(e){}
let current=null;
$('run').addEventListener('click',async()=>{
 const btn=$('run'); const script=$('script').value.trim(); const key=$('key').value.trim();
 if(!script||!key){$('status').textContent='स्क्रिप्ट और API Key दोनों जरूरी हैं।';return;}
 btn.disabled=true;$('status').textContent='आवाज तैयार हो रही है...';$('player').hidden=true;$('download').hidden=true;
 try{
  const res=await fetch('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({script,api_key:key,voice:$('voice').value,style:$('style').value,model:$('model').value})});
  if(!res.ok){let j=await res.json();throw Error(j.error||'Generation failed');}
  const blob=await res.blob();if(current)URL.revokeObjectURL(current);current=URL.createObjectURL(blob);
  $('player').src=current;$('player').hidden=false;$('download').href=current;$('download').hidden=false;$('status').textContent='आवाज तैयार! सुनो या डाउनलोड करो।';
 }catch(err){$('status').textContent='समस्या: '+err.message;}finally{btn.disabled=false;}
});
</script></body></html>"""

@MCP.custom_route("/", methods=["GET"])
async def home(request: Request):
    return HTMLResponse(HTML)

@MCP.custom_route("/voice", methods=["GET"])
async def voice_page(request: Request):
    return HTMLResponse(HTML)

@MCP.custom_route("/health", methods=["GET"])
async def health(request: Request):
    return JSONResponse({"ok": True, "key_stored": False})

@MCP.custom_route("/api/generate", methods=["POST"])
async def generate(request: Request):
    # There is no shared service API key. Each user brings a key directly in the browser.
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 12000:
        return JSONResponse({"error":"Request too long"}, status_code=413)
    try:
        body = await request.json()
        script = body.get("script", "").strip()
        key = body.get("api_key", "").strip()
        voice = body.get("voice", "Kore")
        style = body.get("style", "narrator")
        model = body.get("model", MODELS[0])
        if not key or len(key) > 300 or not script or len(script) > 4000 or voice not in VOICES or style not in STYLES or model not in MODELS:
            return JSONResponse({"error": "Check key, script, voice and model."}, status_code=400)
        # Enforce same-origin browser requests. No CORS allowed.
        origin = request.headers.get("origin", "")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            return JSONResponse({"error":"Cross-site requests denied"}, status_code=403)
        payload = {"contents": [{"role": "user", "parts": [{"text": script, "speechMetadata": {"style": STYLES[style]}}]}],
                   "generationConfig": {"responseModalities": ["AUDIO"],
                                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(url, headers={"x-goog-api-key":key, "Content-Type":"application/json"}, json=payload)
        if resp.status_code != 200:
            friendly = {400:"Google ने स्क्रिप्ट या आवाज अस्वीकार की।",401:"API Key गलत हो सकती है।",403:"इस Google प्रोजेक्ट में मॉडल उपलब्ध नहीं या मुफ्त उपयोग रोका गया है।",404:"इस API Key पर मॉडल उपलब्ध नहीं है।",429:"आज की मुफ्त लिमिट खत्म हो सकती है।"}.get(resp.status_code,"Google से आवाज नहीं मिली।")
            return JSONResponse({"error": friendly, "status": resp.status_code}, status_code=502)
        audio = next(p["inlineData"] for p in resp.json()["candidates"][0]["content"]["parts"] if "inlineData" in p)
        raw = base64.b64decode(audio["data"],validate=True)
        if len(raw) > 30_000_000: raise ValueError("Response too large")
        mime = audio.get("mimeType","").lower()
        if raw[:4] == b"RIFF" and raw[8:12] == b"WAVE": wav = raw
        elif mime.startswith("audio/l16") or "pcm" in mime:
            buf=io.BytesIO()
            with wave.open(buf,"wb") as wf:
                wf.setnchannels(1);wf.setsampwidth(2)
                match = re.search(r"rate=(\d+)",mime)
                wf.setframerate(int(match.group(1)) if match else 24000)
                wf.writeframes(raw)
            wav=buf.getvalue()
        else: raise ValueError("Unsupported audio format")
        return Response(wav, media_type="audio/wav", headers={"Content-Disposition":"attachment; filename=cartoon-voice.wav","Cache-Control":"no-store"})
    except (ValueError, KeyError, IndexError, StopIteration, TypeError, AttributeError):
        return JSONResponse({"error":"Google ने मान्य ऑडियो नहीं भेजा। छोटी स्क्रिप्ट आजमाओ।"},status_code=502)
    except httpx.HTTPError:
        return JSONResponse({"error":"Google से कनेक्शन नहीं हो पाया।"},status_code=502)

app = MCP.streamable_http_app()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "10000")))
