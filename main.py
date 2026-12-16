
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
header{background:#fff;border-bottom:1px solid #e1e8f0;padding:16px 5%;display:flex;justify-content:space-between;align-items:center;gap:12px}
.brand{font-size:21px;font-weight:bold;color:#176b91}
.brand span{color:#20a69a}
main{max-width:1150px;margin:28px auto;padding:0 16px}
.welcome{background:linear-gradient(120deg,#145b82,#208e9b);color:white;border-radius:17px;padding:28px;margin-bottom:24px}
.welcome h1{margin:5px 0;font-size:27px}
.welcome p{margin:0;color:#e3f3fa}
.eyebrow{font-size:11px;letter-spacing:1.5px;font-weight:bold;color:#8aa0b4}
.welcome .eyebrow{color:#c8e8f5}
.toolbar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:20px 0}
input,select{padding:11px;border:1px solid #d5e0e9;border-radius:9px;background:white;font:inherit;color:#23344b}
input{flex:1;min-width:180px}
select{min-width:150px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
.case{background:white;border:1px solid #e2eaf1;border-radius:14px;padding:19px;box-shadow:0 4px 14px #24364b08;display:flex;flex-direction:column;gap:9px}
.case h3{margin:3px 0;color:#176b91;font-size:18px}
.case p{margin:0;color:#65778b;font-size:14px}
.tags{display:flex;gap:7px;flex-wrap:wrap}
.tag{background:#edf5f8;color:#176b91;padding:4px 9px;border-radius:20px;font-size:11px}
.tag.warning{background:#fff4df;color:#8b641b}
.case button,.back{border:0;border-radius:9px;padding:11px 15px;background:#176b91;color:white;font-weight:bold;cursor:pointer;margin-top:auto}
.case button:hover,.back:hover{background:#125675}
.panel{background:white;border:1px solid #e2eaf1;border-radius:14px;padding:22px;margin-top:22px}
.panel h2{color:#176b91}
.detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}
.vital{background:#f1f7fa;border-radius:10px;padding:12px}
.vital b{display:block;color:#176b91;font-size:12px}
.vital span{font-weight:bold}
.hidden{display:none}
.muted{color:#75869a;font-size:13px}
footer{text-align:center;color:#8392a4;font-size:12px;padding:30px}
button:disabled{opacity:.5;cursor:not-allowed}
</style>
</head>
<body>
<header>
 <div class="brand">✚ Clinical <span>Simulator</span></div>
 <div class="muted">MEDICAL EDUCATION PLATFORM</div>
</header>

<main>
<section class="welcome">
 <div class="eyebrow">YOUR CLINICAL TRAINING SPACE</div>
 <h1>Clinical Case Library</h1>
 <p>Explore cases. Test your reasoning. Improve your clinical skills.</p>
 <p dir="rtl">کتابخانه کیس‌های بالینی؛ تمرین تشخیص و تصمیم‌گیری پزشکی</p>
</section>

<div class="toolbar">
 <input id="search" placeholder="Search cases / جست‌وجوی کیس..." oninput="filterCases()">
 <select id="specialty" onchange="filterCases()">
  <option value="">All specialties</option>
 </select>
 <select id="difficulty" onchange="filterCases()">
  <option value="">All levels</option>
  <option value="beginner">Beginner</option>
  <option value="intermediate">Intermediate</option>
  <option value="advanced">Advanced</option>
 </select>
</div>

<div class="eyebrow">AVAILABLE TRAINING CASES</div>
<div id="count" class="muted">Loading cases...</div>
<div id="caseGrid" class="grid"></div>

<section id="detail" class="panel hidden">
 <button class="back" onclick="closeDetail()">← Back to library</button>
 <div class="eyebrow" style="margin-top:20px">CASE PREVIEW</div>
 <h2 id="detailTitle"></h2>
 <div id="detailTags" class="tags"></div>
 <p id="presentation"></p>
 <h3>Patient information</h3>
 <p id="demographics"></p>
 <h3>Initial vital signs</h3>
 <div id="vitals" class="detail-grid"></div>
 <p class="muted" style="margin-top:18px">
 This is a draft educational case awaiting clinical review.
 <br>این کیس آموزشی آزمایشی است و هنوز بازبینی بالینی نشده است.
 </p>
</section>
</main>

<footer>
Educational prototype only. Not intended for real patient care.
<br>Clinical content and scoring require independent expert review.
</footer>

<script>
let allCases=[];

async function getJSON(url){
 const response=await fetch(url);
 if(!response.ok)throw new Error("Request failed");
 return response.json();
}

async function loadCases(){
 const data=await getJSON("/api/cases");
 allCases=data.cases||[];
 const specialty=document.getElementById("specialty");
 [...new Set(allCases.map(c=>c.specialty).filter(Boolean))].forEach(s=>{
  const option=document.createElement("option");
  option.value=s;
  option.textContent=s;
  specialty.appendChild(option);
 });
 renderCases(allCases);
}

function renderCases(cases){
 const grid=document.getElementById("caseGrid");
 grid.replaceChildren();
 document.getElementById("count").textContent=cases.length+" cases available";

 if(!cases.length){
  grid.textContent="No cases match your search.";
  return;
 }

 cases.forEach(c=>{
  const card=document.createElement("article");
  card.className="case";

  const tags=document.createElement("div");
  tags.className="tags";

  [c.specialty,c.difficulty,c.setting].filter(Boolean).forEach(t=>{
   const tag=document.createElement("span");
   tag.className="tag";
   tag.textContent=t;
   tags.appendChild(tag);
  });

  const status=document.createElement("span");
  status.className="tag warning";
  status.textContent="Draft · Under review";
  tags.appendChild(status);

  const title=document.createElement("h3");
  title.textContent=c.title;

  const sub=document.createElement("p");
  sub.textContent=c.subspecialty||"Clinical case";

  const id=document.createElement("p");
  id.className="muted";
  id.textContent="Case ID: "+c.id;

  const button=document.createElement("button");
  button.textContent="View case →";
  button.onclick=()=>openCase(c.id);

  card.append(tags,title,sub,id,button);
  grid.appendChild(card);
 });
}

function filterCases(){
 const q=document.getElementById("search").value.toLowerCase();
 const s=document.getElementById("specialty").value;
 const d=document.getElementById("difficulty").value;

 const filtered=allCases.filter(c=>
  (!s||c.specialty===s)&&
  (!d||c.difficulty===d)&&
  (c.title+" "+c.specialty+" "+c.subspecialty+" "+c.id).toLowerCase().includes(q)
 );
 renderCases(filtered);
}

async function openCase(id){
 try{
  const c=await getJSON("/api/cases/"+encodeURIComponent(id));
  document.getElementById("detailTitle").textContent=c.title;
  document.getElementById("presentation").textContent=c.initial_presentation||c.chief_complaint||"";
  document.getElementById("demographics").textContent=
   (c.age??"—")+" years · "+(c.sex||"—");

  const tags=document.getElementById("detailTags");
  tags.replaceChildren();
  [c.specialty,c.subspecialty,c.difficulty,c.setting].filter(Boolean).forEach(t=>{
   const el=document.createElement("span");
   el.className="tag";
   el.textContent=t;
   tags.appendChild(el);
  });

  const vitals=document.getElementById("vitals");
  vitals.replaceChildren();
  Object.entries(c.vitals||{}).forEach(([key,value])=>{
   const box=document.createElement("div");
   box.className="vital";
   const b=document.createElement("b");
   b.textContent=key.replaceAll("_"," ");
   const span=document.createElement("span");
   span.textContent=value;
   box.append(b,span);
   vitals.appendChild(box);
  });

  document.getElementById("detail").classList.remove("hidden");
  document.getElementById("detail").scrollIntoView({behavior:"smooth"});
 }catch(e){
  alert("Unable to load this case. Please try again.");
 }
}

function closeDetail(){
 document.getElementById("detail").classList.add("hidden");
 window.scrollTo({top:0,behavior:"smooth"});
}

loadCases().catch(()=>{
 document.getElementById("count").textContent="Unable to load cases. Please refresh.";
});
</script>
</body>
</html>
"""

SIMULATOR_HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Virtual Patient | Clinical Simulator</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3f6fa;color:#23344b;font-family:Arial,sans-serif;line-height:1.6}
header{background:white;padding:16px 5%;border-bottom:1px solid #e1e8f0;color:#176b91;font-weight:bold;font-size:20px}
main{max-width:950px;margin:25px auto;padding:0 15px}
.card{background:white;border:1px solid #e2eaf1;border-radius:14px;padding:20px;margin:16px 0}
h2{color:#176b91;margin-top:0}
button{border:0;border-radius:8px;padding:11px 15px;margin:5px;background:#e8f3f8;color:#176b91;font-weight:bold;cursor:pointer}
button:hover{background:#d5eaf2}
.primary{background:#176b91;color:white}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.vital,.result{background:#f1f7fa;border-radius:9px;padding:12px;margin:8px 0}
.vital b{display:block;color:#176b91;font-size:12px}
textarea{width:100%;padding:12px;border:1px solid #d5e0e9;border-radius:8px;font:inherit;margin:8px 0}
.muted{color:#75869a;font-size:13px}
</style>
</head>
<body>
<header>✚ Clinical Simulator</header>
<main>
<section class="card">
<div class="muted">VIRTUAL PATIENT ENCOUNTER</div>
<h2 id="title">Loading patient...</h2>
<p id="presentation"></p>
<p id="demographics"></p>
<div id="vitals" class="grid"></div>
</section>

<section class="card">
<h2>01 · History Taking</h2>
<p class="muted">Select a question to obtain information from the patient.</p>
<div id="historyButtons"></div>
<div id="historyOutput"></div>
</section>

<section class="card">
<h2>02 · Physical Examination</h2>
<div id="examButtons"></div>
<div id="examOutput"></div>
</section>

<section class="card">
<h2>03 · Investigations</h2>
<div id="testButtons"></div>
<div id="testOutput"></div>
</section>

<section class="card">

<section class="card" id="patientChat">
  <h2>Patient Interview · گفت‌وگو با بیمار</h2>
  <p class="muted">
    Ask the patient anything in your own words.
    سؤال خودت را آزادانه تایپ کن.
  </p>

  <div id="chatMessages" style="min-height:100px;max-height:350px;overflow-y:auto;background:#f7fafc;border-radius:10px;padding:12px">
    <p class="muted">Patient: Hello, doctor. What would you like to know?</p>
  </div>

  <form id="chatForm" style="margin-top:12px">
    <textarea id="chatInput" rows="2"
      placeholder="Type your question... / سؤالت را بنویس..."
      required></textarea>
    <button class="primary" id="chatSend" type="submit">
      Send question · ارسال سؤال
    </button>
    <span id="chatStatus" class="muted"></span>
  </form>
</section>

<h2>04 · Clinical Reasoning</h2>


<label>Primary diagnosis · تشخیص اصلی</label>
<textarea id="diagnosis" rows="2" placeholder="Enter your most likely diagnosis..."></textarea>

<label>Differential diagnoses · تشخیص‌های افتراقی</label>
<textarea id="differentials" rows="3" placeholder="Enter alternative diagnoses, one per line..."></textarea>

<label>Diagnostic confidence · میزان اطمینان</label>
<select id="confidence" style="width:100%;padding:12px;border:1px solid #d5e0e9;border-radius:8px;margin:8px 0">
  <option value="">Select confidence</option>
  <option value="low">Low · کم</option>
  <option value="moderate">Moderate · متوسط</option>
  <option value="high">High · زیاد</option>
</select>

<label>Initial management plan · برنامه درمانی اولیه</label>
<textarea id="management" rows="5" placeholder="Describe your initial management plan..."></textarea>

<button class="primary" id="submitDecision" type="button" onclick="submitDecision()">
  Submit clinical decision · ثبت تصمیم بالینی
</button>

<div id="decisionResult" class="result" style="display:none"></div>

<p class="muted">Evaluation will be added after the encounter workflow is completed.</p>
</section>
</main>

<script>
const caseId=location.pathname.split("/").pop();

const options={
"CARD-0001":{
history:[["Onset","onset"],["Character","character"],["Radiation","radiation"],["Associated symptoms","associated_symptoms"],["Risk factors","risk_factors"],["Medications","medications"]],
exam:[["General","general"],["Cardiovascular","cardiovascular"],["Respiratory","respiratory"]],
tests:[["ECG","ecg"],["Troponin","troponin"],["Other tests","other"]]
},
"ENDO-0001":{
history:[["Onset","onset"],["Associated symptoms","associated_symptoms"],["Medical history","medical_history"],["Medications","medications"],["Possible trigger","possible_trigger"]],
exam:[["General","general"],["Respiratory","respiratory"],["Abdominal","abdominal"],["Neurological","neurological"]],
tests:[["Glucose","glucose"],["Blood ketones","blood_ketones"],["Venous pH","venous_ph"],["Bicarbonate","bicarbonate"],["Electrolytes","electrolytes"],["Renal function","renal_function"]]
}
};

function addButtons(container,items,endpoint,output){
 const el=document.getElementById(container);
 items.forEach(([label,key])=>{
  const b=document.createElement("button");
  b.textContent=label;
  b.onclick=async()=>{
   try{
    const data=await getJSON(endpoint(key));
    showResult(output,label,data.answer||data.finding||data.result);
   }catch(e){alert("Unable to retrieve information.");}
  };
  el.appendChild(b);
 });
}

async function getJSON(url){
 const r=await fetch(url);
 if(!r.ok)throw new Error("Request failed");
 return r.json();
}

function showResult(container,label,value){
 const box=document.createElement("div");
 box.className="result";
 const b=document.createElement("b");
 b.textContent=label+": ";
 box.append(b,document.createTextNode(
  typeof value==="object"?JSON.stringify(value):String(value)
 ));
 document.getElementById(container).prepend(box);
}

const chatForm = document.getElementById("chatForm");

chatForm.addEventListener("submit", async function(event) {
  event.preventDefault();

  const input = document.getElementById("chatInput");
  const sendButton = document.getElementById("chatSend");
  const status = document.getElementById("chatStatus");
  const messages = document.getElementById("chatMessages");

  const message = input.value.trim();
  if (!message) return;

  const userMessage = document.createElement("p");
  userMessage.textContent = "Doctor: " + message;
  messages.appendChild(userMessage);

  input.value = "";
  sendButton.disabled = true;
  status.textContent = "Patient is responding...";

  try {
    const response = await fetch(
      "/api/cases/" + encodeURIComponent(caseId) + "/chat",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ message: message })
      }
    );

    if (!response.ok) {
      throw new Error("Chat request failed");
    }

    const data = await response.json();

    const patientMessage = document.createElement("p");
    patientMessage.textContent =
      "Patient: " + data.patient_response;

    messages.appendChild(patientMessage);
    messages.scrollTop = messages.scrollHeight;

  } catch (error) {
    status.textContent = "Unable to contact patient. Please try again.";
  } finally {
    sendButton.disabled = false;
    status.textContent = "";
    input.focus();
  }
});

async function start(){
 const c=await getJSON("/api/cases/"+caseId);
 document.getElementById("title").textContent=c.title;
 document.getElementById("presentation").textContent=c.initial_presentation||"";
 document.getElementById("demographics").textContent=
  c.age+" years · "+c.sex;

 Object.entries(c.vitals||{}).forEach(([k,v])=>{
  const box=document.createElement("div");
  box.className="vital";
  const b=document.createElement("b");
  b.textContent=k.replaceAll("_"," ");
  const span=document.createElement("span");
  span.textContent=v;
  box.append(b,span);
  document.getElementById("vitals").append(box);
 });

 const o=options[caseId];
 if(!o)throw new Error("No encounter configuration");

 addButtons("historyButtons",o.history,
  key=>"/api/cases/"+caseId+"/history/"+key,"historyOutput");

 addButtons("examButtons",o.exam,
  key=>"/api/cases/"+caseId+"/examination/"+key,"examOutput");

 addButtons("testButtons",o.tests,
  key=>"/api/cases/"+caseId+"/investigation/"+key,"testOutput");
}

start().catch(()=>{
 document.getElementById("title").textContent=
 "Unable to load this patient. Please return to the case library.";
});
</script>
</body>
</html>
"""


@app.get("/simulate/{case_id}", response_class=HTMLResponse)
def simulate_case(case_id: str):
    return HTMLResponse(SIMULATOR_HTML)


@app.get("/", response_class=HTMLResponse)
def home():
    return HTML
