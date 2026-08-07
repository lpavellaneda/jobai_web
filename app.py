import os
import subprocess
import threading
from flask import Flask, render_template, jsonify, send_file

app = Flask(__name__)

# Global state to keep track of the update process
update_status = {"running": False, "message": "Listo para actualizar."}

def run_update():
    global update_status
    update_status["running"] = True
    update_status["message"] = "Descargando avisos de Bumeran..."
    try:
        # Run the scraper
        subprocess.run(["python", "scrape_bumeran_full.py"], check=True, capture_output=True, text=True)
        
        update_status["message"] = "Generando reporte de empleos..."
        # Run the report generator
        subprocess.run(["python", "generar_reporte_leo.py"], check=True, capture_output=True, text=True)
        
        update_status["message"] = "¡Actualización completada exitosamente!"
    except subprocess.CalledProcessError as e:
        # Los scripts imprimen errores con print() a stdout, así que capturamos ambos
        error_msg = f"{e.stdout}\n{e.stderr}".strip()
        update_status["message"] = f"Error en la ejecución:\n{error_msg}"
    except Exception as e:
        update_status["message"] = f"Error inesperado: {str(e)}"
    finally:
        update_status["running"] = False

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/update', methods=['POST'])
def update():
    global update_status
    if not update_status["running"]:
        thread = threading.Thread(target=run_update)
        thread.start()
        return jsonify({"status": "started", "message": "Actualización iniciada"})
    return jsonify({"status": "already_running", "message": "La actualización ya está en curso"})

@app.route('/status')
def status():
    return jsonify(update_status)

@app.route('/reporte')
def reporte():
    if os.path.exists("empleos_leo.html"):
        return send_file("empleos_leo.html")
    else:
        return "El reporte aún no ha sido generado o no se encuentra.", 404

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
