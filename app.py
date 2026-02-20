from flask import Flask, render_template, request, jsonify
import os
import threading
from werkzeug.utils import secure_filename
from main import balas_chat 
from scraping_shopee import jalankan_hybrid_riset

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

class RobotControl:
    def __init__(self):
        self.robot_berjalan = False
        self.jumlah_terkumpul = 0 # Menyimpan progres jumlah data

status_robot = RobotControl()
hasil_terakhir = {"ringkasan": ""}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/stop_research', methods=['POST'])
def stop_research():
    status_robot.robot_berjalan = False
    return jsonify({"reply": "🛑 Perintah STOP dikirim. Robot sedang membereskan data riset..."})

@app.route('/chat', methods=['POST'])
def chat_endpoint():
    user_msg = request.form.get('msg', '').strip()
    
    if 'file' in request.files and request.files['file'].filename != '':
        if status_robot.robot_berjalan:
            return jsonify({"reply": "⚠️ Robot masih sibuk di HP Samsung!", "type": "text"})

        file = request.files['file']
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        abs_path = os.path.abspath(filepath)
        
        status_robot.robot_berjalan = True
        status_robot.jumlah_terkumpul = 0 # Reset counter
        hasil_terakhir['ringkasan'] = ""

        def worker():
            global hasil_terakhir
            try:
                hasil = jalankan_hybrid_riset(abs_path, status_robot)
                if hasil:
                    msg = f"✅ **Riset Selesai!**<br>Berhasil mengumpulkan {len(hasil)} data.<br>"
                    for i, p in enumerate(hasil[:3], 1): # Menampilkan 3 sampel di chat
                        msg += f"<br>{i}. {p[0]} - {p[1]}"
                    hasil_terakhir['ringkasan'] = msg
                else:
                    hasil_terakhir['ringkasan'] = "⚠️ Riset berhenti, data tidak ditemukan."
            except Exception as e:
                hasil_terakhir['ringkasan'] = f"❌ Error: {str(e)}"
            finally:
                status_robot.robot_berjalan = False

        threading.Thread(target=worker).start()
        return jsonify({"reply": "🤖 Robot jalan! Pantau progres di atas.", "type": "hybrid_start"})

    if user_msg:
        jawaban = balas_chat(user_msg)
        return jsonify({"reply": jawaban, "type": "text"})

@app.route('/get_status', methods=['GET'])
def get_status():
    if status_robot.robot_berjalan:
        # Kirim jumlah data terkumpul secara real-time ke browser
        return jsonify({"status": "running", "count": status_robot.jumlah_terkumpul})
    
    if not status_robot.robot_berjalan and hasil_terakhir['ringkasan'] != "":
        res = hasil_terakhir['ringkasan']
        return jsonify({"status": "finished", "reply": res})
    
    return jsonify({"status": "idle"})

if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True)