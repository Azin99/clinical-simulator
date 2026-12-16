
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Clinical Simulator")
from case_library import router as case_router

app.include_router(case_router)
# Educational demo case. Hidden findings stay on the server.
CASE = {
    "title": "Chest Pain | درد قفسه سینه",
    "age": 58,
    "sex": "Male",
    "chief": "Severe central chest pressure for 45 minutes.",
    "vitals": {
        "BP": "92/60 mmHg",
        "HR": "108/min",
        "RR": "22/min",
        "SpO2": "94%",
        "Temperature": "36.7 °C"
    },
    "history": {
        "onset": "Sudden onset while walking, 45 minutes ago.",
        "character": "Heavy pressure, severity 8/10.",
        "radiation": "Radiates to the left arm and jaw.",
        "associated": "Sweating and nausea. No fever.",
        "risk": "History of hypertension and smoking."
    },
    "exam": {
        "general": "Anxious, pale and diaphoretic.",
        "cardiac": "Tachycardia. No obvious murmur.",
        "respiratory": "Lungs clear bilaterally.",
        "peripheral": "Cool extremities. No obvious peripheral edema."
    },
    "tests": {
        "ecg": "ST elevation in leads II, III and aVF, with reciprocal ST depression in I and aVL.",
        "troponin": "High-sensitivity troponin is elevated.",
        "cbc": "CBC without major abnormality.",
        "electrolytes": "Electrolytes pending.",
        "chest_xray": "No obvious pulmonary edema or pneumothorax."
    }
}

class Decision(BaseModel):
    diagnosis: str = ""
    differentials: list[str] = Field(default_factory=list)
    management: str = ""

class HistoryRequest(BaseModel):
    topic: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/start")
def start_case():
    return {
        "title": CASE["title"],
        "age": CASE["age"],
        "sex": CASE["sex"],
        "chief": CASE["chief"],
        "vitals": CASE["vitals"]
    }

@app.post("/api/history")
def history(request: HistoryRequest):
    allowed = {
        "onset": "onset",
        "character": "character",
        "radiation": "radiation",
        "associated": "associated",
        "risk": "risk"
    }
    key = allowed.get(request.topic)
    if not key:
        return {"error": "Unknown history topic"}
    return {"topic": key, "answer": CASE["history"][key]}

@app.get("/api/exam/{system}")
def examination(system: str):
    if system not in CASE["exam"]:
        return {"error": "Unknown examination"}
    return {"system": system, "finding": CASE["exam"][system]}

@app.get("/api/test/{test_name}")
def investigation(test_name: str):
    if test_name not in CASE["tests"]:
        return {"error": "Investigation not available"}
    return {"test": test_name, "result": CASE["tests"][test_name]}

@app.post("/api/evaluate")
def evaluate(answer: Decision):
    diagnosis = answer.diagnosis.lower()
    management = answer.management.lower()

    correct = any(word in diagnosis for word in [
        "stemi", "myocardial infarction", "inferior mi",
        "انفارکتوس", "سکته قلبی"
    ])

    score = 50 if correct else 0
    feedback = []

    if correct:
        feedback.append("Main diagnosis recognized.")
    else:
        feedback.append("Reconsider acute coronary syndrome and the ECG findings.")

    checks = {
        "Urgent reperfusion assessment": [
            "pci", "reperfusion", "angioplasty", "بازپرفیوژن", "آنژیوپلاستی"
        ],
        "Hemodynamic assessment": [
            "hypotension", "blood pressure", "همودینامیک", "افت فشار"
        ],
        "Right ventricular involvement assessment": [
            "right ventricular", "right ventricle", "بطن راست"
        ],
        "Urgent cardiology activation": [
            "cardiology", "cardiac team", "تیم قلب"
        ]
    }

    for topic, keywords in checks.items():
        if any(word in management for word in keywords):
            score += 12.5
            feedback.append("Addressed: " + topic)
        else:
            feedback.append("Consider: " + topic)

    return {
        "score": round(score),
        "feedback": feedback,
        "reference_diagnosis": "Acute inferior STEMI with hypotension; assess for right ventricular involvement.",
        "disclaimer": "Educational prototype only. Scoring is not clinically validated."
    }

