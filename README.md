## siteclaw
半自动爬站工具

### 配置
`REMOTE_BASE_URL` 填要爬的网站；  
`PORT` 填本地端口号

### 环境准备
```bash
uv venv --python 3.12  
uv pip install requests
```

### 使用
```bash
uv run python proxy_server.py
```
浏览器打开 `http://127.0.0.1:{PORT}`  
将要爬的东西全部看一遍、点一遍即可，缺的文件后端自动下载放到对应目录补全。  

---
