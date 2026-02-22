import os
import re
import tempfile
import subprocess
import shutil
from starlette.background import BackgroundTask
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse

app = FastAPI()

RECIPIENT_RE = re.compile(r"^age1[0-9a-z]{58}$")
IDENTITY_RE = re.compile(r"^AGE-SECRET-KEY-1[0-9A-Z]+$", re.IGNORECASE)

MAX_UPLOAD_BYTES = 500 * 1024 * 1024

INDEX_HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Age Encrypt/Decrypt</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;800&display=swap" rel="stylesheet">
  <style>
    :root {
      --primary: #6366f1;
      --primary-hover: #4f46e5;
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-hover: #334155;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --border: #334155;
      --ring: rgba(99, 102, 241, 0.5);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Inter', system-ui, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      display: flex;
      justify-content: center;
      padding: 40px 20px;
      min-height: 100vh;
      line-height: 1.5;
    }
    .container {
      max-width: 600px;
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: 32px;
    }
    header { text-align: center; }
    h1 {
      font-size: 2.5rem;
      font-weight: 800;
      background: linear-gradient(135deg, #818cf8, #c084fc);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin-bottom: 8px;
    }
    .subtitle { color: var(--text-muted); font-size: 1rem; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 32px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
      transition: transform 0.2s, box-shadow 0.2s;
    }
    .card:hover {
      box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.2), 0 4px 6px -2px rgba(0, 0, 0, 0.1);
    }
    .card-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }
    h2 { font-size: 1.25rem; font-weight: 600; color: var(--text); }
    .hint { color: var(--text-muted); font-size: 0.875rem; margin-bottom: 24px; }
    label {
      display: block;
      font-size: 0.875rem;
      font-weight: 500;
      margin-bottom: 8px;
      color: var(--text);
    }
    .form-group { margin-bottom: 20px; }
    input[type="file"] {
      display: block;
      width: 100%;
      padding: 10px 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 0.875rem;
      transition: all 0.2s;
    }
    input[type="file"]::file-selector-button {
      background: var(--surface-hover);
      color: var(--text);
      border: none;
      padding: 6px 12px;
      border-radius: 4px;
      margin-right: 12px;
      cursor: pointer;
      font-weight: 500;
      transition: background 0.2s;
    }
    input[type="file"]::file-selector-button:hover { background: var(--border); }
    textarea {
      width: 100%;
      height: 100px;
      padding: 12px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      color: var(--text);
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.875rem;
      resize: vertical;
      transition: all 0.2s;
    }
    textarea:focus, input[type="file"]:focus {
      outline: none;
      border-color: var(--primary);
      box-shadow: 0 0 0 3px var(--ring);
    }
    textarea::placeholder { color: var(--border); }
    button {
      width: 100%;
      padding: 12px;
      background-color: var(--primary);
      color: white;
      border: none;
      border-radius: 8px;
      font-size: 1rem;
      font-weight: 500;
      cursor: pointer;
      transition: all 0.2s;
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 8px;
    }
    button:hover { background-color: var(--primary-hover); }
    button:active { transform: translateY(1px); }
    .icon { font-size: 1.25rem; }
    .footer {
      text-align: center;
      color: var(--text-muted);
      font-size: 0.875rem;
      padding-top: 16px;
      border-top: 1px solid var(--border);
    }
    code {
      background: var(--surface);
      padding: 2px 6px;
      border-radius: 4px;
      color: #cbd5e1;
      font-size: 0.8em;
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>Age Encrypt</h1>
      <p class="subtitle">Criptografia de arquivos local e segura</p>
    </header>

    <div class="card">
      <div class="card-header">
        <span class="icon">🔒</span>
        <h2>Criptografar Arquivo</h2>
      </div>
      <p class="hint">Usando apenas a <b>chave pública</b> (Recipient). Limite: 500 MB.</p>

      <form action="/encrypt" method="post" enctype="multipart/form-data">
        <div class="form-group">
          <label>Arquivo</label>
          <input type="file" name="file" required />
        </div>
        <div class="form-group">
          <label>Recipient (age1...)</label>
          <textarea name="recipient" placeholder="Cole aqui a chave pública..." required></textarea>
        </div>
        <button type="submit">Criptografar e Baixar .age</button>
      </form>
    </div>

    <div class="card">
      <div class="card-header">
        <span class="icon">🔓</span>
        <h2>Descriptografar Arquivo</h2>
      </div>
      <p class="hint">Requer arquivo .age e sua <b>chave privada</b> (Identity). Limite: 500 MB.</p>

      <form action="/decrypt" method="post" enctype="multipart/form-data">
        <div class="form-group">
          <label>Arquivo Criptografado (.age)</label>
          <input type="file" name="file" required />
        </div>
        <div class="form-group">
          <label>Identity (AGE-SECRET-KEY...)</label>
          <textarea name="identity" placeholder="Cole aqui a chave privada..." required></textarea>
        </div>
        <button type="submit">Descriptografar e Baixar</button>
      </form>
    </div>

    <div class="footer">
      <p>Dica: para pastas, compacte primeiro: <code>tar -czf pasta.tar.gz /caminho/pasta</code></p>
    </div>
  </div>
</body>
</html>
"""


async def read_upload_limited(file: UploadFile, dest_path: str) -> None:
    """Read uploaded file into dest_path, raising 413 if it exceeds MAX_UPLOAD_BYTES."""
    total = 0
    chunk_size = 1024 * 1024
    with open(dest_path, "wb") as f:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=f"Arquivo muito grande. Limite: {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
                )
            f.write(chunk)


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_HTML


@app.post("/encrypt")
async def encrypt(
    request: Request, file: UploadFile = File(...), recipient: str = Form(...)
):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Arquivo muito grande. Limite: {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    recipient = recipient.strip()
    if not RECIPIENT_RE.match(recipient):
        raise HTTPException(
            status_code=400,
            detail="Recipient inválido (esperado age1... com 62 caracteres).",
        )

    suffix_in = os.path.splitext(file.filename or "input")[1]
    out_name = (file.filename or "output") + ".age"

    td = tempfile.mkdtemp()
    in_path = os.path.join(td, "input" + suffix_in)
    out_path = os.path.join(td, "output.age")

    try:
        await read_upload_limited(file, in_path)
    except HTTPException:
        shutil.rmtree(td, ignore_errors=True)
        raise

    cmd = ["age", "-r", recipient, "-o", out_path, in_path]

    try:
        subprocess.run(
            cmd,
            check=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError:
        shutil.rmtree(td, ignore_errors=True)
        raise HTTPException(
            status_code=500, detail="Falha ao criptografar. Verifique o recipient."
        )

    return FileResponse(
        out_path,
        media_type="application/octet-stream",
        filename=out_name,
        background=BackgroundTask(shutil.rmtree, td, ignore_errors=True),
    )


@app.post("/decrypt")
async def decrypt(
    request: Request, file: UploadFile = File(...), identity: str = Form(...)
):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Arquivo muito grande. Limite: {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )

    identity = identity.strip()
    if not IDENTITY_RE.match(identity):
        raise HTTPException(
            status_code=400, detail="Identity inválida (esperado AGE-SECRET-KEY-1...)."
        )

    orig_name = file.filename or "file.age"
    out_name = (
        orig_name[:-4] if orig_name.endswith(".age") else orig_name + ".decrypted"
    )

    td = tempfile.mkdtemp()
    in_path = os.path.join(td, "input.age")
    out_path = os.path.join(td, "output")

    try:
        await read_upload_limited(file, in_path)
    except HTTPException:
        shutil.rmtree(td, ignore_errors=True)
        raise

    cmd = ["age", "-d", "-i", "-", "-o", out_path, in_path]

    try:
        subprocess.run(
            cmd,
            input=identity.encode(),
            check=True,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError:
        shutil.rmtree(td, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail="Falha ao descriptografar. Verifique o arquivo e a chave privada.",
        )

    return FileResponse(
        out_path,
        media_type="application/octet-stream",
        filename=out_name,
        background=BackgroundTask(shutil.rmtree, td, ignore_errors=True),
    )