HTML = r"""


<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clinical Simulator</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3f6fa;color:#23344b;font-family:Arial,sans-serif;line-height:1.6}
header{background:#fff;border-bottom:1px solid #e1e8f0;padding:16px 5%;display:flex;justify-content:space-between;align-items:center}
.brand{font-size:21px;font-weight:bold;color:#176b91}
.brand span{color:#20a69a}
main{max-width:1100px;margin:25px auto;padding:0 16px}
.welcome{background:#176b91;color:white;border-radius:16px;padding:24px;margin-bottom:20px}
.welcome h1{margin:0 0 6px;font-size:25px}
.welcome p{margin:0;color:#e3f3fa}
.card{background:#fff;border:1px solid #e3eaf1;border-radius:13px;padding:20px;margin:16px 0;box-shadow:0 3px 12px #24364b08}
h2{font-size:18px;color:#176b91;margin-top:0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:12px}
.vital{background:#f1f7fa;border:1px solid #e1edf2;border-radius:10px;padding:12px}
.vital b{display:block;color:#176b91;font-size:13px}
.vital span{font-size:17px;font-weight:bold}
button{border:0;border-radius:8px;padding:10px 15px;margin:5px;background:#e8f3f8;color:#176b91;font-weight:bold;cursor:pointer}
button:hover{background:#d5eaf2}
.primary{background:#176b91;color:white;padding:13px 20px}
.primary:hover{background:#125675}
.output{background:#f5f8fb;border-radius:9px;padding:10px;margin-top:12px}
.output p{border-bottom:1px solid #e1e8ef;padding-bottom:8px}
input,textarea{width:100%;padding:12px;border:1px solid #d5e0e9;border-radius:8px;margin:7px 0 15px;font:inherit}
label{font-weight:bold;font-size:14px}
.muted{color:#738398;font-size:13px}
.section-label{font-size:12px;color:#7a8da2;font-weight:bold;letter-spacing:1px}
#feedback{white-space:pre-wrap;line-height:1.8}
footer{text-align:center;color:#8392a4;font-size:12px;padding:25px}
</style>
</head>
<body>

<header>
<div class="brand">✚ Clinical <span>Simulator</span></div>
<div class="muted">MEDICAL EDUCATION PLATFORM</div>
</header>

<main>
<section class="welcome">
<div class="section-label" style="color:#c8e8f5">VIRTUAL PATIENT ENCOUNTER</div>
<h1>Clinical Case Workspace</h1>
<p>Assess. Investigate. Diagnose. Manage.</p>
</section>

<section class="card">
<div class="section-label">PATIENT INFORMATION</div>
<h2 id="title">Loading patient...</h2>
<p id="patient"></p>
<div id="vitals" class="grid"></div>
</section>

<section class="card">
<div class="section-label">STEP 01</div>
<h2>History Taking</h2>
<p class="muted">Select questions to obtain information from your patient.</p>
<div id="historyButtons"></div>
<div id="historyOutput" class="output"></div>
</section>

<section class="card">
<div class="section-label">STEP 02</div>
<h2>Physical Examination</h2>
<p class="muted">Choose the examination you want to perform.</p>
<div id="examButtons"></div>
<div id="examOutput" class="output"></div>
</section>

<section class="card">
<div class="section-label">STEP 03</div>
<h2>Investigations</h2>
<p class="muted">Request diagnostic tests when clinically indicated.</p>
<div id="testButtons"></div>
<div id="testOutput" class="output"></div>
</section>

<section class="card">
<div class="section-label">STEP 04</div>
<h2>Clinical Decision Making</h2>

<label>Primary Diagnosis</label>
<input id="diagnosis" placeholder="Enter your primary diagnosis">

<label>Differential Diagnoses</label>
<textarea id="differentials" rows="3" placeholder="Separate diagnoses with commas"></textarea>

<label>Initial Management Plan</label>
<textarea id="management" rows="5" placeholder="Describe your clinical management plan"></textarea>

<button class="primary" onclick="submitAnswer()">Submit Clinical Decisions</button>
</section>

<section class="card" id="resultCard" hidden>
<div class="section-label">CASE REVIEW</div>
<h2>Educational Feedback</h2>
<div id="feedback"></div>
</section>

</main>

<footer>
Educational prototype only. Not intended for real patient care.
Clinical content and scoring have not been independently validated.
</footer>

<script>
async function getJSON(url,options={}){
 const response=await fetch(url,options);
 if(!response.ok)throw new Error("Request failed");
 return response.json();
}

function addButtons(container,items,callback){
 const el=document.getElementById(container);
 items.forEach(([label,key])=>{
  const button=document.createElement("button");
  button.textContent=label;
  button.onclick=()=>callback(key);
  el.appendChild(button);
 });
}

function showText(container,label,value){
 const p=document.createElement("p");
 const strong=document.createElement("b");
 strong.textContent=label+": ";
 p.appendChild(strong);
 p.appendChild(document.createTextNode(value));
 document.getElementById(container).appendChild(p);
}

async function loadCase(){
 const c=await getJSON("/api/start");
 document.getElementById("title").textContent=c.title;
 document.getElementById("patient").textContent=
  "Patient: "+c.age+" years old, "+c.sex+
  ". Chief complaint: "+c.chief;

 Object.entries(c.vitals).forEach(([key,value])=>{
  const div=document.createElement("div");
  div.className="vital";
  const name=document.createElement("b");
  name.textContent=key;
  const val=document.createElement("span");
  val.textContent=value;
  div.append(name,val);
  document.getElementById("vitals").appendChild(div);
 });
}

addButtons("historyButtons",[
 ["Onset","onset"],
 ["Character","character"],
 ["Radiation","radiation"],
 ["Associated symptoms","associated"],
 ["Risk factors","risk"]
],async key=>{
 const result=await getJSON("/api/history",{
  method:"POST",
  headers:{"Content-Type":"application/json"},
  body:JSON.stringify({topic:key})
 });
 showText("historyOutput",key,result.answer);
});

addButtons("examButtons",[
 ["General","general"],
 ["Cardiac","cardiac"],
 ["Respiratory","respiratory"],
 ["Peripheral","peripheral"]
],async key=>{
 const result=await getJSON("/api/exam/"+key);
 showText("examOutput",key,result.finding);
});

addButtons("testButtons",[
 ["ECG","ecg"],
 ["Troponin","troponin"],
 ["CBC","cbc"],
 ["Electrolytes","electrolytes"],
 ["Chest X-ray","chest_xray"]
],async key=>{
 const result=await getJSON("/api/test/"+key);
 showText("testOutput",key,result.result);
});

async function submitAnswer(){
 const payload={
  diagnosis:document.getElementById("diagnosis").value,
  differentials:document.getElementById("differentials").value.split(","),
  management:document.getElementById("management").value
 };

 const result=await getJSON("/api/evaluate",{
  method:"POST",
  headers:{"Content-Type":"application/json"},
  body:JSON.stringify(payload)
 });

 document.getElementById("resultCard").hidden=false;
 document.getElementById("feedback").textContent=
  "Score: "+result.score+"/100\n\n"+
  result.feedback.join("\n")+
  "\n\nReference diagnosis: "+result.reference_diagnosis+
  "\n\n"+result.disclaimer;

 document.getElementById("resultCard").scrollIntoView({behavior:"smooth"});
}

loadCase().catch(()=>{
 document.getElementById("title").textContent="Unable to load case. Please refresh.";
});
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML
