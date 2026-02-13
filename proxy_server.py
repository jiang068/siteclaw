import os
import requests
import re
import threading
from http.server import SimpleHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn

'''
uv venv --python 3.12  
uv pip install requests -i https://mirrors.ustc.edu.cn/pypi/simple
uv run python proxy_server.py  
'''
# --- 配置区 ---
REMOTE_BASE_URL = "https://example.com"
PORT = 22563
# --------------

# 全局锁，防止多个线程同时下载同一个文件报错 WinError 32
download_lock = threading.Lock()

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

class FinalFixHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        raw_path = self.path.split('?')[0].split('#')[0]
        local_path = self.translate_path(raw_path)
        
        if os.path.isdir(local_path):
            local_path = os.path.join(local_path, 'index.html')

        # 同步下载逻辑
        if not os.path.exists(local_path) and raw_path != "/":
            with download_lock:
                # 二次检查，防止排队期间别人已经下好了
                if not os.path.exists(local_path):
                    remote_url = f"{REMOTE_BASE_URL.rstrip('/')}{self.path}"
                    print(f"[*] 正在补全资源: {raw_path}")
                    try:
                        headers = {"User-Agent": "Mozilla/5.0", "Referer": REMOTE_BASE_URL}
                        r = requests.get(remote_url, stream=True, timeout=30, headers=headers)
                        if r.status_code == 200:
                            os.makedirs(os.path.dirname(local_path), exist_ok=True)
                            temp_path = local_path + ".tmp"
                            with open(temp_path, 'wb') as f:
                                for chunk in r.iter_content(chunk_size=8192):
                                    f.write(chunk)
                            os.replace(temp_path, local_path)
                            print(f"[+] 下载完成: {raw_path}")
                        else:
                            print(f"[!] 远程无此资源 ({r.status_code}): {raw_path}")
                    except Exception as e:
                        print(f"[x] 下载异常: {e}")

        # 处理视频拖动
        range_header = self.headers.get('Range')
        if range_header and os.path.exists(local_path) and not os.path.isdir(local_path):
            return self.handle_range_request(local_path, range_header)

        try:
            return super().do_GET()
        except (ConnectionResetError, ConnectionAbortedError):
            pass

    def handle_range_request(self, file_path, range_header):
        size = os.path.getsize(file_path)
        match = re.search(r'bytes=(\d+)-(\d*)', range_header)
        if not match: return super().do_GET()

        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else size - 1
        if start >= size: return self.send_error(416)

        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(file_path))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.end_headers()

        with open(file_path, 'rb') as f:
            f.seek(start)
            try:
                self.wfile.write(f.read(end - start + 1))
            except: pass

if __name__ == "__main__":
    print(f"代理站-多线程版-已启动")
    print(f"http://127.0.0.1:{PORT} -> {REMOTE_BASE_URL}")
    httpd = ThreadedHTTPServer(('', PORT), FinalFixHandler)
    httpd.serve_forever()
