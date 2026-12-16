
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Clinical Simulator")

CASE = {
    "title": "Chest Pain / درد قفسه سینه",
    "age": 58,
    "sex": "Male",
    "chief": "Severe central chest pressure for 45 minutes.",
    "vitals": {
        "BP": "92/60 mmHg",
        "HR": "108/min",
        "RR": "22/min",
        "SpO2": "94%",
        "Temperature": "36.7 C"
    },
    "history": {
        "Onset": "Sudden, while walking",
        "Character": "Heavy pressure, 8/10",
        "Radiation": "Left arm and jaw",
        "Associated symptoms": "Sweating and nausea",
        "Risk factors": "Hypertension and smoking"
    },
    "exam": "Anxious, diaphoretic, cool extremities. Lungs clear. No obvious murmur.",
    "ecg": "ST elevation in leads II, III and aVF, with reciprocal depression in I and aVL.",
    "labs": "High-sensitivity troponin elevated. Other laboratory results pending."
}

class Answer(BaseModel):
    diagnosis: str = ""
    differentials: list[str] = Field(default_factory=list)
    management: str = ""

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/case")
def get_case():
    return CASE

@app.post("/api/evaluate")
def evaluate(answer: Answer):
    diagnosis = answer.diagnosis.lower()
    management = answer.management.lower()

    correct = any(x in diagnosis for x in [
        "stemi", "myocardial infarction", "mi",
        "انفارکتوس", "سکته قلبی"
    ])

    checks = {
        "hypotension": ["hypotension", "low blood pressure", "افت فشار"],
        "right ventricular involvement": ["right ventricular", "right ventricle", "بطن راست"],
        "reperfusion": ["reperfusion", "pci", "angioplasty", "بازپرفیوژن", "آنژیوپلاستی"],
        "cardiology activation": ["cardiology", "cardiac team", "تیم قلب"]
    }

    feedback = []
    score = 50 if correct else 0

    if correct:
        feedback.append("Correct main diagnosis.")
    else:
        feedback.append("Consider acute inferior STEMI.")

    for topic, keywords in checks.items():
        if any(word in management for word in keywords):
            score += 12.5
        else:
            feedback.append("Consider: " + topic)

    return {
        "score": round(score),
        "diagnosis_correct": correct,
        "feedback": feedback,
        "reference_diagnosis": "Acute inferior STEMI with hypotension; assess for right ventricular involvement.",
        "disclaimer": "Prototype educational scoring only; not clinically validated."
    }

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Clinical Simulator</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#0b1220;color:#edf4fa;font-family:Arial,sans-serif;line-height:1.7}
header{background:#111e30;padding:22px;text-align:center;border-bottom:1px solid #263850}
h1{color:#42cbbb;margin:0}
main{max-width:850px;margin:auto;padding:16px}
.card{background:#142238;border:1px solid #2a405a;border-radius:14px;padding:18px;margin:15px 0}
h2{color:#75dccc;font-size:19px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px}
.vital{background:#0d192a;padding:12px;border-radius:9px}
input,textarea{width:100%;padding:12px;margin:7px 0 15px;border-radius:8px;border:1px solid #344b65;background:#0c192b;color:white;font-size:15px}
button{background:#42cbbb;color:#06201e;border:0;padding:13px 20px;border-radius:9px;font-weight:bold;font-size:15px;cursor:pointer}
.muted{color:#aabbd0;font-size:13px}
#feedback{white-space:pre-wrap}
</style>
</head>
<body>
<header>
<h1>Clinical Simulator</h1>
<div class="muted">Interactive Clinical Learning</div>
</header>
<main>
<div class="card">
<h2 id="caseTitle"></h2>
<p id="patient"></p>
<div id="vitals" class="grid"></div>
</div>

<div class="card">
<h2>History Taking</h2>
<div id="history"></div>
</div>

<div class="card">
<h2>Physical Examination</h2>
<p id="exam"></p>
</div>

<div class="card">
<h2>Investigations</h2>
<p><b>ECG:</b> <span id="ecg"></span></p>
<p><b>Laboratory:</b> <span id="labs"></span></p>
</div>

<div class="card">
<h2>Your Clinical Decisions</h2>
<label>Primary diagnosis</label>
<input id="diagnosis" placeholder="Enter your diagnosis">

<label>Differential diagnoses</label>
<textarea id="differentials" rows="3" placeholder="Enter differential diagnoses"></textarea>

<label>Initial management plan</label>
<textarea id="management" rows="5" placeholder="Describe your management plan"></textarea>

<button onclick="submitAnswer()">Submit & Evaluate</button>
</div>

<div class="card" id="resultCard" hidden>
<h2>Educational Feedback</h2>
<div id="feedback"></div>
</div>

<p class="muted">
Educational prototype only. Not intended for real patient care.
The case and scoring require independent clinical validation.
</p>
</main>

<script>
async function loadCase(){
 const response = await fetch('/api/case');
 const c = await response.json();

 document.getElementById('caseTitle').textContent = c.title;
 document.getElementById('patient').textContent =
   'Patient: ' + c.age + ' years old, ' + c.sex +
   '. Chief complaint: ' + c.chief;

 document.getElementById('vitals').innerHTML =
   Object.entries(c.vitals).map(([k,v]) =>
   '<div class="vital"><b>'+k+'</b><br>'+v+'</div>'
   ).join('');

 document.getElementById('history').innerHTML =
   Object.entries(c.history).map(([k,v]) =>
   '<p><b>'+k+':</b> '+v+'</p>'
   ).join('');

 document.getElementById('exam').textContent = c.exam;
 document.getElementById('ecg').textContent = c.ecg;
 document.getElementById('labs').textContent = c.labs;
}

async function submitAnswer(){
 const payload = {
   diagnosis: document.getElementById('diagnosis').value,
   differentials: document.getElementById('differentials').value.split(','),
   management: document.getElementById('management').value
 };

 const response = await fetch('/api/evaluate',{
   method:'POST',
   headers:{'Content-Type':'application/json'},
   body:JSON.stringify(payload)
 });

 const result = await response.json();

 document.getElementById('resultCard').hidden = false;
 document.getElementById('feedback').textContent =
   'Score: '+result.score+'/100\\n\\n' +
   result.feedback.join('\\n') +
   '\\n\\nReference diagnosis: '+result.reference_diagnosis +
   '\\n\\n'+result.disclaimer;

 document.getElementById('resultCard').scrollIntoView({behavior:'smooth'});
}

loadCase();
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML
