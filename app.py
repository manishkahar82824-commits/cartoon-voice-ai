"""Cartoon Voice AI: mobile-first speech page plus read-only planning MCP server.
No user API keys are persisted by this service.
"""
import base64
import io
import os
import re
import wave
import time
import hmac
import hashlib
from urllib.parse import quote

import httpx
import uvicorn
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response

MCP = FastMCP("Cartoon Voice AI", stateless_http=True, json_response=True, transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=["cartoon-voice-mobile-manish.onrender.com", "cartoon-voice-mobile-manish.onrender.com:443", "localhost:*", "127.0.0.1:*"], allowed_origins=["https://chatgpt.com", "https://cartoon-voice-mobile-manish.onrender.com"]))
BASE_URL = os.getenv("APP_URL", "https://cartoon-voice-mobile-manish.onrender.com").rstrip("/")
MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
VOICES = ("Kore", "Puck", "Charon", "Fenrir", "Aoede", "Leda", "Orus", "Zephyr", "Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Autonoe", "Callirrhoe", "Despina", "Enceladus", "Erinome", "Gacrux", "Iapetus", "Laomedeia", "Pulcherrima", "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Sulafat", "Umbriel", "Vindemiatrix", "Zubenelgenubi")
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
    """Prepare a private mobile-browser speech-generation link. The mobile page uses the owner's configured server key and private login. This tool does not generate audio by itself."""
    if not script.strip() or len(script) > 4000 or voice not in VOICES or style not in STYLES or model not in MODELS:
        return {"error": "Script must be 1-4000 chars and voice, style, model must be supported."}
    fragment = "script=" + quote(script.strip(), safe="") + "&voice=" + quote(voice) + "&style=" + quote(style) + "&model=" + quote(model)
    return {"mobile_voice_page": BASE_URL + "/voice#" + fragment,
            "instructions": "Open this link on your mobile; use your private website password if prompted; tap Generate voice and download WAV. Never paste your password or API key in ChatGPT.",
            "status": "prepared, not generated"}

