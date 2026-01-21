from flask import Flask, render_template, request, jsonify, send_file, after_this_request
import yt_dlp
import os
import time
import glob

app = Flask(__name__)

# Ideiglenes letöltési mappa
DOWNLOAD_FOLDER = '/tmp'
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

def cleanup_files(pattern):
    """Törli a régi fájlokat, hogy ne teljen be a szerver"""
    try:
        for f in glob.glob(os.path.join(DOWNLOAD_FOLDER, pattern)):
            os.remove(f)
    except Exception as e:
        print(f"Hiba a takarításnál: {e}")

@app.route('/')
def index():
    return render_template('index.html')

# 1. API végpont: Információk lekérése a videóról
@app.route('/api/info', methods=['POST'])
def get_info():
    url = request.json.get('url')
    if not url:
        return jsonify({'error': 'Hiányzó URL'}), 400

    try:
        ydl_opts = {'quiet': True, 'no_warnings': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # --- MP4 Formátumok szűrése ---
            video_options = []
            # Csak azokat nézzük, amik videók (vcodec nem none) és van magasságuk (height)
            processed_heights = set()
            for f in info['formats']:
                h = f.get('height')
                if h and f.get('vcodec') != 'none' and f.get('acodec') == 'none':
                    if h not in processed_heights:
                        # Címke készítése: pl. "1080p HD" vagy "720p"
                        label = f"{h}p"
                        if h >= 1080: label += " HD"
                        if h >= 2160: label += " 4K"
                        
                        video_options.append({
                            'format_id': f['format_id'], # Ez a videó sáv ID-ja
                            'label': label,
                            'height': h
                        })
                        processed_heights.add(h)
            
            # Rendezzük felbontás szerint csökkenő sorrendbe
            video_options.sort(key=lambda x: x['height'], reverse=True)

            return jsonify({
                'title': info.get('title'),
                'thumbnail': info.get('thumbnail'),
                'duration': info.get('duration_string'),
                'videos': video_options
            })

    except Exception as e:
        print(f"Hiba: {e}")
        return jsonify({'error': 'Nem sikerült lekérni az adatokat. Ellenőrizd a linket.'}), 500

# 2. API végpont: A konkrét letöltés indítása
@app.route('/download', methods=['GET'])
def download():
    url = request.args.get('url')
    type = request.args.get('type') # 'mp3' vagy 'mp4'
    video_id = request.args.get('video_id') # Csak MP4-nél kell

    if not url: return "Hiányzó URL", 400

    timestamp = int(time.time())
    # Egyedi fájlnév minta a takarításhoz
    file_pattern = f"dl_{timestamp}_*"
    
    try:
        if type == 'mp3':
            # --- MP3 Letöltés ---
            filename = f"dl_{timestamp}_audio.mp3"
            filepath = os.path.join(DOWNLOAD_FOLDER, filename)
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': filepath,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192', # Jó minőségű MP3
                }],
            }
            final_filepath = filepath # Az MP3 kiterjesztést a postprocessor intézi
        
        elif type == 'mp4' and video_id:
            # --- MP4 Letöltés (Kép + Hang összefűzése) ---
            filename = f"dl_{timestamp}_video.mp4"
            final_filepath = os.path.join(DOWNLOAD_FOLDER, filename)
            ydl_opts = {
                # A kiválasztott videó sáv + a legjobb elérhető hang sáv
                'format': f"{video_id}+bestaudio/best", 
                'merge_output_format': 'mp4',
                'outtmpl': final_filepath,
            }
        else:
            return "Hibás kérés", 400

        # A tényleges letöltés indítása
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Fájl küldése után takarítunk
        @after_this_request
        def remove_file(response):
            try:
                time.sleep(2) # Várunk kicsit, hogy elengedje a rendszer a fájlt
                cleanup_files(file_pattern)
            except Exception as e:
                print(f"Cleanup error: {e}")
            return response

        # Megkeressük a létrejött fájlt (néha az yt-dlp módosítja kicsit a nevet)
        generated_files = glob.glob(os.path.join(DOWNLOAD_FOLDER, file_pattern + "." + type))
        if not generated_files:
             # Fallback MP3-nál, mert ott nem rakja hozzá a kiterjesztést a glob mintához
             generated_files = glob.glob(os.path.join(DOWNLOAD_FOLDER, file_pattern))

        if generated_files:
             return send_file(generated_files[0], as_attachment=True)
        else:
             return "Hiba a fájl létrehozásakor", 500

    except Exception as e:
        cleanup_files(file_pattern)
        return f"Hiba történt: {str(e)}", 500

if __name__ == '__main__':
    # Helyi teszthez, de most nem fogjuk használni
    app.run(debug=True)