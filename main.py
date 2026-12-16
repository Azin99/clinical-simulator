
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Clinical Simulator")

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
body{margin:0;background:#0b1220;color:#edf4fa;font-family:Arial,sans-serif;line-height:1.7}
header{background:#111e30;padding:22px;text-align:center;border-bottom:1px solid #263850}
h1{color:#42cbbb;margin:0}
main{max-width:850px;margin:auto;padding:16px}
.card{background:#142238;border:1px solid #2a405a;border-radius:14px;padding:18px;margin:15px 0}
h2{color:#75dccc;font-size:19px}
button{background:#42cbbb;color:#06201e;border:0;padding:11px 14px;border-radius:9px;font-weight:bold;margin:5px;cursor:pointer}
.vital{background:#0d192a;padding:10px;border-radius:9px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:9px}
input,textarea{width:100%;padding:12px;margin:7px 0 15px;border-radius:8px;border:1px solid #344b65;background:#0c192b;color:white;font-size:15px}
.muted{color:#aabbd0;font-size:13px}
#output p{border-bottom:1px solid #344b65;padding-bottom:8px}
</style>
</head>
<body>
<header>
<h1>Clinical Simulator</h1>
<div class="muted">Interactive Clinical Learning</div>
</header>
<main>
<div class="card">
<h2 id="title">Loading case...</h2>
<p id="patient"></p>
<div id="vitals" class="grid"></div>
</div>

<div class="card">
<h2>1. History Taking</h2>
<p class="muted">Choose what you want to ask the patient.</p>
<div id="historyButtons"></div>
<div id="historyOutput"></div>
</div>

<div class="card">
<h2>2. Physical Examination</h2>
<p class="muted">Choose an examination to perform.</p>
<div id="examButtons"></div>
<div id="examOutput"></div>
</div>

<div class="card">
<h2>3. Investigations</h2>
<p class="muted">Request an investigation to reveal its result.</p>
<div id="testButtons"></div>
<div id="testOutput"></div>
</div>

<div class="card">
<h2>4. Your Clinical Decisions</h2>
<label>Primary diagnosis</label>
<input id="diagnosis" placeholder="Enter your diagnosis">
<label>Differential diagnoses (comma separated)</label>
<textarea id="differentials" rows="2"></textarea>
<label>Initial management plan</label>
<textarea id="management" rows="5"></textarea>
<button onclick="submitAnswer()">Submit & Evaluate</button>
</div>

<div class="card" id="resultCard" hidden>
<h2>Educational Feedback</h2>
<div id="feedback"></div>
</div>

<p class="muted">
Educational prototype only. Not intended for real patient care.
Case content and scoring require independent clinical validation.
</p>
</main>

<script>
async function getJSON(url, options={}) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error("Request failed");
  return response.json();
}

function addButtons(container, items, callback) {
  const el = document.getElementById(container);
  items.forEach(([label, key]) => {
    const button = document.createElement("button");
    button.textContent = label;
    button.onclick = () => callback(key);
    el.appendChild(button);
  });
}

function showText(container, label, value) {
  const p = document.createElement("p");
  const strong = document.createElement("b");
  strong.textContent = label + ": ";
  p.appendChild(strong);
  p.appendChild(document.createTextNode(value));
  document.getElementById(container).appendChild(p);
}

async function loadCase() {
  const c = await getJSON("/api/start");
  document.getElementById("title").textContent = c.title;
  document.getElementById("patient").textContent =
    "Patient: " + c.age + " years old, " + c.sex +
    ". Chief complaint: " + c.chief;

  Object.entries(c.vitals).forEach(([key, value]) => {
    const div = document.createElement("div");
    div.className = "vital";
    div.textContent = key + ": " + value;
    document.getElementById("vitals").appendChild(div);
  });
}

addButtons("historyButtons", [
  ["Onset", "onset"],
  ["Character", "character"],
  ["Radiation", "radiation"],
  ["Associated symptoms", "associated"],
  ["Risk factors", "risk"]
], async key => {
  const result = await getJSON("/api/history", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({topic: key})
  });
  showText("historyOutput", key, result.answer);
});

addButtons("examButtons", [
  ["General", "general"],
  ["Cardiac", "cardiac"],
  ["Respiratory", "respiratory"],
  ["Peripheral", "peripheral"]
], async key => {
  const result = await getJSON("/api/exam/" + key);
  showText("examOutput", key, result.finding);
});

addButtons("testButtons", [
  ["ECG", "ecg"],
  ["Troponin", "troponin"],
  ["CBC", "cbc"],
  ["Electrolytes", "electrolytes"],
  ["Chest X-ray", "chest_xray"]
], async key => {
  const result = await getJSON("/api/test/" + key);
  showText("testOutput", key, result.result);
});

async function submitAnswer() {
  const payload = {
    diagnosis: document.getElementById("diagnosis").value,
    differentials: document.getElementById("differentials").value.split(","),
    management: document.getElementById("management").value
  };

  const result = await getJSON("/api/evaluate", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)
  });

  document.getElementById("resultCard").hidden = false;
  const feedback = document.getElementById("feedback");
  feedback.textContent = "Score: " + result.score + "/100\n\n" +
    result.feedback.join("\n") +
    "\n\nReference diagnosis: " + result.reference_diagnosis +
    "\n\n" + result.disclaimer;
  document.getElementById("resultCard").scrollIntoView({behavior:"smooth"});
}

loadCase().catch(() => {
  document.getElementById("title").textContent = "Could not load case. Please refresh.";
});
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML
