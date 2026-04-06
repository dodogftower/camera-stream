from flask import Flask, Response, render_template_string, request

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Live Camera Stream</title>
    <style>
        body { background: black; color: white; font-family: Arial; text-align: center; padding: 20px; }
        video, img { width: 100%; max-width: 600px; border-radius: 15px; border: 3px solid #00ff88; }
        button { padding: 15px 30px; margin: 10px; background: #00ff88; border: none; border-radius: 10px; font-weight: bold; cursor: pointer; }
        .hidden { display: none; }
        .status { padding: 10px; margin: 10px; border-radius: 10px; }
        .live { background: #0a0; color: white; }
        .waiting { background: #a00; color: white; }
        input { padding: 15px; margin: 10px; border-radius: 10px; border: none; width: 200px; text-align: center; }
    </style>
</head>
<body>
    <h1>📷 Live Camera Stream</h1>
    
    <div id="login">
        <input type="password" id="pwd" placeholder="Enter Password 1234">
        <button onclick="checkPwd()">Access Stream</button>
        <p style="color:#555;">Password: 1234</p>
    </div>
    
    <div id="phoneView" class="hidden">
        <h2>📱 PHONE - Send Camera Feed</h2>
        <video id="video" autoplay playsinline muted class="hidden"></video>
        <button id="camBtn" onclick="startCamera()">📷 Start Front Camera</button>
        <button id="switchBtn" class="hidden" onclick="switchCamera()">🔄 Switch Camera</button>
        <button id="streamBtn" class="hidden" onclick="startStream()">▶ START LIVE STREAM</button>
        <button id="stopBtn" class="hidden" onclick="stopAll()">⏹ STOP</button>
        <div id="phoneStatus" class="status waiting hidden"></div>
    </div>
    
    <div id="laptopView" class="hidden">
        <h2>💻 LAPTOP - Watch Live</h2>
        <img id="liveStream" src="">
        <div id="liveStatus" class="status waiting">● WAITING FOR STREAM...</div>
    </div>
    
    <p style="color:#555; font-size:12px; margin-top:20px;">Password: 1234 | Works on different networks</p>
    
    <script>
        let localStream = null;
        let isSending = false;
        let sendInterval = null;
        let currentCam = "user";
        
        function checkPwd() {
            if(document.getElementById('pwd').value === '1234') {
                document.getElementById('login').classList.add('hidden');
                document.getElementById('phoneView').classList.remove('hidden');
                document.getElementById('laptopView').classList.remove('hidden');
                startViewer();
            } else {
                alert('Wrong password! Use 1234');
            }
        }
        
        async function startCamera() {
            try {
                if(localStream) localStream.getTracks().forEach(t => t.stop());
                
                const constraints = { video: { facingMode: { exact: currentCam } } };
                let stream;
                try {
                    stream = await navigator.mediaDevices.getUserMedia(constraints);
                } catch(e) {
                    stream = await navigator.mediaDevices.getUserMedia({ video: true });
                }
                
                localStream = stream;
                const video = document.getElementById('video');
                video.srcObject = stream;
                video.classList.remove('hidden');
                if(currentCam === 'user') video.style.transform = 'scaleX(-1)';
                else video.style.transform = 'scaleX(1)';
                
                document.getElementById('camBtn').classList.add('hidden');
                document.getElementById('switchBtn').classList.remove('hidden');
                document.getElementById('streamBtn').classList.remove('hidden');
                document.getElementById('phoneStatus').innerHTML = '✅ Camera ready! Click START LIVE STREAM';
                document.getElementById('phoneStatus').className = 'status live';
                document.getElementById('phoneStatus').classList.remove('hidden');
            } catch(e) {
                alert('Camera error: ' + e.message);
            }
        }
        
        async function switchCamera() {
            currentCam = currentCam === 'user' ? 'environment' : 'user';
            await startCamera();
        }
        
        function startStream() {
            if(!localStream) return;
            isSending = true;
            document.getElementById('streamBtn').classList.add('hidden');
            document.getElementById('stopBtn').classList.remove('hidden');
            document.getElementById('phoneStatus').innerHTML = '📡 LIVE STREAMING ACTIVE';
            
            if(sendInterval) clearInterval(sendInterval);
            sendInterval = setInterval(() => {
                if(!isSending || !localStream) return;
                const video = document.getElementById('video');
                if(video.videoWidth === 0) return;
                
                const canvas = document.createElement('canvas');
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                canvas.getContext('2d').drawImage(video, 0, 0);
                canvas.toBlob(blob => {
                    if(blob) fetch('/upload', { method: 'POST', body: blob });
                }, 'image/jpeg', 0.3);
            }, 100);
        }
        
        function stopAll() {
            isSending = false;
            if(sendInterval) clearInterval(sendInterval);
            if(localStream) localStream.getTracks().forEach(t => t.stop());
            location.reload();
        }
        
        function startViewer() {
            setInterval(() => {
                const img = document.getElementById('liveStream');
                img.src = '/video?' + Date.now();
                const status = document.getElementById('liveStatus');
                img.onload = () => {
                    if(img.naturalWidth > 10) {
                        status.innerHTML = '🔴 LIVE STREAM ACTIVE';
                        status.className = 'status live';
                    } else {
                        status.innerHTML = '⏳ Waiting for phone to start streaming...';
                        status.className = 'status waiting';
                    }
                };
                img.onerror = () => {
                    status.innerHTML = '⏳ Waiting for phone to start streaming...';
                    status.className = 'status waiting';
                };
            }, 50);
        }
    </script>
</body>
</html>
"""

current_frame = b''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/video')
def video():
    return Response(current_frame, mimetype='image/jpeg', headers={
        'Cache-Control': 'no-cache, no-store, must-revalidate, max-age=0',
        'Pragma': 'no-cache',
        'Expires': '0'
    })

@app.route('/upload', methods=['POST'])
def upload():
    global current_frame
    current_frame = request.data
    return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)