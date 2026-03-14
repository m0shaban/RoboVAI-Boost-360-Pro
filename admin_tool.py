import sys
import os
import json
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer
import urllib.parse
import webbrowser

# Ensure we can import core modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from core.licensing import generate_license_key

# Simple security
ADMIN_PASS = "admin123"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>لوحة الإدارة - RoboVAI Boost 360</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap');
        
        :root {
            --bg-color: #0f172a;
            --card-bg: rgba(30, 41, 59, 0.7);
            --primary: #3b82f6;
            --primary-hover: #2563eb;
            --success: #10b981;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }

        body {
            font-family: 'Cairo', sans-serif;
            background: var(--bg-color);
            background-image: radial-gradient(circle at top right, #1e3a8a, transparent 40%),
                              radial-gradient(circle at bottom left, #064e3b, transparent 40%);
            color: var(--text-main);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0;
            padding: 20px;
        }

        .glass-panel {
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 40px;
            width: 100%;
            max-width: 500px;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
            animation: fadeIn 0.6s ease-out;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }

        h2 {
            margin-top: 0;
            text-align: center;
            color: var(--primary);
            font-size: 28px;
            margin-bottom: 30px;
        }

        .form-group {
            margin-bottom: 25px;
        }

        label {
            display: block;
            margin-bottom: 8px;
            color: var(--text-muted);
            font-size: 14px;
        }

        input[type="text"], input[type="password"], select {
            width: 100%;
            padding: 12px 15px;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            color: white;
            font-family: 'Cairo', sans-serif;
            font-size: 15px;
            transition: all 0.3s ease;
            box-sizing: border-box;
        }

        input:focus, select:focus {
            outline: none;
            border-color: var(--primary);
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.3);
        }

        button {
            width: 100%;
            padding: 14px;
            background: var(--primary);
            color: white;
            border: none;
            border-radius: 10px;
            font-family: 'Cairo', sans-serif;
            font-size: 16px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 6px -1px rgba(59, 130, 246, 0.4);
        }

        button:hover {
            background: var(--primary-hover);
            transform: translateY(-2px);
            box-shadow: 0 10px 15px -3px rgba(59, 130, 246, 0.4);
        }

        .result-box {
            margin-top: 30px;
            padding: 20px;
            border-radius: 10px;
            background: rgba(16, 185, 129, 0.1);
            border: 1px solid rgba(16, 185, 129, 0.3);
            text-align: center;
            display: none;
            word-break: break-all;
        }

        .result-box.active {
            display: block;
            animation: fadeIn 0.4s ease-out;
        }

        .code-display {
            font-family: monospace;
            font-size: 14px;
            color: var(--success);
            margin: 15px 0;
            user-select: all;
        }

        .copy-btn {
            background: transparent;
            border: 1px solid var(--success);
            color: var(--success);
            padding: 8px 15px;
            font-size: 13px;
            border-radius: 6px;
            box-shadow: none;
        }
        
        .copy-btn:hover {
            background: rgba(16, 185, 129, 0.1);
            transform: translateY(-1px);
            box-shadow: none;
        }
        
        .error {
            color: #ef4444;
            font-size: 14px;
            text-align: center;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>

<div class="glass-panel">
    <h2>توليد أكواد التفعيل 🔑</h2>
    
    <div id="error-msg" class="error"></div>

    <form id="generator-form">
        <div class="form-group">
            <label>كلمة مرور الأدمن:</label>
            <input type="password" id="admin_pass" required placeholder="أدخل كلمة المرور البسيطة">
        </div>
        
        <div class="form-group">
            <label>معرف الجهاز (Machine ID) الذي أرسله المستخدم:</label>
            <input type="text" id="machine_id" required placeholder="مثال: A1B2C3D4E5F6">
        </div>

        <div class="form-group">
            <label>الباقة المراد تفعيلها:</label>
            <select id="plan" required>
                <option value="Basic">Basic (شهر واحد)</option>
                <option value="Pro">Pro (سنة واحدة)</option>
                <option value="Ultimate">Ultimate (مدى الحياة)</option>
            </select>
        </div>

        <button type="submit">تعيين الكود ⚡</button>
    </form>

    <div id="result-container" class="result-box">
        <div style="color: #cbd5e1; font-size: 14px;">تم توليد الكود بنجاح:</div>
        <div class="code-display" id="generated-code"></div>
        <button class="copy-btn" onclick="copyCode()">نسخ الكود</button>
    </div>
</div>

<script>
    document.getElementById('generator-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const pass = document.getElementById('admin_pass').value;
        const mid = document.getElementById('machine_id').value;
        const plan = document.getElementById('plan').value;
        
        try {
            const res = await fetch('/generate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pass, mid, plan })
            });
            
            const data = await res.json();
            
            if (res.ok) {
                document.getElementById('error-msg').innerText = '';
                document.getElementById('generated-code').innerText = data.code;
                document.getElementById('result-container').classList.add('active');
            } else {
                document.getElementById('error-msg').innerText = data.error || 'خطأ غير معروف';
                document.getElementById('result-container').classList.remove('active');
            }
        } catch(err) {
            document.getElementById('error-msg').innerText = 'فشل الاتصال بالسيرفر المحلي.';
        }
    });

    function copyCode() {
        const codeText = document.getElementById('generated-code').innerText;
        navigator.clipboard.writeText(codeText).then(() => {
            const btn = document.querySelector('.copy-btn');
            const originalText = btn.innerText;
            btn.innerText = 'تم النسخ!';
            btn.style.background = 'var(--success)';
            btn.style.color = 'white';
            setTimeout(() => {
                btn.innerText = originalText;
                btn.style.background = 'transparent';
                btn.style.color = 'var(--success)';
            }, 2000);
        });
    }
</script>

</body>
</html>
"""

class AdminAPIHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass # Suppress logging
        
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == '/generate':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                
                if data.get('pass') != ADMIN_PASS:
                    self.send_response(401)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "كلمة المرور غير صحيحة"}).encode('utf-8'))
                    return
                
                machine_id = data.get('mid')
                plan = data.get('plan')
                
                days = 30
                if plan == 'Pro': days = 365
                elif plan == 'Ultimate': days = 36525 # 100 years
                
                code = generate_license_key(machine_id, plan, days)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"code": code}).encode('utf-8'))
                
            except Exception as e:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

def run_admin_server(port=8080):
    server_address = ('', port)
    
    # Check if port is in use
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(('localhost', port)) == 0:
            print(f"Port {port}is busy, trying port {port+1}...")
            run_admin_server(port+1)
            return

    httpd = HTTPServer(server_address, AdminAPIHandler)
    url = f"http://localhost:{port}"
    print(f"\n✅ لوحة الإدارة تعمل الآن!")
    print(f"👉 تم فتح الرابط التلقائي: {url}")
    print(f"قفل النافذة أو اضغط Ctrl+C للإغلاق.\n")
    
    webbrowser.open(url)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    
    httpd.server_close()
    print("تم إغلاق لوحة الإدارة.")

if __name__ == '__main__':
    run_admin_server(8080)
