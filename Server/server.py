from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import json
import base64
from datetime import datetime
import logging
import shutil

app = Flask(__name__)
CORS(app)

# ==========================================
# KONFIGURATION
# ==========================================
BASE_DIR = os.path.join(os.path.expanduser("~"), "Desktop", "BikeWorkshop")
AUFTRAEGE_DIR = os.path.join(BASE_DIR, "auftraege")
PREISLISTE_FILE = os.path.join(BASE_DIR, "preisliste.json")

os.makedirs(AUFTRAEGE_DIR, exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "Server"), exist_ok=True)

log_file = os.path.join(BASE_DIR, "Server", "server.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler(log_file, encoding='utf-8'), logging.StreamHandler()]
)

# ==========================================
# HELPER
# ==========================================
def load_preisliste():
    if os.path.exists(PREISLISTE_FILE):
        with open(PREISLISTE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        return {'kategorien': [], 'artikel': []}

def save_preisliste(data):
    with open(PREISLISTE_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ==========================================
# ROOT + STATIC PAGES
# ==========================================
@app.route('/')
def index():
    path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(path):
        return send_from_directory(os.path.dirname(__file__), "index.html")
    else:
        return "<h1>Index nicht gefunden</h1>", 404

@app.route('/leihraeder')
def leihraeder():
    path = os.path.join(os.path.dirname(__file__), "leihraeder.html")
    if os.path.exists(path):
        return send_from_directory(os.path.dirname(__file__), "leihraeder.html")
    else:
        return "<h1>Leihraeder nicht gefunden</h1>", 404

# ==========================================
# AUFTRÄGE ENDPOINTS
# ==========================================
@app.route('/ping')
def ping():
    return jsonify({"status":"ok","server":"BikeWorkshop Server","timestamp":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"auftraege_dir":AUFTRAEGE_DIR})

@app.route('/upload/auftrag', methods=['POST'])
def upload_auftrag():
    try:
        auftrag_json = request.form.get('auftrag')
        if not auftrag_json:
            return jsonify({"success":False,"error":"Kein Auftrag-JSON"}),400
        auftrag_data = json.loads(auftrag_json)
        auftrag_id = auftrag_data.get('auftragId') or auftrag_data.get('auftragsnummer')
        if not auftrag_id:
            return jsonify({"success":False,"error":"Keine Auftragsnummer"}),400
        auftrag_dir = os.path.join(AUFTRAEGE_DIR,f"auftrag_{auftrag_id}")
        photos_dir = os.path.join(auftrag_dir,"photos")
        os.makedirs(photos_dir,exist_ok=True)
        saved_photos=[]
        for key,file in request.files.items():
            if key.startswith("photo_"):
                filename=f"{key}.jpg"
                file.save(os.path.join(photos_dir,filename))
                saved_photos.append(filename)
        artikel_list = auftrag_data.get('ausgewaehlteArtikel',[])
        gesamtpreis=sum(float(a.get('preis',0))*int(a.get('anzahl',1)) for a in artikel_list)
        auftrag_data['gesamtpreis']=round(gesamtpreis,2)
        auftrag_data['photos']=saved_photos
        with open(os.path.join(auftrag_dir,"auftrag.json"),'w',encoding='utf-8') as f:
            json.dump(auftrag_data,f,ensure_ascii=False,indent=2)
        return jsonify({"success":True,"auftragId":auftrag_id,"photosCount":len(saved_photos),"artikelCount":len(artikel_list),"gesamtpreis":gesamtpreis}),200
    except Exception as e:
        logging.error(e,exc_info=True)
        return jsonify({"success":False,"error":str(e)}),500

@app.route('/upload', methods=['POST'])
def upload_json():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success":False,"error":"Keine Daten"}),400
        auftrag_id = data.get('auftragId')
        if not auftrag_id:
            return jsonify({"success":False,"error":"Keine Auftragsnummer"}),400
        auftrag_dir = os.path.join(AUFTRAEGE_DIR,f"auftrag_{auftrag_id}")
        photos_dir = os.path.join(auftrag_dir,"photos")
        os.makedirs(photos_dir,exist_ok=True)
        saved_photos=[]
        for i,photo_data in enumerate(data.get('photos',[])):
            if ',' in photo_data: photo_data=photo_data.split(',')[1]
            photo_bytes=base64.b64decode(photo_data)
            photo_filename=f"photo_{i+1}.jpg"
            with open(os.path.join(photos_dir,photo_filename),'wb') as f: f.write(photo_bytes)
            saved_photos.append(photo_filename)
        artikel_list = data.get('ausgewaehlteArtikel',[])
        gesamtpreis=sum(float(a.get('preis',0))*int(a.get('anzahl',1)) for a in artikel_list)
        data['gesamtpreis']=round(gesamtpreis,2)
        data['photos']=saved_photos
        with open(os.path.join(auftrag_dir,"auftrag.json"),'w',encoding='utf-8') as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
        return jsonify({"success":True,"auftragId":auftrag_id,"photosCount":len(saved_photos),"artikelCount":len(artikel_list),"gesamtpreis":gesamtpreis}),200
    except Exception as e:
        logging.error(e,exc_info=True)
        return jsonify({"success":False,"error":str(e)}),500

@app.route('/list')
def list_auftraege():
    try:
        auftraege=[]
        if os.path.exists(AUFTRAEGE_DIR):
            for folder in os.listdir(AUFTRAEGE_DIR):
                p=os.path.join(AUFTRAEGE_DIR,folder,"auftrag.json")
                if os.path.isfile(p):
                    with open(p,'r',encoding='utf-8') as f: auftraege.append(json.load(f))
        auftraege.sort(key=lambda x:x.get('timestamp',''),reverse=True)
        return jsonify({"success":True,"count":len(auftraege),"auftraege":auftraege})
    except Exception as e:
        logging.error(e,exc_info=True)
        return jsonify({"success":False,"error":str(e)}),500

@app.route('/status')
def status():
    try:
        count=len([d for d in os.listdir(AUFTRAEGE_DIR) if os.path.isdir(os.path.join(AUFTRAEGE_DIR,d))]) if os.path.exists(AUFTRAEGE_DIR) else 0
        return jsonify({"status":"running","auftraege_dir":AUFTRAEGE_DIR,"auftraege_count":count,"timestamp":datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    except Exception as e:
        return jsonify({"status":"error","error":str(e)}),500

@app.route('/photo/<auftrag_id>/<filename>')
def get_photo(auftrag_id,filename):
    try:
        return send_from_directory(os.path.join(AUFTRAEGE_DIR,f"auftrag_{auftrag_id}","photos"),filename)
    except Exception as e:
        logging.error(e)
        return jsonify({"error":"Foto nicht gefunden"}),404

# ==========================================
# DASHBOARD & PREISLISTE
# ==========================================
@app.route('/dashboard')
def dashboard():
    path=os.path.join(os.path.dirname(__file__),"dashboard.html")
    return send_from_directory(os.path.dirname(__file__),"dashboard.html") if os.path.exists(path) else "<h1>Dashboard nicht gefunden</h1>",404

@app.route('/preisliste-view')
def preisliste_view():
    path=os.path.join(os.path.dirname(__file__),"preisliste.html")
    return send_from_directory(os.path.dirname(__file__),"preisliste.html") if os.path.exists(path) else "<h1>Preisliste nicht gefunden</h1>",404

# ==========================================
# START SERVER
# ==========================================
if __name__=='__main__':
    print("="*50)
    print("BikeWorkshop Server gestartet!")
    print(f"Speicherort Aufträge: {AUFTRAEGE_DIR}")
    print(f"Server läuft auf: http://192.168.178.53:5000")
    print("="*50)
    app.run(host='0.0.0.0', port=5000, debug=False)