HTML = r"""<!doctype html><html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Cartoon Voice AI</title><style>
*{box-sizing:border-box}body{margin:0;background:#101423;color:#f5f7ff;font-family:system-ui,Arial,sans-serif}main{max-width:720px;margin:auto;padding:24px 18px 50px}h1{font-size:28px;margin:5px 0 7px}p{color:#b9c4da;line-height:1.5}.tag{display:inline-block;background:#263b60;color:#bde5ff;border-radius:24px;padding:7px 12px;font-size:12px}section{margin-top:22px;background:#1b2236;border:1px solid #33415f;border-radius:18px;padding:20px}label{display:block;font-weight:650;margin:13px 0 7px}textarea,input,select{width:100%;background:#101829;color:white;border:1px solid #536483;border-radius:10px;padding:12px;font-size:16px}textarea{min-height:155px;resize:vertical}button{font-size:17px;font-weight:750;background:#82e5c7;color:#0d2030;border:0;border-radius:12px;padding:15px 22px;width:100%;margin-top:18px;cursor:pointer}button:disabled{opacity:.45}audio{width:100%;margin-top:16px}a.download{display:block;text-align:center;margin-top:15px;color:#90e7c7;font-weight:700}.small{font-size:13px}.status{min-height:20px;margin-top:12px;color:#fed59d}.badge{font-size:12px;background:#2d3948;border-radius:8px;padding:4px 8px} .row{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media(max-width:460px){.row{grid-template-columns:1fr}}
</style></head><body><main><span class="tag">Mobile • Hindi • WAV</span><h1>🎙️ Cartoon Voice AI</h1><p>अपनी हिंदी कहानी की आवाज बनाओ और WAV फाइल डाउनलोड करो।</p>
<section><label for="script">हिंदी स्क्रिप्ट</label><textarea id="script" maxlength="4000" placeholder="अपनी कहानी यहाँ लिखो..."></textarea>
<div class="row"><div><label for="voice">आवाज</label><select id="voice"><option>Kore</option><option>Puck</option><option>Charon</option><option>Fenrir</option><option>Aoede</option><option>Leda</option><option>Orus</option><option>Zephyr</option><option>Achernar</option><option>Achird</option><option>Algenib</option><option>Algieba</option><option>Alnilam</option><option>Autonoe</option><option>Callirrhoe</option><option>Despina</option><option>Enceladus</option><option>Erinome</option><option>Gacrux</option><option>Iapetus</option><option>Laomedeia</option><option>Pulcherrima</option><option>Rasalgethi</option><option>Sadachbia</option><option>Sadaltager</option><option>Schedar</option><option>Sulafat</option><option>Umbriel</option><option>Vindemiatrix</option><option>Zubenelgenubi</option></select></div><div><label for="style">बोलने का अंदाज</label><select id="style"><option value="narrator">कहानी सुनाने वाला</option><option value="natural">सामान्य</option><option value="hero">हीरो</option><option value="villain">विलेन</option><option value="childlike">बच्चे जैसा</option><option value="comedy">मजेदार</option><option value="scary">डरावना</option><option value="sad">उदास</option><option value="energetic">जोशीला</option></select></div></div>
<label for="model">Gemini मॉडल</label><select id="model"><option value="gemini-3.8-flash-tts">3.8 Flash TTS</option><option value="gemini-3.8-flash-lite-tts">3.8 Flash Lite TTS</option></select>
<label for="password">निजी वेबसाइट पासवर्ड (पहली बार)</label><input id="password" type="password" autocomplete="off" placeholder="Render में सेट किया हुआ CARTOON_VOICE_PASSWORD"><p class="small">Gemini API Key को Render की Environment सेटिंग में एक बार सुरक्षित रखना है। यहाँ API Key कभी मत डालना। पहली सफल लॉगिन के बाद मोबाइल में 30 दिन तक लॉगिन बना रहेगा।</p>
<button id="run">आवाज बनाओ</button><div class="status" id="status" role="status"></div><audio id="player" controls hidden></audio><a id="download" class="download" hidden download="cartoon-voice.wav">⬇ WAV डाउनलोड करो</a></section>
<p class="small">ChatGPT से मिली लिंक में स्क्रिप्ट पहले से भरी होगी। अपनी Google API Key केवल Render Environment में सेट करें; इस पेज या चैट में न डालें। Render Free और Google की अपनी सीमाएँ लागू होंगी।</p>
</main><script>
const $=id=>document.getElementById(id);
try {const p=new URLSearchParams(location.hash.slice(1));for(const f of ['script','voice','style','model'])if(p.has(f))$(f).value=p.get(f); history.replaceState(null,'',location.pathname);}catch(e){}
let current=null;
$('run').addEventListener('click',async()=>{
 const btn=$('run'); const script=$('script').value.trim();
 if(!script){$('status').textContent='पहले हिंदी स्क्रिप्ट डालो।';return;}
 btn.disabled=true;$('status').textContent='आवाज तैयार हो रही है...';$('player').hidden=true;$('download').hidden=true;
 try{
  let input={script,voice:$('voice').value,style:$('style').value,model:$('model').value};
  const generate=()=>fetch('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
  let res=await generate();
  if(res.status===401){
   const password=$('password').value;
   if(!password){throw Error('पहली बार वेबसाइट पासवर्ड डालो।');}
   let login=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password})});
   if(!login.ok){let problem=await login.json();throw Error(problem.error||'Login failed');}
   $('password').value='';
   res=await generate();
  }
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

def _configured():
    return bool(os.getenv("GEMINI_API_KEY", "").strip() and len(os.getenv("CARTOON_VOICE_PASSWORD", "")) >= 16)

def _valid_session(request: Request):
    password=os.getenv("CARTOON_VOICE_PASSWORD", "")
    token=request.cookies.get("cv_session", "")
    if not password or "." not in token:
        return False
    expires, signature=token.split(".",1)
    if not expires.isdigit() or int(expires) < int(time.time()):
        return False
    expected=hmac.new(password.encode("utf-8"), ("cartoon-voice-session|"+expires).encode("ascii"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected,signature)

@MCP.custom_route("/api/login", methods=["POST"])
async def login(request: Request):
    if not _configured():
        return JSONResponse({"error":"पहले Render Environment में GEMINI_API_KEY और CARTOON_VOICE_PASSWORD सेट करो।"},status_code=503)
    if request.headers.get("origin") and request.headers["origin"].rstrip("/") != str(request.base_url).rstrip("/"):
        return JSONResponse({"error":"Cross-site requests denied"},status_code=403)
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 3000:
        return JSONResponse({"error":"Request too long"},status_code=413)
    try:
        supplied=(await request.json()).get("password", "")
    except (ValueError,AttributeError):
        return JSONResponse({"error":"Invalid request"},status_code=400)
    password=os.getenv("CARTOON_VOICE_PASSWORD", "")
    if not isinstance(supplied,str) or not hmac.compare_digest(password,supplied):
        return JSONResponse({"error":"वेबसाइट पासवर्ड सही नहीं है।"},status_code=401)
    expiry=str(int(time.time())+30*24*60*60)
    digest=hmac.new(password.encode("utf-8"), ("cartoon-voice-session|"+expiry).encode("ascii"), hashlib.sha256).hexdigest()
    response=JSONResponse({"ok":True})
    response.set_cookie("cv_session",expiry+"."+digest,max_age=30*24*60*60,httponly=True,secure=True,samesite="strict",path="/")
    response.headers["Cache-Control"]="no-store"
    return response

@MCP.custom_route("/api/generate", methods=["POST"])
async def generate(request: Request):
    if not _configured():
        return JSONResponse({"error":"पहले Render Environment में GEMINI_API_KEY और CARTOON_VOICE_PASSWORD सेट करो।"},status_code=503)
    if not _valid_session(request):
        return JSONResponse({"error":"लॉगिन आवश्यक है।"},status_code=401)
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 12000:
        return JSONResponse({"error":"Request too long"}, status_code=413)
    try:
        body = await request.json()
        script = body.get("script", "").strip()
        key = os.getenv("GEMINI_API_KEY", "").strip()
        voice = body.get("voice", "Kore")
        style = body.get("style", "narrator")
        model = body.get("model", MODELS[0])
        if not script or len(script) > 4000 or voice not in VOICES or style not in STYLES or model not in MODELS:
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
